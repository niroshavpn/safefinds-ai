from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    llm_provider: str = "groq"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "llama-3.3-70b-versatile"
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    database_url: str = "sqlite:///./safefinds.db"
    chroma_dir: str = "./chroma_db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 60
    cors_origins: str = "http://localhost:3000"


settings = Settings()