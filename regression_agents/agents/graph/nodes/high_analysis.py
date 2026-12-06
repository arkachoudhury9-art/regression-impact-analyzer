import json

from regression_agents.agents.graph.state import RegressionState
from regression_agents.agents.implementation.high_analysis_agent import (
    run_high_analysis,
)


async def high_analysis(state: RegressionState) -> dict:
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
    regression_risks = await run_high_analysis(
        repository_path=state["repository_path"],
        context=context,
        repository_id=state["repository_id"],
    )
    return {
        "regression_risks": regression_risks,
    }
