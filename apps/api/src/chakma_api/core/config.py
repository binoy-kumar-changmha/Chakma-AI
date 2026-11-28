from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def find_repo_root() -> Path:
    """Walk up from this file until a directory containing pnpm-workspace.yaml is found."""
    current = Path(__file__).resolve()
    for parent in current.parents:
        if (parent / "pnpm-workspace.yaml").is_file():
            return parent
    return Path.cwd()


_API_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(_API_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = "ollama"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "chakma-ai"

    openai_base_url: str = ""
    openai_api_key: str = ""
    openai_model: str = ""

    gguf_path: str = ""
    hf_gguf_repo: str = ""
    hf_gguf_file: str = "chakma-ai-Q4_K_M.gguf"

    database_url: str = ""

    data_dir: Path = Field(default_factory=lambda: find_repo_root() / "data")
    models_dir: Path = Field(default_factory=lambda: find_repo_root() / "models")

    admin_token: str = ""
    cors_origins: list[str] = ["http://localhost:3000"]

    def resolved_database_url(self) -> str:
        raw = self.database_url.strip()
        if raw:
            if raw.startswith("postgres://"):
                return "postgresql+asyncpg://" + raw[len("postgres://") :]
            if raw.startswith("postgresql://"):
                return "postgresql+asyncpg://" + raw[len("postgresql://") :]
            return raw
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite+aiosqlite:///{(self.data_dir / 'chakma_ai.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
