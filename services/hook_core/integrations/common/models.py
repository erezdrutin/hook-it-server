from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl  # HttpUrl used by UserModel


class UserModel(BaseModel):
    """Base user model that defines the common structure for all user types."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(description="Unique identifier for the user")
    full_name: str = Field(description="User's full name")
    email: EmailStr = Field(description="Primary email address")
    active: bool = Field(default=True, description="Whether the user account is active")
    phone: str | None = Field(None, description="Primary phone number")
    department: str | None = Field(None, description="User's department")
    image_url: HttpUrl | None = Field(None, description="URL to user's profile photo")
    tags: list[str] = Field(default_factory=list, description="User tags/roles")
    source: str | None = Field(None, description="Integration provider identifier")


class ProductModel(BaseModel):
    """Base product model that defines the common structure for all product types."""

    id: str = Field(description="Unique identifier for the product")
    name: str = Field(description="Product name")
    brand: str | None = Field(None, description="Product brand")
    platform: str | None = Field(None, description="Product platform")
    tags: list[str] = Field(default_factory=list, description="Product tags")
    description: str | None = Field(None, description="Product description")
    source: str | None = Field(None, description="Integration provider identifier")


class AssetModel(BaseModel):
    """Base asset model. All cross-entity associations use normalized refs.

    Refs point into the respective lists in AssetsResponse (products, users,
    storages, sites, locations, shipments). Raw denormalized strings are omitted
    in favour of these structured references.
    """

    id: str = Field(description="Unique identifier for the asset")
    serial: str | None = Field(None, description="Asset serial number")
    status: str | None = Field(None, description="Asset status (custody / storage)")

    checkin_date: datetime | None = Field(None, description="Asset check-in date")
    checkout_date: datetime | None = Field(None, description="Asset check-out date")
    created_at: datetime | None = Field(None, description="Asset creation date")

    cost: float | None = Field(None, description="Asset cost")
    tags: list[str] = Field(default_factory=list, description="Asset tags")
    image_url: HttpUrl | None = Field(None, description="URL to asset photo")
    source: str | None = Field(None, description="Integration provider identifier")

    # Normalized refs — set by providers, not by individual client models.
    product_ref: str | None = Field(None, description="Ref to products list by product id")
    user_ref: str | None = Field(None, description="Ref to users list by email (assigned assets)")
    storage_ref: str | None = Field(None, description="Ref to storages list by name (unassigned assets)")
    site_ref: str | None = Field(None, description="Ref to sites list by name")
    location_ref: str | None = Field(None, description="Ref to locations list by name")
    shipment_ref: str | None = Field(None, description="Ref to shipments list by name")
    supplier_ref: str | None = Field(None, description="Ref to suppliers list by name")


class SiteModel(BaseModel):
    """A unique site name extracted from provider asset data."""

    name: str
    source: str


class LocationModel(BaseModel):
    """A unique location name tied to a site, extracted from provider asset data."""

    name: str
    site_ref: str
    source: str


class StorageModel(BaseModel):
    """A storage area for unassigned assets; always tied to the provider's const virtual site."""

    name: str
    site_ref: str
    source: str


class ShipmentModel(BaseModel):
    """A shipment record referenced by assets."""

    name: str
    source: str
    site_ref: str | None = None
    supplier_ref: str | None = None


class SupplierModel(BaseModel):
    """A supplier record referenced by assets."""

    name: str
    source: str


class AssetUserModel(BaseModel):
    """A user derived from the email of an asset assignment."""

    email: str
    source: str


class AssetsResponse(BaseModel):
    assets: list[AssetModel]
    products: list[ProductModel]
    sites: list[SiteModel] = []
    locations: list[LocationModel] = []
    storages: list[StorageModel] = []
    shipments: list[ShipmentModel] = []
    suppliers: list[SupplierModel] = []
    users: list[AssetUserModel] = []


class ValidateResponse(BaseModel):
    valid: bool
    error: str | None = None


class AssetResponse(BaseModel):
    asset: AssetModel
    product: ProductModel


class MessagePayload(BaseModel):
    channel: str
    text: str


class NotificationResponse(BaseModel):
    success: bool
    message_id: str | None
    channel: str
