from typing import Annotated

from db.database import get_db
from fastapi import APIRouter, Depends, status
from models.change import Change
from schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisResumeRequest,
    ApprovalDetails,
)
from services.analysis_service import AnalysisService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/analysis", tags=["analysis"])


def _analysis_response(result: dict) -> AnalysisResponse:
    if result.get("status") == "awaiting_approval":
        approval = result["approval_request"]
        return AnalysisResponse(
            status="awaiting_approval",
            thread_id=result["thread_id"],
            approval=ApprovalDetails.model_validate(approval),
        )
    return AnalysisResponse(
        status="complete",
        change_summary=result["change_summary"],
        regression_risks=result["regression_risks"],
        changed_files=result["changed_files"],
    )


@router.post("/", response_model=AnalysisResponse, status_code=status.HTTP_200_OK)
async def generate_analysis(db: Annotated[AsyncSession, Depends(get_db)], request: AnalysisRequest) -> AnalysisResponse:
    result = await db.scalars(
        select(Change)
        .where(Change.id.in_(request.change_ids))
        .options(selectinload(Change.repository), selectinload(Change.source))
    )
    changes = list(result.all())
    return _analysis_response(await AnalysisService().analyze(changes, db))


@router.post("/resume", response_model=AnalysisResponse, status_code=status.HTTP_200_OK)
async def resume_analysis(request: AnalysisResumeRequest) -> AnalysisResponse:
    result = await AnalysisService().resume(request.thread_id, request.approved)
    return _analysis_response(result)
