import os
from dataclasses import dataclass


def _bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql+asyncpg://app:app@localhost:5432/inventory"
    )
    # Convenience for local runs and tests. In production the schema is managed
    # by migrations, so this stays off.
    create_tables: bool = _bool(os.getenv("CREATE_TABLES", "false"))
    version: str = os.getenv("APP_VERSION", "dev")


settings = Settings()
