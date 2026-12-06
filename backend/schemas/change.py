from datetime import datetime

from models.change import Criticality
from pydantic import BaseModel, ConfigDict


class CommitFileResponse(BaseModel):
    id: int
    change_id: str | None
    file_name: str | None

    model_config = ConfigDict(from_attributes=True)


class ChangeResponse(BaseModel):
    commit_sha: str | None
    category: str | None
    criticality: Criticality | None
    created_at: datetime
    files: list[CommitFileResponse]
