from apscheduler.schedulers.asyncio import AsyncIOScheduler
from config import github
from db.database import SessionLocal
from models.change import Repository
from sqlalchemy import select

from services.github_credentials import get_repository_token
from services.github_service import GithubService
from services.repository_monitor_service import RepositoryMonitorService


class PollScheduler:
    async def poll(self):
        async with SessionLocal() as session:
            result = await session.execute(
                select(Repository).where(
                    Repository.name == github.REPOSITORY_NAME,
                    Repository.branch == github.REPOSITORY_BRANCH,
                )
            )
            repository = result.scalar_one_or_none()
            if repository:
                token = await get_repository_token(session, repository.name)
                async with GithubService(token=token) as github_service:
                    await RepositoryMonitorService(github_service, session).initialize_checkpoint(
                        repository.name, repository.branch
                    )

scheduler = AsyncIOScheduler()