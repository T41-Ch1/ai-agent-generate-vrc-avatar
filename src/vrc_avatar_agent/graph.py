"""LangGraph workflow definition for VRC Avatar Agent.

Defines the state graph that orchestrates the avatar creation pipeline:
  User Input → Planner → Blender Modeling → Unity Setup → Validation → Export
                              ↑                  ↑            │
                              └──── FIX_BLENDER ─┘            │
                                                 └─ FIX_UNITY ┘
"""

from __future__ import annotations

import logging
from typing import Literal

from langgraph.graph import END, StateGraph

from vrc_avatar_agent.nodes.blender import blender_modeling_node
from vrc_avatar_agent.nodes.exporter import exporter_node
from vrc_avatar_agent.nodes.planner import planner_node
from vrc_avatar_agent.nodes.reviewer import reviewer_node
from vrc_avatar_agent.nodes.unity import unity_setup_node
from vrc_avatar_agent.state import AgentState, WorkflowPhase

logger = logging.getLogger(__name__)


def route_after_review(
    state: AgentState,
) -> Literal["blender_modeling", "unity_setup", "exporter", "__end__"]:
    """Route to the next node based on the reviewer's verdict.

    Args:
        state: Current agent state.

    Returns:
        Name of the next node to execute.
    """
    phase = state.get("current_phase", "")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    # Check retry limit
    if retry_count >= max_retries:
        logger.warning(f"Max retries ({max_retries}) reached, forcing export")
        return "exporter"

    if phase == WorkflowPhase.MODELING.value:
        return "blender_modeling"
    elif phase == WorkflowPhase.UNITY_SETUP.value:
        return "unity_setup"
    elif phase == WorkflowPhase.EXPORT.value:
        return "exporter"
    elif phase == WorkflowPhase.ERROR.value:
        return "__end__"
    else:
        return "exporter"


def increment_retry(state: AgentState) -> dict:
    """Increment retry count when looping back for fixes."""
    return {"retry_count": state.get("retry_count", 0) + 1}


def build_graph() -> StateGraph:
    """Build and compile the LangGraph workflow for avatar creation.

    Returns:
        Compiled LangGraph state graph.
    """
    # Define the graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("blender_modeling", blender_modeling_node)
    workflow.add_node("unity_setup", unity_setup_node)
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("exporter", exporter_node)

    # Define edges - the main workflow pipeline
    workflow.set_entry_point("planner")

    # Planner → Blender Modeling
    workflow.add_edge("planner", "blender_modeling")

    # Blender Modeling → Unity Setup
    workflow.add_edge("blender_modeling", "unity_setup")

    # Unity Setup → Reviewer
    workflow.add_edge("unity_setup", "reviewer")

    # Reviewer → conditional routing (fix loops or export)
    workflow.add_conditional_edges(
        "reviewer",
        route_after_review,
        {
            "blender_modeling": "blender_modeling",
            "unity_setup": "unity_setup",
            "exporter": "exporter",
            "__end__": END,
        },
    )

    # Exporter → End
    workflow.add_edge("exporter", END)

    return workflow.compile()


def get_graph():
    """Get the compiled graph instance.

    Returns:
        Compiled LangGraph workflow.
    """
    return build_graph()
