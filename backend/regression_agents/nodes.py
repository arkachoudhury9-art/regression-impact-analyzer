import json
import os
from typing import Literal

from config.settings import BACKEND_ENV_PATH
from dotenv import load_dotenv
from openai import AsyncOpenAI
from prompts.analyze_file_change import ANALYZE_CHANGED_FILES_PROMPT
from pydantic import BaseModel

from regression_agents.model_provider import ANTHROPIC_MODEL, anthropic_client
from regression_agents.state import RegressionState

load_dotenv(BACKEND_ENV_PATH)

_client = AsyncOpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)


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
    response = await _client.chat.completions.create(
        model="openai/gpt-6-luna",
        messages=[
            {"role": "system", "content": updated_prompt},
        ],
    )
    result = json.loads(response.choices[0].message.content)
    return {
        'change_summary': result['change_summary'],
        'analysis_level': result['analysis_level'],
    }


class ChangedFilesAnalysis(BaseModel):
    change_summary: str
    analysis_level: Literal["low", "medium", "high"]


async def analyze_changed_files_anthropic(state: RegressionState) -> dict:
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
    response = await anthropic_client.messages.parse(
        model=ANTHROPIC_MODEL,
        max_tokens=4096,
        system=updated_prompt,
        output_format=ChangedFilesAnalysis,
        messages=[
            {"role": "user", "content": "Return the change summary and analysis level."},
        ],
    )
    result = response.parsed_output
    if result is None:
        raise ValueError("Model response did not contain a change summary")
    return {
        "change_summary": result.change_summary,
        "analysis_level": result.analysis_level,
    }

    
