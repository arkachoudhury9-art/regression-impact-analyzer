from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import FilesystemFileSearchMiddleware
from pydantic import BaseModel

from regression_agents.model_provider import get_high_model
from regression_agents.prompts.high_analysis import HIGH_ANALYSIS_PROMPT
from regression_agents.schemas import AnalysisLevel
from regression_agents.tools.document_retrieval import document_retrieval_tool
from regression_agents.tools.read_file import read_file_tool


class RegressionRisk(BaseModel):
    risk: str
    reason: str
    affected_area: str
    severity: AnalysisLevel


class HighAnalysisResult(BaseModel):
    regression_risks: list[RegressionRisk]


async def run_high_analysis(
    repository_path: str,
    context: str,
    repository_id: int,
) -> list[dict]:
    repo_path = Path(repository_path).resolve()
    if not repo_path.is_dir():
        raise ValueError(f"Repository snapshot not found: {repo_path}")

    instructions = HIGH_ANALYSIS_PROMPT.replace("{context}", context)
    instructions += """

Repository inspection guidelines:

- Inspect the repository before identifying regression risks.
- Use repository search and file-reading tools to trace dependencies.
- Use document retrieval to investigate relevant business rules, requirements, and functional workflows.
- Retrieve additional documentation when necessary.
- Cross-check documentation findings against the latest source code.
- Do not treat retrieved documentation as proof that code currently behaves in a particular way.
- Do not modify repository files or execute application code.
"""

    agent = create_agent(
        model=get_high_model(),
        tools=[
            read_file_tool(repo_path),
            document_retrieval_tool(repository_id),
        ],
        system_prompt=instructions,
        middleware=[FilesystemFileSearchMiddleware(root_path=str(repo_path))],
        response_format=HighAnalysisResult,
    )

    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Perform a deep regression impact analysis "
                        "of the supplied changes. Explore the repository "
                        "and retrieve relevant business documentation "
                        "where necessary. Return the requested "
                        "structured output."
                    ),
                }
            ]
        }
    )

    analysis = result["structured_response"]
    return [risk.model_dump() for risk in analysis.regression_risks]
