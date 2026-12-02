import asyncio
import re
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import HTTPException, UploadFile
from models.change import Change, Document, Repository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.change_category_service import ChangeCategoryService
from services.github_service import GithubService
from services.helper import build_changed_files

REPOSITORY_PART_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")
ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".doc", ".docx", ".md"}


def parse_github_repository_url(repository_url: str) -> str:
    try:
        parsed_url = urlsplit(repository_url.strip())
        has_port = parsed_url.port is not None
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Enter a valid GitHub repository URL") from error

    if (
        parsed_url.scheme.lower() != "https"
        or parsed_url.hostname is None
        or parsed_url.hostname.lower() != "github.com"
        or parsed_url.username is not None
        or parsed_url.password is not None
        or has_port
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise HTTPException(
            status_code=400,
            detail="Only HTTPS GitHub.com repository URLs are supported",
        )

    path_parts = parsed_url.path.strip("/").split("/")
    if len(path_parts) != 2:
        raise HTTPException(
            status_code=400,
            detail="Use a repository URL in the format https://github.com/owner/repository",
        )

    owner, repository = path_parts
    if repository.lower().endswith(".git"):
        repository = repository[:-4]

    if not all(REPOSITORY_PART_PATTERN.fullmatch(part) for part in (owner, repository)):
        raise HTTPException(status_code=400, detail="The GitHub repository URL contains an invalid owner or name")

    return f"{owner}/{repository}"


def validate_repository_setup(
    repository_url: str,
    documents: list[UploadFile] | None,
) -> tuple[str, list[UploadFile]]:
    repository_name = parse_github_repository_url(repository_url)
    uploaded_documents = documents or []

    for document in uploaded_documents:
        extension = Path(document.filename or "").suffix.lower()
        if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported document format for {document.filename or 'unnamed file'}. "
                "Upload PDF, Word (.doc/.docx), or Markdown (.md) files.",
            )

    return repository_name, uploaded_documents


class RepositoryMonitorService:
    def __init__(self, github_service: GithubService, db: AsyncSession):
        self.github_service = github_service
        self.db = db

    async def get_latest_commit_sha(self, repo_name: str, branch: str = "main") -> str:
        return await self.github_service.get_latest_commit_sha(repo_name, branch)

    async def initialize_checkpoint(
        self,
        repository_name: str,
        branch: str = "main",
        documents: list[Document] | None = None,
    ) -> Repository:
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
            self._attach_documents(repository, documents)
            if documents:
                await self.db.commit()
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
        self._attach_documents(repository, documents)
        await self.db.commit()
        await self.db.refresh(repository)
        return repository

    def _attach_documents(
        self,
        repository: Repository,
        documents: list[Document] | None,
    ) -> None:
        for document in documents or []:
            document.repository = repository
            self.db.add(document)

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