import json

from prompts.analyze_file_change import ANALYZE_CHANGED_FILES_PROMPT

from regression_agents.model_provider import LOW_MEDIUM_MODEL, openrouter_client
from regression_agents.state import RegressionState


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
    response = await openrouter_client.chat.completions.create(
        model=LOW_MEDIUM_MODEL,
        messages=[
            {"role": "system", "content": updated_prompt},
        ],
    )
    result = json.loads(response.choices[0].message.content)
    return {
        'change_summary': result['change_summary'],
        'analysis_level': result['analysis_level'],
    }
