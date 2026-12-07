import logging

from config.settings import EnvSettingsLoader, SettingsLoader
from pymongo import AsyncMongoClient

logger = logging.getLogger(__name__)


class MongoDB:
    def __init__(self, settings_loader: SettingsLoader | None = None) -> None:
        self.settings = (settings_loader or EnvSettingsLoader()).load().mongo
        if self.settings.url:
            self.client = AsyncMongoClient(self.settings.url)
            self.db = self.client[self.settings.db_name or "impact_change"]
        else:
            self.client = None
            self.db = None

    async def connect(self) -> None:
        if self.client is None:
            logger.info("MONGODB_URL is not set; skipping MongoDB")
            return
        await self.client.admin.command("ping")
        logger.info("Connected to MongoDB database '%s'", self.settings.db_name)

    async def close(self) -> None:
        if self.client is None:
            return
        await self.client.close()
        logger.info("Disconnected from MongoDB")
