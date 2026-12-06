import io
import logging
import shutil
import tempfile
import zipfile
from pathlib import Path

from models.change import Change
from regression_agents.graph import graph
from regression_agents.state import ChangedFile, RegressionState

from services.github_credentials import get_repository_token
from services.github_service import GithubService
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

class AnalysisService:
    async def analyze(self, changes: list[Change], db: AsyncSession) -> dict:
        changes = sorted(changes, key=lambda change: change.created_at)
        if changes:
            latest = changes[-1]
            repo_name = latest.repository.name if latest.repository is not None else None
            print(latest.commit_sha)
            print(repo_name)
            if latest.commit_sha and repo_name:
                token = await get_repository_token(db, repo_name)
                async with GithubService(token=token) as github:
                    snapshot = await github.get_repository_snapshot(repo_name, latest.commit_sha)
                snapshot_dir = Path(tempfile.gettempdir()) / "repo-snapshot" / repo_name
                if snapshot_dir.exists():
                    shutil.rmtree(snapshot_dir)
                snapshot_dir.mkdir(parents=True)
                with zipfile.ZipFile(io.BytesIO(snapshot)) as archive:
                    archive.extractall(snapshot_dir)
                logger.info(f"Repository snapshot saved to: {snapshot_dir}")
        changed_files: list[ChangedFile] = [
            {
                "file_path": change.file_name or "",
                "file_content": change.source.source,
                "diff_content": change.source.diff,
                "criticality": change.criticality.value if change.criticality else "",
            }
            for change in changes
        ]
        state: RegressionState = {
            "changed_files": changed_files,
            "change_summary": "",
            "regression_risks": [],
            "security_risks": [],
            "analysis_level": "low",
            "repository_path": snapshot_dir,
            "latest_commit_sha": latest.commit_sha,
        }
        result = await graph.ainvoke(state)
        return {
            "changed_files": changed_files,
            "change_summary": result["change_summary"],
            "regression_risks": result["regression_risks"],
            "security_risks": result["security_risks"],
            "analysis_level": result["analysis_level"],
        }
