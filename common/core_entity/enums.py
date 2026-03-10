from enum import Enum


class TaskType(str, Enum):
    ASSET = "Asset"
    ACCOUNT = "Account"
    PRODUCT = "Product"
    SUPPLIER = "Supplier"
    SITE = "Site"
    LOCATION = "Location"
    STORAGE = "Storage"
    SHIPMENT = "Shipment"
    LICENSE = "License"
    INTEGRATION = "Integration"
    TEMPLATE = "Template"


class TaskOperation(str, Enum):
    CREATE = "Create"
    UPDATE = "Update"
    DELETE = "Delete"
    SYNC = "Sync"


class TaskRecurrence(str, Enum):
    ONE_TIME = "OneTime"
    RECURRING = "Recurring"


class TaskStatus(str, Enum):
    PENDING = "Pending"
    SUCCESS = "Success"
    ERROR = "Error"
    ARCHIVED = "Archived"
