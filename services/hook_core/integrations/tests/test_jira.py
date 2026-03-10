"""Sanity tests for Jira integration."""

from unittest.mock import patch

import pytest

from common.jira_client.exceptions import JiraClientException
from common.jira_client.models import JiraIssue, JiraIssueFields
from services.hook_core.integrations.jira.models import AddCommentRequest, CreateIssueRequest, UpdateIssueRequest
from services.hook_core.integrations.jira.provider import JiraProvider


def _make_issue(key="PROJ-1", summary="Test"):
    return JiraIssue(key=key, id="10001", fields=JiraIssueFields(summary=summary, status="To Do", issue_type="Task"))


@pytest.fixture
def provider():
    with patch("common.jira_client.client.JIRA"):
        return JiraProvider(subdomain="test", email="user@test.com", api_token="tok")


class TestJiraModels:
    def test_create_issue_request_defaults(self):
        req = CreateIssueRequest(project_key="PROJ", summary="Test", description="Desc")
        assert req.issue_type == "Task"
        assert req.labels is None
        assert req.extra_fields is None

    def test_add_comment_request(self):
        req = AddCommentRequest(body="A comment")
        assert req.body == "A comment"

    def test_update_issue_request(self):
        req = UpdateIssueRequest(fields={"summary": "New summary"})
        assert req.fields["summary"] == "New summary"


class TestJiraProvider:
    def test_list_issues(self, provider):
        expected = [_make_issue("PROJ-1"), _make_issue("PROJ-2")]
        with patch.object(provider.client, "list_issues", return_value=expected):
            result = provider.list_issues()
            assert len(result) == 2
            assert result[0].key == "PROJ-1"

    def test_list_issues_with_jql(self, provider):
        with patch.object(provider.client, "list_issues", return_value=[]) as mock_list:
            provider.list_issues(jql="project = PROJ", max_results=10)
            mock_list.assert_called_once_with(jql="project = PROJ", max_results=10)

    def test_get_issue(self, provider):
        expected = _make_issue("PROJ-5", summary="Find me")
        with patch.object(provider.client, "get_issue", return_value=expected):
            result = provider.get_issue("PROJ-5")
            assert result.key == "PROJ-5"
            assert result.fields.summary == "Find me"

    def test_create_issue(self, provider):
        expected = _make_issue("PROJ-10", summary="New task")
        with patch.object(provider.client, "create_issue", return_value=expected) as mock_create:
            result = provider.create_issue(
                project_key="PROJ", summary="New task", description="Details", issue_type="Task", labels=["urgent"]
            )
            assert result.key == "PROJ-10"
            mock_create.assert_called_once_with(
                project_key="PROJ",
                summary="New task",
                description="Details",
                issue_type="Task",
                labels=["urgent"],
                assignee=None,
                extra_fields=None,
            )

    def test_create_issue_with_extra_fields(self, provider):
        expected = _make_issue("PROJ-11", summary="Story")
        custom = {"customfield_10016": 3, "priority": {"name": "High"}}
        with patch.object(provider.client, "create_issue", return_value=expected) as mock_create:
            provider.create_issue(
                project_key="PROJ", summary="Story", description="Details", issue_type="Story", extra_fields=custom
            )
            call_kwargs = mock_create.call_args.kwargs
            assert call_kwargs["extra_fields"] == custom

    def test_add_comment(self, provider):
        from common.jira_client.models import JiraComment

        expected = JiraComment(id="1", body="Looks good", author="Jane")
        with patch.object(provider.client, "add_comment", return_value=expected):
            result = provider.add_comment("PROJ-1", "Looks good")
            assert result.body == "Looks good"
            assert result.author == "Jane"

    def test_update_issue(self, provider):
        expected = _make_issue("PROJ-1", summary="Updated")
        with patch.object(provider.client, "update_issue", return_value=expected):
            result = provider.update_issue("PROJ-1", {"summary": "Updated"})
            assert result.fields.summary == "Updated"

    def test_list_issues_propagates_error(self, provider):
        with patch.object(provider.client, "list_issues", side_effect=JiraClientException("Jira failed")):
            with pytest.raises(JiraClientException) as exc_info:
                provider.list_issues()
            assert exc_info.value.status_code == 502
