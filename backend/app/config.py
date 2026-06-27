from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    APP_ENV: str = "production"
    DB_DRIVER: str = "sqlite"
    DB_MYSQL_HOST: str = "localhost"
    DB_MYSQL_NAME: str = "vmitrcart_vendors"
    DB_MYSQL_USER: str = "root"
    DB_MYSQL_PASS: str = ""
    DB_HOST: str = "db"
    DB_PORT: int = 3306
    DB_NAME: str = "vendor_portal"
    DB_USER: str = "root"
    DB_PASS: str = "root_password"
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    SHOPIFY_STORE: str = "your-store.myshopify.com"
    SHOPIFY_API_KEY: str = ""
    SHOPIFY_API_PASSWORD: str = ""
    SHOPIFY_API_VERSION: str = "2024-01"
    SHOPIFY_WEBHOOK_SECRET: Optional[str] = ""
    STORE_NAME: str = "VMITR CART"
    STORE_URL: str = "https://your-store.myshopify.com"
    PORTAL_URL: str = "http://localhost:8000"
    ADMIN_EMAIL: str = "support@example.com"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE: int = 5242880
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5500,http://localhost:5173,http://localhost:8000"
    SHIPROCKET_EMAIL: str = ""
    SHIPROCKET_PASSWORD: str = ""
    TWILIO_ACCOUNT_SID: Optional[str] = ""
    TWILIO_AUTH_TOKEN: Optional[str] = ""
    TWILIO_PHONE_NUMBER: Optional[str] = ""

    @property
    def DATABASE_URL(self) -> str:
        if self.DB_DRIVER == "mysql":
            return f"mysql+aiomysql://{self.DB_MYSQL_USER}:{self.DB_MYSQL_PASS}@{self.DB_MYSQL_HOST}:3306/{self.DB_MYSQL_NAME}"
        return "sqlite+aiosqlite:///./vendor_portal.db"

    @property
    def SYNC_DATABASE_URL(self) -> str:
        if self.DB_DRIVER == "mysql":
            return f"mysql+pymysql://{self.DB_MYSQL_USER}:{self.DB_MYSQL_PASS}@{self.DB_MYSQL_HOST}:3306/{self.DB_MYSQL_NAME}"
        return "sqlite:///./vendor_portal.db"

    class Config:
        import os
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
        case_sensitive = False

settings = Settings()
