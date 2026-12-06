import json

from regression_agents.agents.graph.state import RegressionState
from regression_agents.model_provider import current_config, get_openrouter_client
from regression_agents.prompts.low_analysis import LOW_ANALYSIS_PROMPT


async def low_analysis(state: RegressionState) -> dict:
    changes = [
        {
            "file_path": file["file_path"],
            "diff_content": file["diff_content"],
        }
        for file in state["changed_files"]
    ]
    prompt = LOW_ANALYSIS_PROMPT.replace("{change_summary}", state["change_summary"]).replace(
        "{changed_files}", str(changes)
    )
    response = await get_openrouter_client().chat.completions.create(
        model=current_config().model,
        messages=[
            {"role": "system", "content": prompt},
        ],
    )
    content = response.choices[0].message.content
    if content is None:
        raise ValueError("Model response did not include content")
    result = json.loads(content)
    return {
        "regression_risks": result["regression_risks"],
    }
