"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
_ENV_MTIME_CACHE: dict[str, tuple[float, "Settings"]] = {}


def _load_env_files() -> None:
    """Load backend/.env and project .env, allowing edits to take effect."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    load_dotenv(BACKEND_DIR / ".env", override=True)


def _as_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the MindMate FastAPI service."""

    app_name: str
    app_version: str
    host: str
    port: int
    db_path: Path
    llm_provider: str
    gemini_api_key: str
    gemini_model: str
    openai_api_key: str
    openai_model: str
    openai_base_url: str
    groq_api_key: str
    groq_model: str
    ollama_base_url: str
    ollama_model: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: float
    max_history_messages: int
    max_message_chars: int
    enable_post_guardrail: bool
    allowed_origins: tuple[str, ...]

    def resolved_provider(self) -> str:
        """Determine which LLM provider is active based on explicit setting or available keys."""
        if self.llm_provider and self.llm_provider != "auto":
            return self.llm_provider
        if self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        if self.groq_api_key:
            return "groq"
        if self.llm_base_url and self.llm_model:
            return "custom"
        return "guided"


def get_settings() -> Settings:
    """Return runtime settings, automatically refreshing when backend/.env changes."""
    env_file = BACKEND_DIR / ".env"
    mtime = env_file.stat().st_mtime if env_file.exists() else -1.0
    cached = _ENV_MTIME_CACHE.get("current")
    if cached is not None and cached[0] == mtime:
        return cached[1]

    _load_env_files()
    default_db = BACKEND_DIR / "data" / "mindmate.db"
    raw_origins = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())

    settings = Settings(
        app_name=os.getenv("APP_NAME", "MindMate Support API"),
        app_version="1.0.0",
        host=os.getenv("BACKEND_HOST", "127.0.0.1"),
        port=int(os.getenv("BACKEND_PORT", "8000")),
        db_path=Path(os.getenv("MINDMATE_DB_PATH", str(default_db))),
        llm_provider=os.getenv("LLM_PROVIDER", "auto").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").strip().rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2").strip(),
        llm_base_url=os.getenv("LLM_BASE_URL", "").strip().rstrip("/"),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_model=os.getenv("LLM_MODEL", "").strip(),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "20")),
        max_history_messages=int(os.getenv("MAX_HISTORY_MESSAGES", "10")),
        max_message_chars=int(os.getenv("MAX_MESSAGE_CHARS", "1200")),
        enable_post_guardrail=_as_bool(os.getenv("ENABLE_POST_GUARDRAIL"), default=True),
        allowed_origins=origins,
    )
    _ENV_MTIME_CACHE["current"] = (mtime, settings)
    return settings
