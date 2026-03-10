"""Seed script configuration — edit these to customise the seed run."""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Organization
# ---------------------------------------------------------------------------
ORGANIZATION_NAME = "Demo Organization"
ORGANIZATION_SLUG = "demo-org"
CREATED_BY = "acca4402-8b5c-4648-8a45-b787aa4a51a6"

# ---------------------------------------------------------------------------
# Scale
# ---------------------------------------------------------------------------
ASSET_COUNT = 100  # base unit; everything else scales from this

RATIOS: dict[str, float] = {
    "sites": 3,
    "locations": 10,
    "storages": 5,
    "suppliers": 5,
    "products": 15,
    "accounts": 30,
    "shipments": 12,
    "licenses": 25,
    "integrations": 3,
    "events": 50,
    "tasks": 15,
    "templates": 4,
}


def scaled(name: str) -> int:
    return max(1, math.ceil(RATIOS[name] * ASSET_COUNT / 100))


# ---------------------------------------------------------------------------
# Catalog data
# ---------------------------------------------------------------------------
DEPARTMENTS = [
    "Engineering",
    "Product",
    "Design",
    "Sales",
    "Marketing",
    "Finance",
    "HR",
    "Legal",
    "Operations",
    "Support",
]

LOCATION_NAMES = [
    "Floor 1",
    "Floor 2",
    "Floor 3",
    "Open Space A",
    "Open Space B",
    "Meeting Room 1",
    "Meeting Room 2",
    "Server Room",
    "Reception",
    "Kitchen",
    "Lab",
    "Workshop",
    "Training Room",
    "Exec Suite",
]

STORAGE_NAMES = [
    "IT Closet",
    "Main Warehouse",
    "Storage Room A",
    "Storage Room B",
    "Loading Dock",
    "Secure Cage",
    "Overflow Storage",
]

PRODUCT_CATALOG: list[tuple[str, str, str]] = [
    ('MacBook Pro 14"', "Apple", "MBP-14"),
    ('MacBook Pro 16"', "Apple", "MBP-16"),
    ("MacBook Air M3", "Apple", "MBA-M3"),
    ("ThinkPad X1 Carbon", "Lenovo", "TP-X1C"),
    ("Dell XPS 15", "Dell", "XPS-15"),
    ("Dell Latitude 5540", "Dell", "LAT-5540"),
    ("iPhone 15 Pro", "Apple", "IP15P"),
    ("Galaxy S24", "Samsung", "GS24"),
    ("Magic Keyboard", "Apple", "MK-01"),
    ("MX Master 3S", "Logitech", "MXM-3S"),
    ("Thunderbolt Display", "Apple", "TB-DSP"),
    ("UltraSharp U2723QE", "Dell", "U2723"),
    ("Poly Studio P21", "Poly", "PS-P21"),
    ("AirPods Pro", "Apple", "APP-2"),
    ("Jabra Evolve2 75", "Jabra", "JE2-75"),
    ("Cisco Meraki MR46", "Cisco", "MR46"),
    ("YubiKey 5 NFC", "Yubico", "YK5-NFC"),
    ('iPad Pro 12.9"', "Apple", "IPAD-129"),
    ("Surface Pro 9", "Microsoft", "SP-9"),
    ("Pixel 8", "Google", "PX-8"),
]

SUPPLIER_NAMES = ["CDW", "SHI International", "Insight Enterprises", "Connection", "Zones", "SoftwareOne", "Presidio"]

INTEGRATION_PROVIDERS = ["jamf", "google-workspace", "okta", "jumpcloud", "microsoft-entra", "slack", "jira"]

EVENT_NAMES = [
    "asset.created",
    "asset.assigned",
    "asset.returned",
    "asset.disposed",
    "account.created",
    "account.disabled",
    "shipment.received",
    "license.assigned",
    "license.revoked",
    "integration.synced",
    "task.completed",
    "task.failed",
]

# ---------------------------------------------------------------------------
# Pre-defined notes (domain-specific, used across generators)
# ---------------------------------------------------------------------------
SITE_NOTES = [
    "Main headquarters — badge access required.",
    "Regional branch, recently renovated.",
    "Shared co-working space, hot-desking enabled.",
    "Temporary office during campus expansion.",
    "Primary data-centre facility — restricted entry.",
    "Client-facing office, visitor sign-in mandatory.",
]

LOCATION_NOTES = [
    "Reserved for engineering team.",
    "Open to all staff during business hours.",
    "Requires facilities booking in advance.",
    "Adjacent to fire exit — keep clear.",
    "HVAC unit serviced quarterly.",
    "Soundproofed — suitable for calls.",
]

STORAGE_NOTES = [
    "Locked — contact IT for access.",
    "Climate-controlled for sensitive hardware.",
    "High-value items only; requires dual sign-off.",
    "Overflow from main warehouse.",
    "Contains decommissioned equipment pending disposal.",
    "Cage shared with facilities team.",
]

SUPPLIER_NOTES = [
    "Preferred vendor — net-30 payment terms.",
    "Secondary hardware supplier, used for overflow.",
    "Government-contract pricing in effect.",
    "New vendor — under 90-day evaluation.",
    "Exclusive reseller agreement until Q4.",
    "SLA: next-business-day replacement.",
]

SHIPMENT_NOTES = [
    "Fragile — handle with care.",
    "Priority delivery, signed for on arrival.",
    "Partial order — remainder ships next week.",
    "Returned from previous vendor; inspect before deployment.",
    "Expedited shipping requested by department head.",
    "Includes customs documentation.",
]

PRODUCT_DESCRIPTIONS = [
    "Standard-issue device for engineering hires.",
    "High-performance model for design and video teams.",
    "Compact and lightweight for frequent travellers.",
    "Approved for secure remote-access environments.",
    "Recommended for executive and senior-staff allocation.",
    "Entry-level unit suitable for ops and support roles.",
]
