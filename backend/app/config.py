"""Application settings, read from environment variables or a .env file."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = f"sqlite:///{ROOT / 'issuepilot.db'}"
    github_token: str = ""
    max_issues_per_repo: int = 500

    # Any OpenAI-compatible chat completions provider.
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = ""

    # "tfidf" needs no download; "sentence-transformers" needs the optional extra.
    embedding_backend: str = "tfidf"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    model_path: Path = ROOT / "ml" / "models" / "classifier.joblib"
    metrics_path: Path = ROOT / "ml" / "reports" / "metrics.json"
    frontend_dist: Path = ROOT / "frontend" / "dist"
    admin_token: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        """Hosting providers give postgres:// URLs; point them at the installed driver."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_model)


settings = Settings()
