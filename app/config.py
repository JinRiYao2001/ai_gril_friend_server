from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str = "redis://localhost:6379"

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080

    llm_base_url: str = "http://localhost:8080/v1"
    llm_api_key: str = "test"
    llm_model: str = "llm"

    dev_mode: bool = False


settings = Settings()
