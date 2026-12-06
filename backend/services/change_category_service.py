import os

from models.change import Change, ChangeSource
from schemas.github import GitSourceTree
from sqlalchemy.ext.asyncio import AsyncSession

from regression_agents import JevAnalyzer, JevRequest
from services.github_service import GithubService


class ChangeCategoryService:
    def __init__(self, analyzer: JevAnalyzer | None = None) -> None:
        self._analyzer = analyzer or JevAnalyzer(api_key=os.environ["TYPESAFE_API_KEY"])

    async def change_category(
        self,
        file_content: str,
        change: str,
        change_id: str,
        filename: str,
        *,
        db: AsyncSession,
        github_source_tree: GitSourceTree,
        repository_id: int,
        commit_sha: str,
    ) -> tuple[str, float]:
        result = await self._analyzer.classify(
            JevRequest(file_content=file_content, change=change)
        )
        criticality = GithubService().get_criticality(result.score)
        tree = github_source_tree.model_dump(mode="json")

        change_record = Change(
            change_id=change_id,
            category=result.category,
            criticality=criticality,
            file_name=filename,
            repository_id=repository_id,
            commit_sha=commit_sha,
            source=ChangeSource(
                change_pk=change_id,
                diff=change,
                source=file_content,
                tree=tree,
            ),
        )
        db.add(change_record)
        await db.commit()
        return (result.category, result.score)
