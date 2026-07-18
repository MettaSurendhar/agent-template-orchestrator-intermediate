"""Application settings, loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Runtime configuration."""

    # App
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))

    # Auth (local JWT — see the advanced tiers for Azure AD SSO on top of this)
    jwt_secret: str = os.getenv("JWT_SECRET", "change-me-before-deploying")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expiry_minutes: int = int(os.getenv("JWT_EXPIRY_MINUTES", "480"))

    # Storage
    data_dir: str = os.getenv("DATA_DIR", "./data")
    sqlite_path: str = os.getenv("SQLITE_PATH", "./data/app.sqlite3")
    checkpoint_db_path: str = os.getenv("CHECKPOINT_DB_PATH", "./data/checkpoints.sqlite3")

    # LLM generation: "openai" or "bedrock"
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    bedrock_model_id: str = os.getenv("BEDROCK_MODEL_ID", "")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.2"))

    # Orchestrator
    max_turns: int = int(os.getenv("MAX_TURNS", "8"))  # safety cap on supervisor loop iterations


settings = Settings()

__all__ = ["settings"]
