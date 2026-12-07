import io
import logging
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from models.change import Change
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from regression_agents import (
    AnalysisLevel,
    AnalyzerConfig,
    RegressionAnalyzer,
)
from regression_agents import (
    AnalysisRequest as AgentAnalysisRequest,
)
from regression_agents import (
    ChangedFile as AgentChangedFile,
)
from services.github_credentials import get_repository_token
from services.github_service import GithubService

logger = logging.getLogger(__name__)

def _analyzer() -> RegressionAnalyzer:
    embedding_model = (os.environ.get("EMBEDDING_MODEL") or "").strip()
    config = AnalyzerConfig(
        api_key=SecretStr(os.environ["API_KEY"]),
        base_url=os.environ["BASE_URL"],
    )
    if embedding_model:
        config = config.model_copy(update={"embedding_model": embedding_model})
    return RegressionAnalyzer(config=config)

def _criticality(change: Change) -> AnalysisLevel:
    if change.criticality is None:
        raise ValueError(f"Change {change.id} has no criticality")
    level = change.criticality.value
    if level == "low" or level == "medium" or level == "high":
        return level
    raise ValueError(f"Change {change.id} has unknown criticality {level}")

class AnalysisService:
    async def analyze(self, changes: list[Change], db: AsyncSession) -> dict:
        changes = sorted(changes, key=lambda change: change.created_at)
        if not changes:
            raise ValueError("No changes to analyze")
        latest = changes[-1]
        repo_name = latest.repository.name if latest.repository is not None else None
        commit_sha = latest.commit_sha
        if not commit_sha or not repo_name:
            raise ValueError("Repository snapshot requires a commit and repository name")
        token = await get_repository_token(db, repo_name)
        async with GithubService(token=token) as github:
            snapshot = await github.get_repository_snapshot(repo_name, commit_sha)
        snapshot_dir = Path(tempfile.gettempdir()) / "repo-snapshot" / repo_name
        if snapshot_dir.exists():
            shutil.rmtree(snapshot_dir)
        snapshot_dir.mkdir(parents=True)
        with zipfile.ZipFile(io.BytesIO(snapshot)) as archive:
            archive.extractall(snapshot_dir)
        logger.info(f"Repository snapshot saved to: {snapshot_dir}")
        changed_files = [
            AgentChangedFile(
                file_path=change.file_name,
                file_content=change.source.source,
                diff_content=change.source.diff,
                criticality=_criticality(change),
            )
            for change in changes
            if change.file_name and change.source is not None
        ]
        if len(changed_files) != len(changes):
            raise ValueError("Every change needs a file name and source")
        request = AgentAnalysisRequest(
            changed_files=changed_files,
            repository_path=str(snapshot_dir),
            repository_id=latest.repository_id,
            latest_commit_sha=commit_sha,
        )
        return await self._run(lambda analyzer: analyzer.analyze(request))

    async def resume(self, thread_id: str, approved: bool) -> dict:
        return await self._run(
            lambda analyzer: analyzer.resume_analysis(thread_id, approved)
        )

    async def _run(self, action) -> dict:
        analyzer = _analyzer()
        await analyzer.initialize()
        try:
            result = await action(analyzer)
        finally:
            await analyzer.close()
        return result.model_dump()
