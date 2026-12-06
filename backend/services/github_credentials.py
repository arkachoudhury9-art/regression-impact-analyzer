import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from fastapi import HTTPException
from models.change import RepositoryAccess
from schemas.repository import RepositoryType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _fernet() -> Fernet:
    key = (os.environ["GITHUB_TOKEN_ENCRYPTION_KEY"] or "").strip()
    if not key:
        raise HTTPException(
            status_code=503,
            detail="GitHub token encryption is not configured on the server.",
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as error:
        raise HTTPException(
            status_code=503,
            detail="GITHUB_TOKEN_ENCRYPTION_KEY must be a valid Fernet key.",
        ) from error


def encrypt_github_token(token: str) -> bytes:
    return _fernet().encrypt(token.encode("utf-8"))


def decrypt_github_token(encrypted_token: bytes) -> str:
    try:
        return _fernet().decrypt(encrypted_token).decode("utf-8")
    except InvalidToken as error:
        raise HTTPException(
            status_code=500,
            detail="The stored GitHub token could not be decrypted. Verify the encryption key.",
        ) from error


async def store_repository_access(
    db: AsyncSession,
    repository_name: str,
    repository_type: RepositoryType,
    encrypted_token: bytes | None,
) -> None:
    access = await db.scalar(
        select(RepositoryAccess).where(RepositoryAccess.repository_name == repository_name)
    )
    if access is None:
        access = RepositoryAccess(repository_name=repository_name)
        db.add(access)
    access.repository_type = repository_type
    access.encrypted_token = encrypted_token if repository_type == "private" else None
    await db.commit()


async def get_repository_token(db: AsyncSession, repository_name: str) -> str | None:
    access = await db.scalar(
        select(RepositoryAccess).where(RepositoryAccess.repository_name == repository_name)
    )
    if access is None or access.repository_type == "public":
        return None
    if access.encrypted_token is None:
        raise HTTPException(
            status_code=503,
            detail=f"No GitHub token is stored for private repository {repository_name}.",
        )
    return decrypt_github_token(access.encrypted_token)
