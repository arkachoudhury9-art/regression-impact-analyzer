from langgraph.graph import END, START, StateGraph

from regression_agents.agents.graph.conditions import route_analysis
from regression_agents.agents.graph.nodes import (
    analyze_changed_files,
    high_analysis,
    low_analysis,
    medium_analysis,
)
from regression_agents.agents.graph.state import RegressionState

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
