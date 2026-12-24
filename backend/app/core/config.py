"""Application settings loaded from environment variables / .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. All values come from env or backend/.env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "MaatLabor"
    APP_ENV: str = "development"

    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    CORS_ORIGINS: str = ""

    # Email
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    SMTP_FROM: str = ""
    SMTP_TLS: bool = True

    # Stripe (v1 snapshot webhook)
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    # Stripe (v2 thin webhook)
    STRIPE_WEBHOOK_THIN_SECRET: str = ""

    CHECKOUT_SUCCESS_URL: str = "http://localhost:8081/?checkout=success"
    CHECKOUT_CANCEL_URL: str = "http://localhost:8081/?checkout=cancel"

    # Stripe Connect
    CONNECT_COUNTRY: str = "US"
    CONNECT_RETURN_URL: str = "http://localhost:8081/?connect=return"
    CONNECT_REFRESH_URL: str = "http://localhost:8081/?connect=refresh"

    # Marketplace economics
    PLATFORM_FEE_BPS: int = 1500

    def cors_origins(self) -> list[str]:
        """Parse CORS_ORIGINS into a clean list. Empty → deny-all (no wildcard)."""
        if not self.CORS_ORIGINS:
            return []
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()