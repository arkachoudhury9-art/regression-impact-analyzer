from pydantic import BaseModel, Field
from typesafe_sdk import AsyncTypeSafeClient, Choice, Score

from regression_agents.prompts.change_category import CHANGE_CATEGORY_PROMPT


class JevRequest(BaseModel):
    file_content: str
    change: str


class JevResult(BaseModel):
    category: str = Field(min_length=1)
    score: float


class JevAnalyzer:
    def __init__(self, api_key: str) -> None:
        if not api_key.strip():
            raise ValueError("JEV api_key is required")
        self.api_key = api_key

    async def classify(self, request: JevRequest) -> JevResult:
        request = JevRequest.model_validate(request)
        category = CHANGE_CATEGORY_PROMPT["category"]
        criticality = CHANGE_CATEGORY_PROMPT["criticality"]
        async with AsyncTypeSafeClient(api_key=self.api_key) as client:
            response = await client.system_one(
                state={"file_content": request.file_content, "change": request.change},
                questions={
                    "tone": Choice(
                        instructions=category["instructions"],
                        criteria=category["criteria"],
                    ),
                    "urgency": Score(
                        instructions=criticality["instructions"],
                        criteria=criticality["criteria"],
                    ),
                },
            )
        return JevResult(
            category=response.choices["tone"].choice,
            score=response.scores["urgency"].score,
        )
