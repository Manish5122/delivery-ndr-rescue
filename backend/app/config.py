from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    eval_enabled: bool = True
    database_url: str = "sqlite:///./dellivery.db"
    redis_url: str = "redis://localhost:6379/0"
    tms_base_url: str = "https://d1koyi9gmfyw6w.cloudfront.net"
    tms_api_key: str = ""
    llm_provider: str = "rules"
    llm_api_key: str = ""
    llm_model: str = ""
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
