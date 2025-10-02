from pydantic import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./dev.db"
    API_KEY: str = "secret-demo-key"
    RATE_LIMIT_PER_MIN: int = 120

    # JWT settings
    JWT_SECRET: str = "change-me-supersecret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"


settings = Settings()
