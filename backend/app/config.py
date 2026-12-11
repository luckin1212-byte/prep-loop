"""Central configuration loaded from environment variables (.env supported)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]  # career-intelligence/
load_dotenv(ROOT_DIR / ".env")
load_dotenv(ROOT_DIR / "backend" / ".env")


def _path(env: str, default: str) -> Path:
    p = Path(os.getenv(env, default))
    if not p.is_absolute():
        p = ROOT_DIR / p
    p.mkdir(parents=True, exist_ok=True)
    return p


class Settings:
    data_dir: Path = _path("DATA_DIR", "./data")
    upload_dir: Path = _path("UPLOAD_DIR", "./data/uploads")
    vector_db_dir: Path = _path("VECTOR_DB_DIR", "./data/vector_db")
    backup_dir: Path = _path("BACKUP_DIR", "./data/backups")
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'data' / 'career_intelligence.db'}")

    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # "anthropic" | "openai" | "local"  (local = offline heuristics, no external calls)
    ai_provider: str = os.getenv("AI_PROVIDER", "anthropic")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5")
    # "openai" | "local"
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "local")
    openai_embedding_model: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    # "openai" | "faster_whisper" | "none"
    transcription_provider: str = os.getenv("TRANSCRIPTION_PROVIDER", "openai")
    openai_transcription_model: str = os.getenv("OPENAI_TRANSCRIPTION_MODEL", "whisper-1")

    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")


settings = Settings()

# Runtime overrides set from the Settings page (not persisted secrets; provider choice only).
runtime_overrides: dict[str, str] = {}


def get(key: str) -> str:
    return runtime_overrides.get(key) or getattr(settings, key)
