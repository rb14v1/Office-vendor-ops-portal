from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_JWT_SECRET_LENGTH = 32

# Placeholder values that have appeared in this repository and must never be
# used to sign tokens.
_KNOWN_INSECURE_SECRETS = frozenset(
    {
        "change-me-in-env",
        "replace-with-a-long-random-string-of-at-least-32-chars",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Office Vendor Ops Portal"
    mongo_url: str = "mongodb://localhost:27017"
    mongo_db: str = "office_vendor_ops"
    # Required: must be supplied via the JWT_SECRET environment variable (or a
    # secrets manager that populates it). There is intentionally no default.
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    @field_validator("jwt_secret")
    @classmethod
    def _validate_jwt_secret(cls, value: str) -> str:
        value = value.strip()
        if value in _KNOWN_INSECURE_SECRETS:
            raise ValueError(
                "JWT_SECRET is set to a known placeholder value; generate a unique random secret"
            )
        if len(value) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET must be at least {MIN_JWT_SECRET_LENGTH} characters long"
            )
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
