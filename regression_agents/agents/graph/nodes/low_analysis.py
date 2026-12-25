from regression_agents.agents.graph.state import RegressionState
from regression_agents.guardrail import AnalysisOutput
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
    risks = await _complete(prompt, None)
    if not risks:
        risks = await _complete(
            prompt,
            "The diff contains changes. Return one finding for each independent change. An empty list is invalid.",
        )
    return {
        "regression_risks": risks,
    }


async def _complete(prompt: str, reminder: str | None) -> list[dict[str, str]]:
    client = get_openrouter_client()
    model = current_config().model
    if reminder is None:
        response = await client.chat.completions.create(
            name="analyze-low-risk",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
            model=model,
            messages=[{"role": "system", "content": prompt}],
        )
    else:
        response = await client.chat.completions.create(
            name="analyze-low-risk",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": reminder},
            ],
        )
    content = response.choices[0].message.content
    if content is None:
        raise ValueError("Model response did not include content")
    try:
        return AnalysisOutput.from_output(content)
    except ValueError:
        return []
