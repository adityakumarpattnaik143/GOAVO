"""Configuration loading for the Reality Check Engine."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    tinyfish_api_key: str
    tinyfish_base_url: str
    gemini_api_key: str
    gemini_model: str
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    auth_secret: str = "reality-check-engine-local-dev-secret-change-me"
    db_path: Path = PROJECT_ROOT / "data" / "reality_check.db"

    @property
    def has_tinyfish(self) -> bool:
        return bool(self.tinyfish_api_key.strip())

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def has_langfuse(self) -> bool:
        return bool(self.langfuse_public_key.strip() and self.langfuse_secret_key.strip())


def get_settings() -> Settings:
    """Read current settings from the environment and .env file."""
    load_dotenv(PROJECT_ROOT / ".env", override=True)
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    if gemini_key and not os.getenv("GOOGLE_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = gemini_key
    if gemini_key and not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = gemini_key

    lf_base = (os.getenv("LANGFUSE_BASE_URL") or os.getenv("LANGFUSE_HOST") or "https://cloud.langfuse.com").strip().rstrip("/")
    lf_pub = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    lf_sec = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    if lf_base:
        os.environ["LANGFUSE_BASE_URL"] = lf_base
        os.environ["LANGFUSE_HOST"] = lf_base

    return Settings(
        tinyfish_api_key=os.getenv("TINYFISH_API_KEY", "").strip(),
        tinyfish_base_url=os.getenv("TINYFISH_BASE_URL", "https://agent.tinyfish.ai").strip().rstrip("/"),
        gemini_api_key=gemini_key.strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash",
        langfuse_public_key=lf_pub,
        langfuse_secret_key=lf_sec,
        langfuse_host=lf_base,
        auth_secret=os.getenv("AUTH_SECRET", "reality-check-engine-local-dev-secret-change-me").strip(),
        db_path=Path(os.getenv("DB_PATH", str(PROJECT_ROOT / "data" / "reality_check.db"))),
    )
