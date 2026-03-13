from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "API-Shield"
    VERSION: str = "1.0.0"
    DATABASE_URL: str = "sqlite:///./scanner.db"
    MAX_CONCURRENT_SCANS: int = 5
    REQUEST_TIMEOUT: int = 10
    MAX_REQUESTS_PER_ENDPOINT: int = 25
    SCAN_DELAY: float = 0.3
    ALLOWED_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    class Config:
        env_file = ".env"


settings = Settings()
