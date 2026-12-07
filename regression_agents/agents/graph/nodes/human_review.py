from langgraph.types import interrupt

from regression_agents.agents.graph.state import RegressionState


def human_review_decision(state: RegressionState) -> dict:
    decision = interrupt({
        "type":"high_analysis_decision",
        "message": "This commit is high criticality. High analysis inspects the repository in depth and consumes a large number of tokens. Yes continues with high analysis. No uses medium analysis instead.",
        "change_summary":state["change_summary"],
        "changed_files":state["changed_files"],
    })
    return {
        "human_analysis_decision": decision["approved"],
    }
    