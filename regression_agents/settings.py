from pathlib import Path

from dotenv import dotenv_values

PACKAGE_DIR = Path(__file__).resolve().parent
ENV_PATH = PACKAGE_DIR / ".env"
_ENV = dotenv_values(ENV_PATH)


def env(name: str) -> str:
    value = (_ENV.get(name) or "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set in {ENV_PATH}")
    return value


def env_optional(name: str) -> str | None:
    return (_ENV.get(name) or "").strip() or None
