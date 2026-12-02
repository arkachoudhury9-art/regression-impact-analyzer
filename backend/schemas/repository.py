from pydantic import BaseModel


class RepositorySetupResponse(BaseModel):
    repository_id: int
    repository_name: str
    branch: str
    documents_saved: int
