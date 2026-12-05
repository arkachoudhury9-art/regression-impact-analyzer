from typing import Literal

from pydantic import BaseModel

RepositoryType = Literal["public", "private"]


class RepositorySetupResponse(BaseModel):
    repository_id: int
    repository_name: str
    branch: str
    documents_saved: int
