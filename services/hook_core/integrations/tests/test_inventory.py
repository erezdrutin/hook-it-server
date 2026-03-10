"""Sanity tests for the unified inventory aggregator."""

from unittest.mock import AsyncMock, patch

import pytest

from services.hook_core.integrations.common.models import (
    AssetModel,
    AssetsResponse,
    AssetUserModel,
    LocationModel,
    ProductModel,
    SiteModel,
    StorageModel,
)
from services.hook_core.inventory.aggregator import InventoryAggregator
from services.hook_core.inventory.models import (
    InventoryCredentials,
    JamfInventoryCredentials,
    JumpCloudInventoryCredentials,
)


def _product(product_id: str = "MBP18,1", source: str = "jamf") -> ProductModel:
    return ProductModel(id=product_id, name="MacBook Pro", brand="Apple", source=source)


def _asset(
    asset_id: str = "1",
    site_ref: str | None = "HQ",
    location_ref: str | None = "Room 1",
    user_ref: str | None = "user@example.com",
    storage_ref: str | None = None,
    product_ref: str | None = "MBP18,1",
    source: str = "jamf",
) -> AssetModel:
    return AssetModel(
        id=asset_id,
        serial="SN1",
        status="custody" if user_ref else "storage",
        source=source,
        product_ref=product_ref,
        site_ref=site_ref,
        location_ref=location_ref,
        user_ref=user_ref,
        storage_ref=storage_ref,
    )


def _response(
    *assets: AssetModel,
    products: list[ProductModel] | None = None,
    sites: list[SiteModel] | None = None,
    locations: list[LocationModel] | None = None,
    users: list[AssetUserModel] | None = None,
    storages: list[StorageModel] | None = None,
    source: str = "jamf",
) -> AssetsResponse:
    return AssetsResponse(
        assets=list(assets),
        products=products if products is not None else [_product(source=source)],
        sites=sites if sites is not None else [],
        locations=locations if locations is not None else [],
        users=users if users is not None else [],
        storages=storages if storages is not None else [],
    )


class TestInventoryAggregatorProducts:
    def test_merge_empty_results_returns_empty_response(self):
        result = InventoryAggregator().merge({})
        assert result == AssetsResponse(assets=[], products=[], sites=[], locations=[], storages=[], users=[])

    def test_merge_preserves_product_source(self):
        result = InventoryAggregator().merge({"jamf": _response(_asset())})
        assert result.products[0].source == "jamf"

    def test_merge_deduplicates_products_by_id_case_insensitive(self):
        results = {
            "jumpcloud": _response(products=[_product("mbp", source="jumpcloud")]),
            "jamf": _response(products=[_product("MBP", source="jamf")]),
        }
        result = InventoryAggregator().merge(results)
        assert len(result.products) == 1
        assert result.products[0].source == "jamf"  # jamf has higher priority

    def test_merge_jamf_wins_over_jumpcloud_for_same_product(self):
        results = {
            "jumpcloud": _response(
                products=[ProductModel(id="MBP", name="JC Version", brand="Apple", source="jumpcloud")]
            ),
            "jamf": _response(products=[ProductModel(id="MBP", name="Jamf Version", brand="Apple", source="jamf")]),
        }
        result = InventoryAggregator().merge(results)
        assert result.products[0].name == "Jamf Version"


class TestInventoryAggregatorAssets:
    def test_merge_preserves_asset_source(self):
        result = InventoryAggregator().merge({"jamf": _response(_asset(source="jamf"))})
        assert result.assets[0].source == "jamf"

    def test_merge_preserves_all_refs_on_asset(self):
        asset = _asset(product_ref="MBP18,1", user_ref="alice@example.com", site_ref="HQ", location_ref="Room 1")
        result = InventoryAggregator().merge({"jamf": _response(asset)})
        a = result.assets[0]
        assert a.product_ref == "MBP18,1"
        assert a.user_ref == "alice@example.com"
        assert a.site_ref == "HQ"
        assert a.location_ref == "Room 1"
        assert a.storage_ref is None

    def test_merge_preserves_storage_ref_for_unassigned_asset(self):
        asset = _asset(user_ref=None, storage_ref="jamf-synced")
        result = InventoryAggregator().merge({"jamf": _response(asset)})
        assert result.assets[0].storage_ref == "jamf-synced"
        assert result.assets[0].user_ref is None

    def test_merge_assets_not_deduplicated_across_providers(self):
        results = {
            "jamf": _response(_asset(asset_id="j1")),
            "jumpcloud": _response(_asset(asset_id="jc1", source="jumpcloud")),
        }
        result = InventoryAggregator().merge(results)
        assert len(result.assets) == 2


