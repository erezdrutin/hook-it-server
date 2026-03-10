"""Sanity tests for the unified users aggregator."""

from unittest.mock import AsyncMock, patch

import pytest

from services.hook_core.integrations.common.models import UserModel
from services.hook_core.users.aggregator import UsersAggregator
from services.hook_core.users.models import JumpCloudUserCredentials, OktaUserCredentials, UsersCredentials


def _user(user_id: str = "u1", email: str = "user@example.com", active: bool = True) -> UserModel:
    return UserModel(id=user_id, email=email, full_name="Test User", active=active)


def _aggregator() -> UsersAggregator:
    return UsersAggregator(nango_secret_key="test-key")


class TestUsersAggregatorMerge:
    def test_merge_empty_results_returns_empty_list(self):
        assert _aggregator().merge({}) == []

    def test_merge_sets_source_on_users(self):
        result = _aggregator().merge({"okta": [_user()]})
        assert result[0].source == "okta"

    def test_merge_okta_wins_over_jumpcloud_for_same_email(self):
        okta_user = _user(user_id="o1", email="shared@example.com")
        jc_user = _user(user_id="j1", email="shared@example.com")
        result = _aggregator().merge({"okta": [okta_user], "jumpcloud": [jc_user]})
        assert len(result) == 1
        assert result[0].source == "okta"

    def test_merge_deduplication_is_case_insensitive_on_email(self):
        okta_user = _user(user_id="o1", email="Alice@Example.COM")
        jc_user = _user(user_id="j1", email="alice@example.com")
        result = _aggregator().merge({"okta": [okta_user], "jumpcloud": [jc_user]})
        assert len(result) == 1
        assert result[0].source == "okta"

    def test_merge_distinct_emails_are_all_returned(self):
        result = _aggregator().merge(
            {
                "okta": [_user(user_id="o1", email="alice@example.com")],
                "jumpcloud": [_user(user_id="j1", email="bob@example.com")],
            }
        )
        assert len(result) == 2

    def test_merge_inactive_user_source_is_set(self):
        result = _aggregator().merge({"okta": [_user(active=False)]})
        assert result[0].active is False
        assert result[0].source == "okta"

    def test_merge_priority_order_jumpcloud_lowest(self):
        jc_user = _user(user_id="j1", email="shared@example.com")
        entra_user = _user(user_id="e1", email="shared@example.com")
        result = _aggregator().merge({"jumpcloud": [jc_user], "microsoft-entra-id": [entra_user]})
        assert result[0].source == "microsoft-entra-id"


class TestUsersAggregatorSync:
    @pytest.mark.asyncio
    async def test_sync_no_credentials_returns_empty(self):
        result = await _aggregator().sync(UsersCredentials())
        assert result == []

    @pytest.mark.asyncio
    async def test_sync_failed_provider_is_excluded(self):
        credentials = UsersCredentials(
            okta=OktaUserCredentials(domain="test.okta.com", api_token="tok"),
            jumpcloud=JumpCloudUserCredentials(api_key="key"),
        )
        okta_user = _user(user_id="o1", email="alice@example.com")
        with patch.object(UsersAggregator, "get_all", new_callable=AsyncMock, return_value={"okta": [okta_user]}):
            result = await _aggregator().sync(credentials)
        assert len(result) == 1
        assert result[0].source == "okta"
