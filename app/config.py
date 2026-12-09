import os


class Settings:
    """App configuration from environment variables."""

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./collabboard.db")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))


settings = Settings()
