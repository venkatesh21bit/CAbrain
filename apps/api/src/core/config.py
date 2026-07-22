from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    GOOGLE_API_KEY: str = ""

    # Storage root – all subdirs are created at startup
    STORAGE_DIR: str = "/tmp/vjbrain"

    # Derived paths (computed as properties so they update with STORAGE_DIR)
    @property
    def UPLOAD_DIR(self) -> str:
        return f"{self.STORAGE_DIR}/uploads"

    @property
    def VECTORSTORE_DIR(self) -> str:
        return f"{self.STORAGE_DIR}/vectorstore"

    @property
    def DB_PATH(self) -> str:
        return f"{self.STORAGE_DIR}/registry.db"

    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150

    TOP_K_DOCS: int = 8
    SCORE_THRESHOLD: float = 0.20

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
