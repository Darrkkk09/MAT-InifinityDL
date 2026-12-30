from langgraph.graph import StateGraph, START, END

from agents.api_agent import api_agent_node
from agents.evaluator import evaluator_node
from agents.planner import planner_node
from agents.ui_agent import ui_agent_node
from graph.state import TestState


# Used to build and compile the 4-agent LangGraph workflow
def build_workflow():
    graph = StateGraph(TestState)

    graph.add_node("planner", planner_node)
    graph.add_node("api_agent", api_agent_node)
    graph.add_node("ui_agent", ui_agent_node)
    graph.add_node("evaluator", evaluator_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "api_agent")
    graph.add_edge("api_agent", "ui_agent")
    graph.add_edge("ui_agent", "evaluator")
    graph.add_edge("evaluator", END)

    return graph.compile()