class TestInventoryAggregatorSites:
    def test_merge_combines_sites_from_all_providers(self):
        jamf_sites = [SiteModel(name="jamf-synced", source="jamf"), SiteModel(name="HQ", source="jamf")]
        jc_sites = [SiteModel(name="jumpcloud-synced", source="jumpcloud")]
        results = {"jamf": _response(sites=jamf_sites), "jumpcloud": _response(sites=jc_sites)}
        result = InventoryAggregator().merge(results)
        site_names = {s.name for s in result.sites}
        assert {"jamf-synced", "HQ", "jumpcloud-synced"} == site_names

    def test_merge_deduplicates_sites_case_insensitive(self):
        sites = [SiteModel(name="HQ", source="jamf"), SiteModel(name="hq", source="jamf")]
        result = InventoryAggregator().merge({"jamf": _response(sites=sites)})
        assert len(result.sites) == 1

    def test_merge_higher_priority_provider_wins_on_site_conflict(self):
        results = {
            "jumpcloud": _response(sites=[SiteModel(name="HQ", source="jumpcloud")]),
            "jamf": _response(sites=[SiteModel(name="HQ", source="jamf")]),
        }
        result = InventoryAggregator().merge(results)
        hq_site = next(s for s in result.sites if s.name == "HQ")
        assert hq_site.source == "jamf"


class TestInventoryAggregatorLocations:
    def test_merge_combines_locations_from_providers(self):
        locs = [LocationModel(name="Room 1", site_ref="HQ", source="jamf")]
        result = InventoryAggregator().merge({"jamf": _response(locations=locs)})
        assert len(result.locations) == 1
        assert result.locations[0].name == "Room 1"
        assert result.locations[0].site_ref == "HQ"

    def test_merge_deduplicates_locations_by_name_and_site_ref(self):
        locs = [
            LocationModel(name="Room 1", site_ref="HQ", source="jamf"),
            LocationModel(name="room 1", site_ref="hq", source="jamf"),
        ]
        result = InventoryAggregator().merge({"jamf": _response(locations=locs)})
        assert len(result.locations) == 1

    def test_merge_no_locations_when_provider_has_none(self):
        result = InventoryAggregator().merge({"jamf": _response(locations=[])})
        assert result.locations == []


class TestInventoryAggregatorUsers:
    def test_merge_combines_users_from_providers(self):
        users = [AssetUserModel(email="alice@example.com", source="jamf")]
        result = InventoryAggregator().merge({"jamf": _response(users=users)})
        assert len(result.users) == 1
        assert result.users[0].email == "alice@example.com"
        assert result.users[0].source == "jamf"

    def test_merge_deduplicates_users_by_email_case_insensitive(self):
        results = {
            "jumpcloud": _response(users=[AssetUserModel(email="Alice@Example.COM", source="jumpcloud")]),
            "jamf": _response(users=[AssetUserModel(email="alice@example.com", source="jamf")]),
        }
        result = InventoryAggregator().merge(results)
        assert len(result.users) == 1
        assert result.users[0].source == "jamf"  # jamf wins (higher priority)

    def test_merge_no_users_when_provider_has_none(self):
        result = InventoryAggregator().merge({"jamf": _response(users=[])})
        assert result.users == []


class TestInventoryAggregatorStorages:
    def test_merge_combines_storages_from_providers(self):
        storages = [StorageModel(name="jamf-synced", site_ref="jamf-synced", source="jamf")]
        result = InventoryAggregator().merge({"jamf": _response(storages=storages)})
        assert len(result.storages) == 1
        assert result.storages[0] == StorageModel(name="jamf-synced", site_ref="jamf-synced", source="jamf")

    def test_merge_storage_ref_on_asset_matches_storage_in_list(self):
        storages = [StorageModel(name="jamf-synced", site_ref="jamf-synced", source="jamf")]
        asset = _asset(user_ref=None, storage_ref="jamf-synced")
        result = InventoryAggregator().merge({"jamf": _response(asset, storages=storages)})
        asset_storage_ref = result.assets[0].storage_ref
        storage_names = {s.name for s in result.storages}
        assert asset_storage_ref in storage_names

    def test_merge_deduplicates_storages_by_name(self):
        storages = [
            StorageModel(name="jamf-synced", site_ref="jamf-synced", source="jamf"),
            StorageModel(name="jamf-synced", site_ref="jamf-synced", source="jamf"),
        ]
        result = InventoryAggregator().merge({"jamf": _response(storages=storages)})
        assert len(result.storages) == 1


class TestInventoryAggregatorSync:
    @pytest.mark.asyncio
    async def test_sync_no_credentials_returns_empty(self):
        result = await InventoryAggregator().sync(InventoryCredentials())
        assert result == AssetsResponse(assets=[], products=[], sites=[], locations=[], storages=[], users=[])

    @pytest.mark.asyncio
    async def test_sync_failed_provider_is_excluded(self):
        credentials = InventoryCredentials(
            jamf=JamfInventoryCredentials(url="https://jamf.example.com", client_id="c", client_secret="s"),
            jumpcloud=JumpCloudInventoryCredentials(api_key="key"),
        )
        jamf_result = _response(_asset())
        with patch.object(InventoryAggregator, "get_all", new_callable=AsyncMock, return_value={"jamf": jamf_result}):
            result = await InventoryAggregator().sync(credentials)
        assert len(result.assets) == 1
        assert result.assets[0].source == "jamf"
