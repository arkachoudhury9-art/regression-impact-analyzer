import json

from pydantic import BaseModel, ValidationError

from regression_agents.schemas import RegressionRisk


def _message_text(message: object) -> str:
    if isinstance(message, dict):
        content = message.get("content")
    else:
        content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict):
            text = block.get("text") or block.get("content")
            if isinstance(text, str):
                parts.append(text)
    return "".join(parts)


def _tool_payloads(message: object) -> list[object]:
    if isinstance(message, dict):
        calls = message.get("tool_calls") or []
    else:
        calls = getattr(message, "tool_calls", None) or []
    payloads: list[object] = []
    for call in calls:
        if not isinstance(call, dict):
            continue
        args = call.get("args")
        if args is None and isinstance(call.get("function"), dict):
            args = call["function"].get("arguments")
        if isinstance(args, str) or isinstance(args, dict):
            payloads.append(args)
    return payloads


def _normalize_risks(output: dict) -> dict:
    risks = output.get("regression_risks")
    if not isinstance(risks, list):
        return output
    cleaned: list[object] = []
    for item in risks:
        if isinstance(item, dict):
            cleaned.append(_risk_item(item))
        else:
            cleaned.append(item)
    return {**output, "regression_risks": cleaned}


def _risk_item(item: dict) -> dict:
    item = dict(item)
    if "reason" not in item and isinstance(item.get("description"), str):
        item["reason"] = item["description"]
    if "affected_area" not in item and isinstance(item.get("area"), str):
        item["affected_area"] = item["area"]
    if "risk" not in item and isinstance(item.get("title"), str):
        item["risk"] = item["title"]
    severity = item.get("severity")
    if isinstance(severity, str):
        item["severity"] = severity.strip().lower()
    return item


def _partial_risks(output: object) -> list[dict[str, str]]:
    risks = output.get("regression_risks") if isinstance(output, dict) else None
    if not isinstance(risks, list):
        raise ValueError("Analysis output failed schema validation")
    kept: list[dict[str, str]] = []
    for item in risks:
        if not isinstance(item, dict):
            continue
        try:
            kept.append(RegressionRisk.model_validate(_risk_item(item)).model_dump())
        except ValidationError:
            continue
    if not kept:
        raise ValueError("Analysis output failed schema validation")
    return kept


def _parsed_content(cls: type["AnalysisOutput"], content: str | None) -> list[dict[str, str]]:
    if not content:
        return []
    try:
        return cls.from_output(content)
    except ValueError:
        return []


def _load_json(text: str) -> object:
    candidate = _json_text(text)
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return json.loads(candidate.replace("\n", " "))


def _json_text(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    if stripped.startswith("{"):
        return stripped
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end > start:
        return stripped[start : end + 1]
    return stripped


class AnalysisOutput(BaseModel):
    regression_risks: list[RegressionRisk]

    @classmethod
    def from_agent_result(cls, result: dict) -> list[dict[str, str]]:
        structured = result.get("structured_response")
        if structured is not None:
            try:
                parsed = cls.from_output(structured)
            except ValueError:
                parsed = []
            if parsed:
                return parsed
        for message in reversed(result.get("messages") or []):
            for payload in (*_tool_payloads(message), _message_text(message)):
                if not str(payload).strip():
                    continue
                try:
                    parsed = cls.from_output(payload)
                except ValueError:
                    continue
                if parsed:
                    return parsed
        return []

    @classmethod
    async def complete_findings(cls, prompt: str, model: str) -> list[dict[str, str]]:
        from regression_agents.model_provider import get_openrouter_client

        client = get_openrouter_client()
        reminder = (
            "Return the JSON object now. One finding for each independent change in the diff. "
            "Do not answer that no regression risk was found."
        )
        first = await client.chat.completions.create(
            name="repair-findings",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
            model=model,
            messages=[{"role": "system", "content": prompt}],
        )
        parsed = _parsed_content(cls, first.choices[0].message.content)
        if parsed:
            return parsed
        second = await client.chat.completions.create(
            name="repair-findings",  # pyright: ignore[reportCallIssue]  # Langfuse-only kwarg
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": reminder},
            ],
        )
        return _parsed_content(cls, second.choices[0].message.content)

    @classmethod
    def from_output(cls, output: object) -> list[dict[str, str]]:
        if output is None:
            raise ValueError("Analysis agent returned no output")
        if isinstance(output, BaseModel):
            output = output.model_dump()
        if isinstance(output, str):
            try:
                output = _load_json(output)
            except json.JSONDecodeError as exc:
                raise ValueError("Analysis output is not valid JSON") from exc
        if isinstance(output, list):
            output = {"regression_risks": output}
        elif isinstance(output, dict) and "regression_risks" not in output and "risks" in output:
            output = {"regression_risks": output["risks"]}
        if isinstance(output, dict):
            output = _normalize_risks(output)
        try:
            validated = cls.model_validate(output)
        except ValidationError:
            return _partial_risks(output)
        return [risk.model_dump() for risk in validated.regression_risks]
