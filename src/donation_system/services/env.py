"""Load environment variables from .env file when present."""

import os
from pathlib import Path


def _env_file_candidates():
    """Project root first — cwd is unreliable under sudo -u (may be another user's home)."""
    project_root = Path(__file__).resolve().parents[3]
    seen = set()
    for path in (project_root / ".env", Path.cwd() / ".env"):
        key = str(path.resolve()) if path.is_absolute() else str(path)
        if key not in seen:
            seen.add(key)
            yield path


def load_env():
    """Load .env from project root or current working directory."""
    for path in _env_file_candidates():
        try:
            if not path.is_file():
                continue
        except PermissionError:
            continue
        try:
            from dotenv import load_dotenv

            load_dotenv(path, override=False)
            return str(path)
        except ImportError:
            return None
    return None


def smtp_env_summary():
    return {
        "host": os.environ.get("SMTP_HOST", ""),
        "from_addr": os.environ.get("SMTP_FROM", ""),
        "configured": bool(os.environ.get("SMTP_HOST") and os.environ.get("SMTP_FROM")),
    }
