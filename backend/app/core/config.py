"""Central environment configuration for the HELA API."""
import os
from functools import lru_cache


class Settings:
    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "HELA Smart Sacco API")
        self.environment = os.getenv("APP_ENV", "development").lower()
        self.database_url = self._database_url(os.getenv("DATABASE_URL", "sqlite:///./hela_dev.db"))

        self.jwt_secret = os.getenv("JWT_SECRET", "local-development-secret-change-before-deploy")
        if self.environment == "production" and self.jwt_secret == "local-development-secret-change-before-deploy":
            raise RuntimeError("Set a unique JWT_SECRET environment variable in production.")

        self.data_encryption_key = os.getenv("DATA_ENCRYPTION_KEY", "oZNwNvf_7Mu-EavnyLTzDhRRilddzp72snkvGUva4Kg=")
        self.pii_hash_secret = os.getenv("PII_HASH_SECRET", self.jwt_secret)
        if self.environment == "production" and "PII_HASH_SECRET" not in os.environ:
            raise RuntimeError("Set a unique PII_HASH_SECRET environment variable in production.")
        if self.environment == "production" and "DATA_ENCRYPTION_KEY" not in os.environ:
            raise RuntimeError("Set a unique DATA_ENCRYPTION_KEY Fernet key in production.")

        self.initial_admin_enabled = os.getenv("INITIAL_ADMIN_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
        self.initial_admin_username = os.getenv("INITIAL_ADMIN_USERNAME", "").strip()
        self.initial_admin_name = os.getenv("INITIAL_ADMIN_NAME", "").strip()
        self.initial_admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "")

        self.access_token_minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))
        self.mpesa_environment = os.getenv("MPESA_ENV", "sandbox").lower()
        self.mpesa_consumer_key = os.getenv("MPESA_CONSUMER_KEY", "")
        self.mpesa_consumer_secret = os.getenv("MPESA_CONSUMER_SECRET", "")
        self.mpesa_shortcode = os.getenv("MPESA_SHORTCODE", "")
        self.mpesa_passkey = os.getenv("MPESA_PASSKEY", "")
        self.mpesa_callback_url = os.getenv("MPESA_CALLBACK_URL", "")
        self.mpesa_transaction_type = os.getenv("MPESA_TRANSACTION_TYPE", "CustomerPayBillOnline")

        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,https://hela.elyunolabs.com",
        )
        self.cors_origins = [item.strip() for item in raw_origins.split(",") if item.strip()]

    @staticmethod
    def _database_url(value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
