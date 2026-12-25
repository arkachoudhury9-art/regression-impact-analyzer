import os

from langfuse import propagate_attributes
from models.change import Change, ChangeSource, Criticality
from schemas.github import GitSourceTree
from sqlalchemy.ext.asyncio import AsyncSession

from regression_agents import (
    ChangeCategoryAnalyzer,
    CriticalityService,
    JevAnalyzer,
    JevRequest,
)
from services.helper import ChangedFile

USE_JEV = False


def _commit_text(files: list[ChangedFile], field: str) -> str:
    parts = []
    for file in files:
        content = file["source_code"] if field == "source_code" else file["change"]
        parts.append(f"File: {file['filename']}\n{content}")
    return "\n\n".join(parts)


class ChangeCategoryService:
    def __init__(self, *, use_jev: bool = USE_JEV) -> None:
        self._use_jev = use_jev

    async def change_category(
        self,
        files: list[ChangedFile],
        *,
        db: AsyncSession,
        github_source_tree: GitSourceTree,
        repository_id: int,
        commit_sha: str,
    ) -> tuple[str, str]:
        file_content = _commit_text(files, "source_code")
        change = _commit_text(files, "change")
        if self._use_jev:
            api_key = os.environ.get("TYPESAFE_API_KEY", "").strip()
            if not api_key:
                raise RuntimeError(
                    "TYPESAFE_API_KEY is not set in backend/.env. "
                    "It is only required when JEV classification is enabled."
                )
            result = await JevAnalyzer(api_key=api_key).classify(
                JevRequest(file_content=file_content, change=change)
            )
            category = result.category
            criticality = Criticality(CriticalityService().get_criticality(result.score))
        else:
            # Stamp the classification trace with the commit it belongs to.
            with propagate_attributes(
                metadata={"repository_id": str(repository_id), "commit_sha": commit_sha}
            ):
                result = await ChangeCategoryAnalyzer().classify(
                    file_content=file_content,
                    change=change,
                )
            category = result.category
            criticality = Criticality(result.criticality)
        tree = github_source_tree.model_dump(mode="json")
        for file in files:
            db.add(
                Change(
                    change_id=file["change_id"],
                    category=category,
                    criticality=criticality,
                    file_name=file["filename"],
                    repository_id=repository_id,
                    commit_sha=commit_sha,
                    source=ChangeSource(
                        change_pk=file["change_id"],
                        diff=file["change"],
                        source=file["source_code"],
                        tree=tree,
                    ),
                )
            )
        await db.commit()
        return (category, criticality.value)
