import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from dotenv import load_dotenv

BACKEND_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(BACKEND_ENV_PATH)


@dataclass(frozen=True)
class TypeSafeSettings:
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


@dataclass(frozen=True)
class MongoSettings:
    url: str | None = None
    db_name: str | None = None


@dataclass(frozen=True)
class Settings:
    typesafe: TypeSafeSettings
    mongo: MongoSettings


class SettingsLoader(Protocol):
    def load(self) -> Settings:
        """Return app settings. An AWS Secrets Manager loader can implement this later."""


class EnvSettingsLoader:
    def __init__(self, env_path: Path = BACKEND_ENV_PATH) -> None:
        self.env_path = env_path

    def load(self) -> Settings:
        return Settings(
            typesafe=TypeSafeSettings(
                api_key=self._optional("TYPESAFE_API_KEY"),
                base_url=self._optional("TYPESAFE_BASE_URL"),
                model=self._optional("TYPESAFE_DEFAULT_MODEL"),
            ),
            mongo=MongoSettings(
                url=self._optional("MONGODB_URL"),
                db_name=self._optional("MONGO_DB_NAME"),
            ),
        )

    @staticmethod
    def _optional(name: str) -> str | None:
        return (os.getenv(name) or "").strip() or None
