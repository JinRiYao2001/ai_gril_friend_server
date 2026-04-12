from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql+asyncpg://aigf:aigf_password@localhost:5432/aigf"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days

    # S3 / MinIO
    aws_access_key_id: str = "aigf_minio"
    aws_secret_access_key: str = "aigf_minio_password"
    aws_s3_bucket: str = "aigf-local"
    aws_s3_endpoint_url: Optional[str] = "http://localhost:9000"  # None = real AWS
    aws_s3_region: str = "us-east-1"

    # Local LLM proxy (LM Studio / Ollama / vLLM compatible)
    llm_base_url: str = "http://localhost:9090/v1"
    llm_api_key: str = "test"
    llm_model: str = "llm"
    llm_embedding_model: str = "embedding"
    llm_embedding_dim: int = 1024

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None

    # LangSmith tracing（留空则不启用）
    langchain_tracing_v2: bool = False
    langchain_api_key: Optional[str] = None
    langchain_project: str = "ai-girlfriend"
    langchain_endpoint: str = "https://api.smith.langchain.com"


settings = Settings()
