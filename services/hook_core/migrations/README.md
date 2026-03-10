# Migrations

## Setup

Start local database:
```bash
docker compose -f services/hook_core/migrations/docker-compose.local.db.yml up -d
```

Ensure `DATABASE_URL` is set in `.env`:
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/hook_core
```

## Commands

Run from repo root:

```bash
# Apply migrations
services/hook_core/migrations/alembic.sh upgrade head

# Rollback one migration
services/hook_core/migrations/alembic.sh downgrade -1

# Generate new migration after model changes
services/hook_core/migrations/alembic.sh revision --autogenerate -m "description"

# View current version
services/hook_core/migrations/alembic.sh current
```
