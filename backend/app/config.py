from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    database_url: str = "sqlite:///./safefinds.db"
    chroma_dir: str = "./chroma_db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3000"


settings = Settings()