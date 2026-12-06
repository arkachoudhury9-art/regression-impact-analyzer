import json

from regression_agents.agents.graph.state import RegressionState
from regression_agents.model_provider import current_config


async def medium_analysis(state: RegressionState) -> dict:
    runner = current_config().medium_runner
    if runner == "langchain":
        from regression_agents.agents.implementation.medium_analysis_agent import (
            run_medium_analysis,
        )
    elif runner == "sandbox":
        from regression_agents.service.sandbox_service import run_medium_analysis
    else:
        raise RuntimeError("medium_runner must be 'langchain' or 'sandbox'")


    changes = [
        {
            "file_path": file["file_path"],
            "diff_content": file["diff_content"],
        }
        for file in state["changed_files"]
    ]

    context = (
        f"Change summary:\n{state['change_summary']}\n\n"
        f"Changed files:\n{json.dumps(changes, indent=2)}"
    )

    regression_risks = await run_medium_analysis(
        repository_path=state["repository_path"],
        context=context,
    )

    return {
        "regression_risks": regression_risks,
    }
