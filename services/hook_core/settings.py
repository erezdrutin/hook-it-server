from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: Literal["dev", "prod"] = "dev"
    hook_core_port: int = 8001

    # SYSTEM ADMINISTRATOR USERNAME & PASSWORD
    admin_user: str
    admin_password: str

    # CONFIGURATION FILES:
    logger_config: str = "config/logger.json"

    nango_secret_key: str = ""

    # CORS:
    cors_allowed_origins: list[str]

    # GWS LICENSES:
    google_license_secrets_path: str = ""
    google_license_admin_email: str = ""

    # API KEYS:
    valid_api_keys: list[str] = Field(default_factory=list, json_schema_extra={"env": "VALID_API_KEYS"})
    whitelisted_routes: list[str] = Field(default_factory=list, json_schema_extra={"env": "WHITELISTED_ROUTES"})

    # Priority:
    priority_api_key: str
    priority_project_id: str

    # DEP
    gcp_dep_project_id: str

    # Google Billing:
    google_billing_project_id: str

    # Nango:
    nango_secret_key: str
    nango_public_key: str

    # Database:
    session_pooled_db_url: str = None
    transaction_pooled_db_url: str = "postgresql+asyncpg://localhost:5432/example"
    database_pool_size: int = 10
    database_pool_max_overflow: int = 5
    database_echo: bool = False

    # Supabase:
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str

    # Supabase system user (for internal/seed authentication):
    supabase_auth_system_user: str = ""
    supabase_auth_system_password: str = ""

    # Supabase JWT:
    supabase_jwt_key: str
    supabase_jwt_discovery_url: str

    class Config:
        env_file = ".env"
        extra = "ignore"

    def __init__(self, **kwargs):
        print("▶️  Initializing Settings (reading .env)...")
        super().__init__(**kwargs)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()
