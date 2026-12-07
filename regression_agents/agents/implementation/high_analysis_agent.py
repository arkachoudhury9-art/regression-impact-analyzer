from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import FilesystemFileSearchMiddleware

from regression_agents.guardrail import AnalysisOutput
from regression_agents.model_provider import current_config, get_high_model
from regression_agents.prompts.high_analysis import HIGH_ANALYSIS_PROMPT
from regression_agents.tools.document_retrieval import document_retrieval_tool
from regression_agents.tools.read_file import read_file_tool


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

- Follow the language of each file. Do not assume a language, framework, or runtime.
- Read the changed files and their direct callers only.
- Use document retrieval at most once, and only for a business rule tied to this change.
- After those reads, stop searching and return one finding for each independent change.
- An empty findings list is invalid when the diff contains a change.
- Cross-check that one documentation result against the latest source code.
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
        response_format=AnalysisOutput,
    )

    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Perform a deep regression impact analysis of the supplied changes. "
                        "Read the changed files and their direct callers. "
                        "Use at most one document retrieval. "
                        "Then stop searching and return one structured finding for each independent change. "
                        "An empty list is invalid."
                    ),
                }
            ]
        },
    )

    risks = AnalysisOutput.from_agent_result(result)
    if risks:
        return risks
    return await AnalysisOutput.complete_findings(instructions, current_config().high_model)
