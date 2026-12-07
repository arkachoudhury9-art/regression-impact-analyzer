
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Checkpointer

from regression_agents.agents.graph.conditions import (
    human_analysis_decision,
    route_analysis,
)
from regression_agents.agents.graph.nodes import (
    analyze_changed_files,
    high_analysis,
    human_review_decision,
    low_analysis,
    medium_analysis,
)
from regression_agents.agents.graph.state import RegressionState


def build_graph(
    checkpointer: Checkpointer = None,
) -> CompiledStateGraph[RegressionState, None, RegressionState, RegressionState]:
    graph_builder = StateGraph[
        RegressionState, None, RegressionState, RegressionState
    ](RegressionState)

    graph_builder.add_node("analyze_changed_files", analyze_changed_files)
    graph_builder.add_node("low_analysis", low_analysis)
    graph_builder.add_node("medium_analysis", medium_analysis)
    graph_builder.add_node("high_analysis", high_analysis)
    graph_builder.add_node("human_review_decision", human_review_decision)

    graph_builder.add_edge(START, "analyze_changed_files")

    graph_builder.add_conditional_edges(
        "analyze_changed_files",
        route_analysis,
        {
            "low": "low_analysis",
            "medium": "medium_analysis",
            "high": "human_review_decision",
        },
    )

    graph_builder.add_conditional_edges(
        "human_review_decision",
        human_analysis_decision,
        {
            "high": "high_analysis",
            "medium": "medium_analysis",
        },
    )

    graph_builder.add_edge("low_analysis", END)
    graph_builder.add_edge("medium_analysis", END)
    graph_builder.add_edge("high_analysis", END)

    return graph_builder.compile(checkpointer=checkpointer)
