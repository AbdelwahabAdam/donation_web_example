"""Load environment variables from .env file when present."""

import os
from pathlib import Path


def load_env():
    """Load .env from project root or current working directory."""
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ]
    for path in candidates:
        if path.is_file():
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
