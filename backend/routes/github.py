from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from schemas.github import RepositoryBranchesResponse
from services.github_service import GithubService
from services.repository_monitor_service import parse_github_repository_url

router = APIRouter(prefix="/github", tags=["github"])


@router.get("/branches", response_model=RepositoryBranchesResponse)
async def list_repository_branches(
    repository_url: Annotated[str, Query(min_length=1)],
) -> RepositoryBranchesResponse:
    repository_name = parse_github_repository_url(repository_url)
    async with GithubService() as github:
        try:
            branches = await github.get_branches(repository_name)
        except HTTPException as error:
            if error.status_code == 404:
                raise HTTPException(
                    status_code=404,
                    detail="Repository not found or not accessible. Check the URL and GitHub API permissions.",
                ) from error
            raise

    return RepositoryBranchesResponse(repository_name=repository_name, branches=branches)
