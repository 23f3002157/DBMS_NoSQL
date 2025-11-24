from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "rag_app"
    chunk_size: int = 800
    chunk_overlap: int = 200
    faiss_index_path: str = str(Path("data/faiss.index"))
    faiss_meta_path: str = str(Path("data/id_map.json"))
    uploads_dir: str = str(Path("storage/uploads"))
    top_k: int = 4
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    aipipe_api_key: str | None = None

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    return Settings()

