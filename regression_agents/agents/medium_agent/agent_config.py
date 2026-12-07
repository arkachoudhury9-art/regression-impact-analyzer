from pathlib import Path

from agents import OpenAIChatCompletionsModel
from agents.sandbox import SandboxAgent

from regression_agents.agents.medium_agent.manifest import build_medium_agent_manifest
from regression_agents.model_provider import current_config, get_openrouter_client
from regression_agents.prompts.medium_analysis import MEDIUM_ANALYSIS_PROMPT


def create_medium_agent(
    repository_path: str,
    context: str,
) -> SandboxAgent:

    repo_path = Path(repository_path).resolve()

    if not repo_path.is_dir():
        raise ValueError(f"Repository snapshot not found: {repo_path}")

    config = current_config()
    model = OpenAIChatCompletionsModel(
        model=config.model,
        openai_client=get_openrouter_client(),
    )

    # 3. Populate the existing analysis prompt
    instructions = MEDIUM_ANALYSIS_PROMPT.replace(
        "{context}",
        context,
    )

    # 4. Add repository inspection instructions
    instructions += """

Repository inspection guidelines:

- The repository is available under the repo/ directory.
- Explore the repository before identifying regression risks.
- Follow the language of each file. Do not assume a language, framework, or runtime.
- Inspect the symbols and dependencies that language uses.
- Trace references to understand the impact of changes.
- Use shell and filesystem capabilities for repository inspection.
- Do not modify, delete or create repository source files.
- Do not execute application code, builds or tests.
- Do not perform security analysis.
- Base every finding on the diff or on code you have read. Lack of a proven defect is not a reason to return no findings.
- Omit an unverified downstream relationship. Still report the behavior the changed lines control.
- An empty findings list is invalid when the diff contains a change.
- Return valid JSON matching the requested output format.
"""

    # 5. Create the sandbox-enabled agent
    agent = SandboxAgent(
        name="Medium Regression Analysis Agent",
        model=model,
        instructions=instructions,
        default_manifest=build_medium_agent_manifest(repo_path),
    )

    return agent
