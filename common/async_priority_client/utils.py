from datetime import datetime

from common.async_priority_client.const import CUSTOMER_ID_FIELDS, PRIORITY_DATE_FMT


def check_google_id(operator: str, value: str) -> list[str]:
    """Generate conditions for all customer ID fields with given operator and value."""
    return [f"{field} {operator} '{value}'" for field in CUSTOMER_ID_FIELDS]


def concatenate_customer_ids(customer_ids: list[str]) -> str:
    """e.g.: SPEC6 eq '{customer_id}' OR SPEC7 eq '{customer_id}' OR ..."""
    conditions = []
    for customer_id in customer_ids:
        conditions.extend(check_google_id("eq", customer_id))
    return " OR ".join(conditions)


def concatenate_customer_ids_fields() -> str:
    """e.g.: SPEC6 ne '' OR SPEC7 ne '' OR SPEC13 ne '' OR SPEC14 ne '' OR SPEC15 ne ''"""
    return " OR ".join(check_google_id("ne", ""))


def to_priority_date_str(d: datetime) -> str:
    return d.strftime(PRIORITY_DATE_FMT)
