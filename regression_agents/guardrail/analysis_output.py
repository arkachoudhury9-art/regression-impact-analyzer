import json

from pydantic import BaseModel, ValidationError

from regression_agents.schemas import RegressionRisk


class AnalysisOutput(BaseModel):
    regression_risks: list[RegressionRisk]

    @classmethod
    def from_output(cls, output: object) -> list[dict[str, str]]:
        if output is None:
            raise ValueError("Analysis agent returned no output")
        if isinstance(output, BaseModel):
            output = output.model_dump()
        if isinstance(output, str):
            text = output.strip()
            if text.startswith("```"):
                text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            try:
                output = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError("Analysis output is not valid JSON") from exc
        try:
            validated = cls.model_validate(output)
        except ValidationError as exc:
            raise ValueError("Analysis output failed schema validation") from exc
        return [risk.model_dump() for risk in validated.regression_risks]
