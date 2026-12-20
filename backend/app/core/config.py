from functools import lru_cache
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "NEUROPATH API"
    environment: str = "development"
    debug: bool = False

    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7
    cookie_samesite: str = "lax"
    cookie_secure_override: bool | None = None
    cookie_domain: str | None = None

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    enable_hsts: bool = True
    hsts_max_age_seconds: int = 31536000
    upload_dir: str = "uploads/resumes"
    max_resume_size_mb: int = 10

    # Persistent Resume Storage ("local" for dev, "s3" for AWS S3 / Cloudflare R2)
    storage_backend: str = "local"
    s3_endpoint_url: str | None = None
    s3_bucket_name: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region: str = "auto"
    s3_use_ssl: bool = True

    # Optional AI Learning Assistant provider configuration (never exposed to frontend)
    ai_provider: str = "fallback"  # "openai", "gemini", or "fallback"
    ai_api_key: str | None = None
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str | None = None

    # Rate Limiting (SlowAPI)
    rate_limit_enabled: bool = True
    # Use "redis://:<password>@host:6379/0" for multi-worker production deployments.
    # "memory://" is suitable for single-worker local development only.
    rate_limit_storage_uri: str = "memory://"
    # Comma-separated list of explicit trusted reverse-proxy IPs allowed to supply X-Forwarded-For.
    rate_limit_trusted_proxies: str = ""
    rate_limit_login: str = "5/minute"
    rate_limit_register: str = "5/minute"
    rate_limit_resume_upload: str = "10/minute"
    rate_limit_ai_chat: str = "20/minute"
    rate_limit_mock_interview: str = "15/minute"

    @property
    def trusted_proxy_set(self) -> set[str]:
        return {ip.strip() for ip in self.rate_limit_trusted_proxies.split(",") if ip.strip()}

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if len(value) < 32 or value.startswith("CHANGE_ME"):
            raise ValueError(
                "JWT_SECRET_KEY must be set to a secure secret of at least 32 characters."
            )
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value or "CHANGE_ME" in value:
            raise ValueError(
                "DATABASE_URL must be configured with valid PostgreSQL credentials."
            )
        return value

    @model_validator(mode="after")
    def validate_production_cors(self) -> "Settings":
        if self.is_production and "*" in self.cors_origin_list:
            raise ValueError(
                "Wildcard '*' is forbidden in CORS_ORIGINS when ENVIRONMENT=production and credentials are enabled."
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
