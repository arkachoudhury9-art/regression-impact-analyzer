import json

from config.analysis import MEDIUM_ANALYSIS_RUNNER
from langgraph.graph import END, START, StateGraph
from prompts.low_analysis import LOW_ANALYSIS_PROMPT

if MEDIUM_ANALYSIS_RUNNER == "langchain":
    from services.file_search_service import run_medium_analysis
elif MEDIUM_ANALYSIS_RUNNER == "sandbox":
    from services.sandbox_service import run_medium_analysis
else:
    raise RuntimeError("MEDIUM_ANALYSIS_RUNNER must be 'langchain' or 'sandbox'")

from regression_agents.model_provider import ANTHROPIC_MODEL, anthropic_client
from regression_agents.nodes import analyze_changed_files
from regression_agents.state import RegressionState


def route_analysis(state: RegressionState) -> str:
    if state["analysis_level"] == "low":
        return "low"
    elif state["analysis_level"] == "medium":
        return "medium"
    else:
        return "high"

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
    response = await anthropic_client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=4096,
        system=prompt,
        messages=[
            {"role": "user", "content": "Return the regression risks JSON."},
        ],
    )
    result = json.loads(response.content[0].text)
    return {
        "regression_risks": result["regression_risks"],
    }

async def medium_analysis(state: RegressionState) -> dict:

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

    regression_risks = await run_medium_analysis(
        repository_path=state["repository_path"],
        context=context,
    )

    return {
        "regression_risks": regression_risks,
    }

async def high_analysis(state: RegressionState) -> dict:
    return {}

graph_builder = StateGraph[RegressionState, None, RegressionState, RegressionState](RegressionState)

graph_builder.add_node("analyze_changed_files", analyze_changed_files)
graph_builder.add_node("low_analysis", low_analysis)
graph_builder.add_node("medium_analysis", medium_analysis)
graph_builder.add_node("high_analysis", high_analysis)
graph_builder.add_edge(START, "analyze_changed_files")

graph_builder.add_conditional_edges(
    "analyze_changed_files",
    route_analysis,
    {
        "low": "low_analysis",
        "medium": "medium_analysis",
        "high": "high_analysis",
    }
)

graph_builder.add_edge("low_analysis", END)
graph_builder.add_edge("medium_analysis", END)
graph_builder.add_edge("high_analysis", END)

graph = graph_builder.compile()