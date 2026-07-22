from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    GOOGLE_API_KEY: str = ""

    UPLOAD_DIR: str = "/tmp/vjbrain/uploads"
    VECTORSTORE_DIR: str = "/tmp/vjbrain/vectorstore"

    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150

    TOP_K_DOCS: int = 6
    SCORE_THRESHOLD: float = 0.25

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
