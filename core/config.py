import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover - optional dependency
    load_dotenv = None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_local_env() -> dict:
    env_path = _project_root() / ".env"
    if load_dotenv is None:
        return {"loaded": False, "path": str(env_path), "reason": "python-dotenv_not_installed"}
    if not env_path.exists():
        return {"loaded": False, "path": str(env_path), "reason": "missing_file"}
    loaded = bool(load_dotenv(dotenv_path=env_path, override=False))
    return {"loaded": loaded, "path": str(env_path), "reason": "loaded" if loaded else "no_changes"}


_ENV_LOAD_STATUS = load_local_env()


def get_env_load_status() -> dict:
    return dict(_ENV_LOAD_STATUS)


class Config:
    def __init__(self):
        self.api_key = os.environ.get("API_KEY")
        self.shodan_api_key = get_shodan_api_key()


def get_shodan_api_key() -> str | None:
    return os.environ.get("PYRAT_SHODAN_API_KEY") or os.environ.get("SHODAN_API_KEY")
