import json

from regression_agents.agents.graph.state import RegressionState
from regression_agents.model_provider import current_config, get_openrouter_client
from regression_agents.prompts.analyze_file_change import ANALYZE_CHANGED_FILES_PROMPT


async def analyze_changed_files(state: RegressionState) -> dict:
    changed_files = state["changed_files"]
    changes = []
    for file in changed_files:
        changes.append({
            'file_path': file['file_path'],
            'file_content': file['file_content'],
            'diff_content': file['diff_content'],
            'criticality': file['criticality'],
        })
    updated_prompt = ANALYZE_CHANGED_FILES_PROMPT.replace("{changed_files}", str(changes))
    response = await get_openrouter_client().chat.completions.create(
        name="summarize-change",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
        model=current_config().model,
        messages=[
            {"role": "system", "content": updated_prompt},
        ],
    )
    content = response.choices[0].message.content
    if content is None:
        raise ValueError("Model response did not include content")
    result = json.loads(content)
    return {
        'change_summary': result['change_summary'],
        'analysis_level': result['analysis_level'],
    }
