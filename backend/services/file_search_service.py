import os
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import FilesystemFileSearchMiddleware
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from prompts.medium_analysis import MEDIUM_ANALYSIS_PROMPT
from pydantic import BaseModel
from regression_agents.model_provider import LOW_MEDIUM_MODEL

_MAX_READ_BYTES = 10 * 1024 * 1024


class RegressionRisk(BaseModel):
    risk: str
    reason: str
    affected_area: str
    severity: str


class MediumAnalysisResult(BaseModel):
    regression_risks: list[RegressionRisk]


def _read_file_tool(root: Path):
    @tool
    def read_file(path: str) -> str:
        """Read a text file inside the repository.

        Args:
            path: Repository path, or a path returned by glob_search or grep_search.
        """
        relative = path.lstrip("/")
        candidate = (root / relative).resolve()
        if not candidate.is_relative_to(root):
            return "Path is outside the repository"
        if not candidate.is_file():
            return "File not found"
        if candidate.stat().st_size > _MAX_READ_BYTES:
            return "File is too large to read"
        try:
            return candidate.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return "File is not text"

    return read_file


async def run_medium_analysis(
    repository_path: str,
    context: str,
) -> list[dict]:
    repo_path = Path(repository_path).resolve()
    if not repo_path.is_dir():
        raise ValueError(f"Repository snapshot not found: {repo_path}")

    instructions = MEDIUM_ANALYSIS_PROMPT.replace("{context}", context)
    instructions += """

Repository inspection guidelines:

- Search and read the repository on disk before identifying regression risks.
- Use glob_search to find files and grep_search to find references.
- Use read_file to inspect the files those searches return.
- Do not modify, delete, or create repository source files.
- Do not execute application code, builds, or tests.
- Do not perform security analysis.
- Base every identified risk on evidence from the repository.
- If evidence is insufficient, indicate that further investigation is required.
- Return valid JSON matching the requested output format.
"""

    model = ChatOpenAI(
        model=LOW_MEDIUM_MODEL,
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
    )
    agent = create_agent(
        model=model,
        tools=[_read_file_tool(repo_path)],
        system_prompt=instructions,
        middleware=[FilesystemFileSearchMiddleware(root_path=str(repo_path))],
        response_format=MediumAnalysisResult,
    )
    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Analyse the repository for regression risks. "
                        "Inspect the changed areas and trace their dependencies. "
                        "Return only the requested JSON output."
                    ),
                }
            ]
        }
    )
    analysis = result["structured_response"]
    return [risk.model_dump() for risk in analysis.regression_risks]
