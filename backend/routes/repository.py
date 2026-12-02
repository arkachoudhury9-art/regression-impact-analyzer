from typing import Annotated

from db.database import get_db
from fastapi import APIRouter, Depends, File, Form, UploadFile
from models.change import Document
from schemas.repository import RepositorySetupResponse
from services.github_service import GithubService
from services.repository_monitor_service import (
    RepositoryMonitorService,
    validate_repository_setup,
)
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/repository", tags=["repository"])


@router.post("/setup", response_model=RepositorySetupResponse)
async def setup_repository(
    repository_url: Annotated[str, Form(min_length=1)],
    branch: Annotated[str, Form(min_length=1)],
    db: Annotated[AsyncSession, Depends(get_db)],
    documents: Annotated[list[UploadFile] | None, File()] = None,
) -> RepositorySetupResponse:
    repository_name, uploaded_documents = validate_repository_setup(repository_url, documents)

    document_records = [
        Document(
            source=await document.read(),
            file_name=document.filename or "untitled",
            content_type=document.content_type,
        )
        for document in uploaded_documents
    ]

    async with GithubService() as github_service:
        repository = await RepositoryMonitorService(github_service, db).initialize_checkpoint(
            repository_name,
            branch,
            document_records,
        )

    return RepositorySetupResponse(
        repository_id=repository.id,
        repository_name=repository.name,
        branch=repository.branch,
        documents_saved=len(document_records),
    )
