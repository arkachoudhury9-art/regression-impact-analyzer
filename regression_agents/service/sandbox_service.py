from agents import Runner
from agents.run import RunConfig
from agents.sandbox import SandboxRunConfig
from agents.sandbox.sandboxes.docker import (
    DockerSandboxClient,
    DockerSandboxClientOptions,
)
from docker import from_env as docker_from_env

from regression_agents.agents.medium_agent.agent_config import create_medium_agent
from regression_agents.guardrail import AnalysisOutput


async def run_medium_analysis(
    repository_path: str,
    context: str,
) -> list[dict]:

    agent = create_medium_agent(
        repository_path=repository_path,
        context=context,
    )

    docker_connection = docker_from_env()
    docker_client = DockerSandboxClient(docker_connection)

    sandbox_config = SandboxRunConfig(
        client=docker_client,
        options=DockerSandboxClientOptions(
            image="python:3.14-slim",
            network_mode="none",
        ),
    )

    run_config = RunConfig(
        sandbox=sandbox_config,
        tracing_disabled=True,
    )

    try:
        result = await Runner.run(
            agent,
            input=(
                "Analyse the repository for regression risks. "
                "Inspect the changed areas and trace their dependencies. "
                "Return one finding for each independent change. An empty list is invalid."
            ),
            run_config=run_config,
        )

        return AnalysisOutput.from_output(result.final_output)

    finally:
        docker_connection.close()
