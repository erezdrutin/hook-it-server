from datetime import datetime

from pydantic import BaseModel


class DepSerial(BaseModel):
    customer_dep: str
    enrollment_transaction_id: str
    bulk_transaction_id: str
    submission_date: datetime
    order_number: str
    order_date: datetime
    order_type: str
    delivery_number: str
    delivery_date: datetime
    device_id: str
    status: str
