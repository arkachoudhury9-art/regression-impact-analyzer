from regression_agents.agents.graph.state import RegressionState


def route_analysis(state: RegressionState) -> str:
    if state["analysis_level"] == "low":
        return "low"
    elif state["analysis_level"] == "medium":
        return "medium"
    else:
        return "high"


def human_analysis_decision(state: RegressionState) -> str:
    if state["human_analysis_decision"] is None:
        return "pending"
    elif state["human_analysis_decision"]:
        return "high"
    else:
        return "medium"