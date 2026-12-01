import asyncio

from models.change import Change, Repository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.change_category_service import ChangeCategoryService
from services.github_service import GithubService
from services.helper import build_changed_files


class RepositoryMonitorService:
    def __init__(self, github_service: GithubService, db: AsyncSession):
        self.github_service = github_service
        self.db = db

    async def get_latest_commit_sha(self, repo_name: str, branch: str = "main") -> str:
        return await self.github_service.get_latest_commit_sha(repo_name, branch)

    async def initialize_checkpoint(self, repository_name: str, branch: str = "main"):
        result = await self.db.execute(
            select(Repository).where(
                Repository.name == repository_name,
                Repository.branch == branch,
            )
        )
        repository = result.scalar_one_or_none()
        if repository is None:
            latest_commit_sha = await self.get_latest_commit_sha(repository_name, branch)
            repository = Repository(
                name=repository_name,
                branch=branch,
                latest_commit_sha=latest_commit_sha,
                checkpoint_sha=latest_commit_sha,
            )
            self.db.add(repository)
            await self.db.commit()
            await self.db.refresh(repository)
            await self._store_commit_if_missing(repository, latest_commit_sha)
            return repository

        latest_commit_sha, commit_shas = await self.check_repository(repository)
        checkpoint_sha = repository.checkpoint_sha
        if commit_shas and checkpoint_sha:
            await self._store_changes(repository, checkpoint_sha, commit_shas)
        for commit_sha in (checkpoint_sha, latest_commit_sha):
            if commit_sha:
                await self._store_commit_if_missing(repository, commit_sha)
        repository.latest_commit_sha = latest_commit_sha
        repository.checkpoint_sha = latest_commit_sha
        await self.db.commit()
        await self.db.refresh(repository)
        return repository

    async def check_repository(
        self, repository: Repository
    ) -> tuple[str, list[str] | None]:
        latest_sha = await self.get_latest_commit_sha(repository.name, repository.branch)
        if not repository.checkpoint_sha or latest_sha == repository.checkpoint_sha:
            return latest_sha, None
        comparison = await self.github_service.get_commit_comparison(
            repository.name, repository.checkpoint_sha, latest_sha
        )
        commit_shas = [commit["sha"] for commit in comparison["commits"]]
        return latest_sha, commit_shas

    async def _store_commit_if_missing(self, repository: Repository, commit_sha: str) -> None:
        existing = await self.db.scalar(
            select(Change.id).where(Change.commit_sha == commit_sha).limit(1)
        )
        if existing is not None:
            return
        parent_sha = await self.github_service.get_parent_commit_sha(repository.name, commit_sha)
        if parent_sha is None:
            return
        await self._store_changes(repository, parent_sha, [commit_sha])

    async def _store_changes(
        self,
        repository: Repository,
        checkpoint_sha: str,
        commit_shas: list[str],
    ) -> None:
        category_service = ChangeCategoryService()
        previous_sha = checkpoint_sha
        for commit_sha in commit_shas:
            code_changes = await self.github_service.get_code_changes(
                repository.name, previous_sha, commit_sha
            )
            added_modified_file_path_list = [
                changed_file.filename
                for changed_file in code_changes.files
                if changed_file.status in {"added", "modified"}
            ]
            previous_sha = commit_sha
            if not added_modified_file_path_list:
                continue
            github_source_tree, github_file_contents = await asyncio.gather(
                self.github_service.get_source_tree(repository.name, commit_sha),
                self.github_service.get_file_contents(
                    repository.name, commit_sha, added_modified_file_path_list
                ),
            )
            changed_files = build_changed_files(github_file_contents, code_changes)
            for file in changed_files:
                await category_service.change_category(
                    file["source_code"],
                    file["change"],
                    file["change_id"],
                    file["filename"],
                    github_source_tree=github_source_tree,
                    repository_id=repository.id,
                    commit_sha=commit_sha,
                    db=self.db,
                )