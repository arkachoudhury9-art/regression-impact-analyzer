from typing import Annotated

from db.database import get_db
from fastapi import APIRouter, Depends, Query
from models.change import Change
from schemas.change import ChangeResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/change", tags=["change"])


@router.get("/", response_model=list[ChangeResponse])
async def get_changes(
    db: Annotated[AsyncSession, Depends(get_db)],
    repository_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[Change]:
    statement = select(Change).order_by(Change.created_at.desc())
    if repository_id is not None:
        statement = statement.where(Change.repository_id == repository_id)
    result = await db.scalars(statement)
    return list(result.all())
