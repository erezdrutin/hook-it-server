from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator

from common.async_priority_client.const import (
    CUSTOMER_ID_FIELDS,
    PRIORITY_CUSTOMER_ID_FIELD,
    PRIORITY_CUSTOMER_NAME_FIELD,
    PRIORITY_ORDER_DATE_FIELD,
)
from common.async_priority_client.utils import to_priority_date_str


class PriorityRestCustomerDetails(BaseModel):
    priority_customer_id: str = Field(default=None, alias=PRIORITY_CUSTOMER_ID_FIELD)
    customer_name: str = Field(default=None, alias=PRIORITY_CUSTOMER_NAME_FIELD)
    google_customer_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def extract_google_customer_ids(cls, data: Any) -> Any:
        if isinstance(data, dict):
            google_ids = [
                data.get(field).strip() for field in CUSTOMER_ID_FIELDS if data.get(field) and data.get(field).strip()
            ]
            data["google_customer_ids"] = list(dict.fromkeys(google_ids))
        return data

    class Config:
        populate_by_name = True


class PriorityRestCustomersResponse(BaseModel):
    customers: list[PriorityRestCustomerDetails] = Field(default=None, alias="value")

    class Config:
        populate_by_name = True


class PriorityOrderSubItemText(BaseModel):
    text: str = Field(default=None, alias="TEXT")

    class Config:
        populate_by_name = True


class PriorityOrderItem(BaseModel):
    sku: str = Field(default="GTEXT", alias="PARTNAME")
    short_description: str = Field(default=None, alias="PDES")
    sub_item: PriorityOrderSubItemText | None = Field(default=None, alias="ORDERITEMSTEXT_SUBFORM")
    supply_date: str = Field(default=to_priority_date_str(datetime.now()), alias="DUEDATE")
    purchase_price: float = Field(default=None, alias="PURCHASEPRICE")
    quantity: int = Field(default=1, alias="TQUANT")
    code: str = Field(default="$", alias="ICODE")

    class Config:
        populate_by_name = True


class PriorityOrderBody(BaseModel):
    customer_id: str = Field(default=None, alias=PRIORITY_CUSTOMER_ID_FIELD)
    order_date: str = Field(default=to_priority_date_str(datetime.now()), alias=PRIORITY_ORDER_DATE_FIELD)
    order_items: list[PriorityOrderItem] = Field(default=None, alias="ORDERITEMS_SUBFORM")
    code: str = Field(default="$", alias="CODE")
    google_domain: str = Field(default=None, alias="DETAILS")

    class Config:
        populate_by_name = True


class PriorityOrderResponse(BaseModel):
    order_id: str = Field(default=None, alias="ORDNAME")
    customer_id: str = Field(default=None, alias=PRIORITY_CUSTOMER_ID_FIELD)
    order_date: datetime = Field(default=None, alias=PRIORITY_ORDER_DATE_FIELD)

    class Config:
        populate_by_name = True


class PriorityClientOrderResult(BaseModel):
    data: PriorityOrderResponse | None = None
    error: Exception | None = None

    class Config:
        arbitrary_types_allowed = True


class PrioritySerialItem(BaseModel):
    serial: str | None = Field(default=None, alias="SERNUM")

    class Config:
        populate_by_name = True


class PriorityTransOrderItem(BaseModel):
    sku: str | None = Field(default=None, alias="PARTNAME")
    name: str | None = Field(default=None, alias="PDES")
    order: str | None = Field(default=None, alias="ORDNAME")
    invoice_num: str | None = Field(default=None, alias="IVNUM")
    eta: str | None = Field(default=None, alias="DUEDATEOI")
    pack_code: str | None = Field(default=None, alias="PACKCODE")
    serials: list[PrioritySerialItem] = Field(default_factory=list, alias="SERNTRANS_SUBFORM")

    class Config:
        populate_by_name = True


class PriorityDocumentItem(BaseModel):
    customer_id: str = Field(default=None, alias="CUSTNAME")
    customer_name: str = Field(default=None, alias="CDES")
    shipping_order_id: str = Field(default=None, alias="DOCNO")
    shipping_date: str = Field(default=None, alias="CURDATE")
    shipping_status: str = Field(default=None, alias="STATDES")
    source_id: int = Field(default=None, alias="DOC")
    trans_orders: list[PriorityTransOrderItem] = Field(default_factory=list, alias="TRANSORDER_D_SUBFORM")

    class Config:
        populate_by_name = True


class PriorityCustomerSerialsResponse(BaseModel):
    documents: list[PriorityDocumentItem] = Field(default_factory=list, alias="value")

    class Config:
        populate_by_name = True


class PriorityCustomerSerial(BaseModel):
    """Flattened serial data aligned with Asset and Product models."""

    customer_id: str
    customer_name: str
    source_id: str
    shipping_order_id: str
    shipping_date: str
    shipping_status: str
    order: str
    invoice_num: str | None
    eta: str | None
    sku: str
    name: str
    serial: str
    sent_to_dep: bool
