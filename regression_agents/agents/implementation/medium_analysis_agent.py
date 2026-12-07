from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import FilesystemFileSearchMiddleware

from regression_agents.guardrail import AnalysisOutput
from regression_agents.model_provider import current_config, get_chat_model
from regression_agents.prompts.medium_analysis import MEDIUM_ANALYSIS_PROMPT
from regression_agents.tools.read_file import read_file_tool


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
- Follow the language of each file. Do not assume a language, framework, or runtime.
- Use glob_search to find files and grep_search to find references.
- Use read_file to inspect the files those searches return.
- Do not modify, delete, or create repository source files.
- Do not execute application code, builds, or tests.
- Do not perform security analysis.
- Base every finding on the diff or on code you have read. Lack of a proven defect is not a reason to return no findings.
- Omit an unverified downstream relationship. Still report the behavior the changed lines control.
- An empty findings list is invalid when the diff contains a change.
- Return valid JSON matching the requested output format.
"""

    agent = create_agent(
        model=get_chat_model(),
        tools=[read_file_tool(repo_path)],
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
                        "Analyse the repository for regression risks. "
                        "Inspect the changed areas and trace their dependencies. "
                        "Return one structured finding for each independent change. "
                        "An empty list is invalid."
                    ),
                }
            ]
        }
    )
    risks = AnalysisOutput.from_agent_result(result)
    if risks:
        return risks
    return await AnalysisOutput.complete_findings(instructions, current_config().model)
