from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    log_level: str = "INFO"

    # Provider: azure_openai | openai | gemini | bedrock | anthropic
    llm_provider: str = "bedrock"

    # Azure OpenAI
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-12-01-preview"
    azure_openai_deployment_name: str = ""

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    # Google Gemini
    google_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # AWS Bedrock (Claude Sonnet via Bedrock — hackathon pattern)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    aws_profile: str = ""
    bedrock_model_id: str = "anthropic.claude-sonnet-4-20250514-v1:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"

    # Anthropic direct API
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    # Per-role model overrides (optional — falls back to provider defaults)
    review_model: str = ""
    validate_model: str = ""

    # RAG (Chroma DB for org standards — same pattern as hackathon)
    rag_enabled: bool = True
    chroma_persist_dir: str = ".chroma_db"
    rag_top_k: int = 5

    org_standards_path: Path = Path(__file__).parent / "config" / "org_standards.yaml"


@lru_cache
def get_settings() -> Settings:
    return Settings()
