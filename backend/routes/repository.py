from typing import Annotated

from db.database import get_db
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from models.change import Document
from schemas.repository import RepositorySetupResponse, RepositoryType
from services.document_ingestion_service import DocumentIngestionService
from services.github_credentials import encrypt_github_token, store_repository_access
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
    repository_type: Annotated[RepositoryType, Form()],
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)],
    token: Annotated[str | None, Form()] = None,
    documents: Annotated[list[UploadFile] | None, File()] = None,
) -> RepositorySetupResponse:
    repository_name, uploaded_documents = validate_repository_setup(repository_url, documents)
    token = token.strip() if token else None
    if repository_type == "private" and token is None:
        raise HTTPException(
            status_code=422,
            detail="A personal access token is required for private repositories.",
        )
    encrypted_token = (
        encrypt_github_token(token)
        if repository_type == "private" and token
        else None
    )

    document_records = [
        Document(
            source=await document.read(),
            file_name=document.filename or "untitled",
            content_type=document.content_type,
        )
        for document in uploaded_documents
    ]
    async with GithubService(token=token if repository_type == "private" else None) as github_service:
        repository = await RepositoryMonitorService(github_service, db).initialize_checkpoint(
            repository_name,
            branch,
            document_records,
        )
    await store_repository_access(db, repository_name, repository_type, encrypted_token)

    background_tasks.add_task(
        DocumentIngestionService().ingest_documents,
        [
            (
                document.source,
                document.file_name,
                document.content_type or "",
                repository.id,
                document.id,
            )
            for document in document_records
        ],
    )

    return RepositorySetupResponse(
        repository_id=repository.id,
        repository_name=repository.name,
        branch=repository.branch,
        documents_saved=len(document_records),
    )
