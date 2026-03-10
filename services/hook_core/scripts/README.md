# Seed Script

Populate database with demo data for a specific workspace.

## Usage

```bash
PYTHONPATH=. python services/hook_core/scripts/seed.py
```

## What It Creates

- 100 assets
- 30 accounts
- 25 licenses
- 15 products, tasks, templates
- 12 shipments
- 10 locations
- 5 suppliers, storages
- 3 sites, integrations
- 50 events

Plus historical updates for demo purposes.

## Configuration

Edit `seed.py` constants:
- `WORKSPACE_ID` - default: "demo-ws"
- `USER_ID` - default: "admin@example.com"
- `ASSET_COUNT` - scales all other entities
