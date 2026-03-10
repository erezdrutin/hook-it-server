from services.hook_core.settings import get_settings

ASYNC_PRIORITY_HTTP_REQUEST_TIMEOUT = 10
CUSTOMER_ID_FIELDS = ["SPEC6", "SPEC7", "SPEC13", "SPEC14", "SPEC15"]

PRIORITY_DATE_FMT = "%Y-%m-%d"
PRIORITY_CUSTOMER_ID_FIELD = "CUSTNAME"
PRIORITY_CUSTOMER_NAME_FIELD = "CUSTDES"
PRIORITY_ORDER_DATE_FIELD = "CURDATE"

CUSTOMER_BY_GOOGLE_ID_ENDPOINT = (
    "CUSTOMERS?$filter={filter}&$select="
    f"{PRIORITY_CUSTOMER_ID_FIELD},"
    f"{PRIORITY_CUSTOMER_NAME_FIELD},{','.join(CUSTOMER_ID_FIELDS)}"
)

ORDER_CREATION_ENDPOINT = "ORDERS"

CUSTOMER_SERIALS_ENDPOINT = (
    "DOCUMENTS_D?$expand=TRANSORDER_D_SUBFORM($expand=SERNTRANS_SUBFORM)&$filter=CUSTNAME eq '{0}'"
)

PRIORITY_BASE_URL = (
    f"https://p.priority-connect.online/odata/Priority/tabp003a.ini/{get_settings().priority_project_id}/"
)

ORDER_UUID_FIELD = "order_uuid"
CUSTOMER_ID_FIELD = "customer_id"
ORDER_ITEMS_FIELD = "order_items"
ORDER_DATE_FIELD = "order_date"
