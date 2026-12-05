from fastapi import APIRouter, HTTPException
from schemas.github import RepositoryBranchesRequest, RepositoryBranchesResponse
from services.github_service import GithubService
from services.repository_monitor_service import parse_github_repository_url

router = APIRouter(prefix="/github", tags=["github"])


@router.post("/branches", response_model=RepositoryBranchesResponse)
async def list_repository_branches(
    request: RepositoryBranchesRequest,
) -> RepositoryBranchesResponse:
    repository_name = parse_github_repository_url(request.repository_url)
    token = request.token.strip() if request.token and request.token.strip() else None
    if request.repository_type == "private" and token is None:
        raise HTTPException(
            status_code=422,
            detail="A personal access token is required for private repositories.",
        )
    async with GithubService(token=token if request.repository_type == "private" else None) as github:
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
