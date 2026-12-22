from typing import Literal

from langfuse import get_client, observe
from pydantic import BaseModel, Field

from regression_agents.model_provider import current_config, get_openrouter_client
from regression_agents.schemas import AnalysisLevel

CategoryName = Literal["template", "business_logic", "ui"]

CHANGE_CATEGORY_INSTRUCTIONS = """
Classify one git commit. `file_content` is the files after the commit. `change` is the diffs for every file in that commit.
The files may be in any programming language, or in several. Judge the behavior, not the language or framework.

Choose one category for the commit as a whole:
- template: scaffolding, generated files, or repeated structure that does not change product behavior.
- business_logic: rules, calculations, data handling, validation, persistence, permissions, or API behavior. Choose this when any file changes what the product does.
- ui: layout, styling, copy, templates, or other presentation, while the product rules stay the same.

Choose one criticality for the commit as a whole, using its most serious effect:
- low: copy, formatting, or presentation, with no change to behavior, data, security, or availability.
- medium: one feature's behavior changes. A mistake stays inside that feature and can be reverted without losing or exposing data.
- high: authentication, payments, data writes, or shared infrastructure. A mistake can lose data, expose data, or stop a core flow, and the files show no safe workaround.

Return category and criticality.
""".strip()


class ChangeCategoryResult(BaseModel):
    category: CategoryName
    criticality: AnalysisLevel


class _ChangeCategoryRequest(BaseModel):
    file_content: str = Field(min_length=1)
    change: str


class ChangeCategoryAnalyzer:
    @observe(name="classify-commit", capture_input=False, capture_output=False)
    async def classify(self, *, file_content: str, change: str) -> ChangeCategoryResult:
        request = _ChangeCategoryRequest(file_content=file_content, change=change)
        config = current_config()
        langfuse = get_client()
        langfuse.update_current_span(
            input={"change": request.change},
            metadata={"feature": "change-category"},
        )
        client = get_openrouter_client()
        try:
            completion = await client.chat.completions.parse(
                name="generate-classification",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
                model=config.model,
                temperature=0,
                messages=[
                    {"role": "system", "content": CHANGE_CATEGORY_INSTRUCTIONS},
                    {
                        "role": "user",
                        "content": (
                            f"file_content:\n{request.file_content}\n\n"
                            f"change:\n{request.change}"
                        ),
                    },
                ],
                response_format=ChangeCategoryResult,
            )
        finally:
            await client.close()
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            raise RuntimeError("Change category completion returned no parsed result")
        langfuse.update_current_span(output=parsed.model_dump())
        return parsed
