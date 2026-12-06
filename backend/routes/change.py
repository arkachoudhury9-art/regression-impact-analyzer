from typing import Annotated

from db.database import get_db
from fastapi import APIRouter, Depends, Query
from models.change import Change, Criticality
from schemas.change import ChangeResponse, CommitFileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/change", tags=["change"])

_CRITICALITY_RANK = {
    Criticality.LOW: 1,
    Criticality.MEDIUM: 2,
    Criticality.HIGH: 3,
}


def _group_changes(changes: list[Change]) -> list[ChangeResponse]:
    grouped: dict[str | None, list[Change]] = {}
    order: list[str | None] = []
    for change in changes:
        if change.commit_sha not in grouped:
            grouped[change.commit_sha] = []
            order.append(change.commit_sha)
        grouped[change.commit_sha].append(change)

    responses: list[ChangeResponse] = []
    for commit_sha in order:
        files = grouped[commit_sha]
        representative = max(
            files,
            key=lambda change: _CRITICALITY_RANK.get(change.criticality, 0)
            if change.criticality is not None
            else 0,
        )
        responses.append(
            ChangeResponse(
                commit_sha=commit_sha,
                category=representative.category,
                criticality=representative.criticality,
                created_at=min(change.created_at for change in files),
                files=[
                    CommitFileResponse.model_validate(change) for change in files
                ],
            )
        )
    return responses


@router.get("/", response_model=list[ChangeResponse])
async def get_changes(
    db: Annotated[AsyncSession, Depends(get_db)],
    repository_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[ChangeResponse]:
    statement = select(Change).order_by(Change.created_at.desc())
    if repository_id is not None:
        statement = statement.where(Change.repository_id == repository_id)
    result = await db.scalars(statement)
    return _group_changes(list(result.all()))
