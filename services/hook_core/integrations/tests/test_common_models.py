"""Sanity tests for common integration models."""

from datetime import datetime

from services.hook_core.integrations.common.models import (
    AssetModel,
    AssetResponse,
    AssetsResponse,
    MessagePayload,
    NotificationResponse,
    ProductModel,
    UserModel,
)


class TestUserModel:
    def test_create_with_required_fields(self):
        user = UserModel(id="u1", full_name="John Doe", email="john@example.com")
        assert user.id == "u1"
        assert user.full_name == "John Doe"
        assert user.email == "john@example.com"
        assert user.active is True
        assert user.tags == []

    def test_create_with_all_fields(self):
        user = UserModel(
            id="u2",
            full_name="Jane Doe",
            email="jane@example.com",
            active=False,
            phone="+1234567890",
            department="Engineering",
            tags=["Admin"],
        )
        assert user.active is False
        assert user.phone == "+1234567890"
        assert user.department == "Engineering"
        assert user.tags == ["Admin"]


class TestAssetModel:
    def test_create_minimal(self):
        asset = AssetModel(id="a1")
        assert asset.id == "a1"
        assert asset.serial is None
        assert asset.status is None
        assert asset.tags == []

    def test_create_full(self):
        now = datetime.now()
        asset = AssetModel(
            id="a2",
            serial="SN123",
            product_ref="p1",
            user_ref="john@example.com",
            status="custody",
            created_at=now,
            tags=["tag1"],
        )
        assert asset.serial == "SN123"
        assert asset.status == "custody"
        assert asset.created_at == now


class TestProductModel:
    def test_create(self):
        product = ProductModel(id="p1", name="MacBook Pro")
        assert product.id == "p1"
        assert product.name == "MacBook Pro"
        assert product.brand is None


class TestResponseModels:
    def test_assets_response(self):
        resp = AssetsResponse(assets=[AssetModel(id="a1")], products=[ProductModel(id="p1", name="Test")])
        assert len(resp.assets) == 1
        assert len(resp.products) == 1

    def test_asset_response(self):
        resp = AssetResponse(asset=AssetModel(id="a1"), product=ProductModel(id="p1", name="Test"))
        assert resp.asset.id == "a1"

    def test_message_payload(self):
        payload = MessagePayload(channel="#general", text="Hello")
        assert payload.channel == "#general"
        assert payload.text == "Hello"

    def test_notification_response(self):
        resp = NotificationResponse(success=True, message_id="123.456", channel="C123")
        assert resp.success is True
        assert resp.message_id == "123.456"
