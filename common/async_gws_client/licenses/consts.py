from common.async_gws_client.glskus import _SKUS

RESELLER_API_SCOPES = ["https://www.googleapis.com/auth/apps.order"]
RESELLER_API_BASE_URL = "https://reseller.googleapis.com/apps/reseller/v1"
ANNUAL_PLAN_NAMES = {"ANNUAL_MONTHLY_PAY", "ANNUAL_YEARLY_PAY"}

LICENSING_API_BASE_URL = "https://licensing.googleapis.com/apps/licensing/v1"
NANGO_INTEGRATION_ID = "google-workspace"
NANGO_CONNECTION_ID = "google-workspace-licenses"

SKU_TO_PRODUCT_ID: dict[str, str] = {sku_id: data["product"] for sku_id, data in _SKUS.items()}
