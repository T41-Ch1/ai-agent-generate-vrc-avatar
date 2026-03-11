"""State definitions for the VRC Avatar Agent LangGraph workflow."""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from enum import Enum
from typing import Annotated, Any

from langgraph.graph import MessagesState


class AvatarStyle(str, Enum):
    """Avatar style categories."""

    HUMANOID = "humanoid"
    ANIME = "anime"
    FURRY = "furry"
    ROBOT = "robot"
    FANTASY = "fantasy"
    CUSTOM = "custom"


class WorkflowPhase(str, Enum):
    """Current phase of the avatar creation workflow."""

    PLANNING = "planning"
    MODELING = "modeling"
    TEXTURING = "texturing"
    RIGGING = "rigging"
    UNITY_SETUP = "unity_setup"
    VRC_CONFIG = "vrc_config"
    VALIDATION = "validation"
    EXPORT = "export"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class AvatarSpec:
    """Specification for the avatar to be created."""

    description: str = ""
    style: AvatarStyle = AvatarStyle.HUMANOID
    height_cm: float = 160.0
    colors: dict[str, str] = field(default_factory=dict)
    features: list[str] = field(default_factory=list)
    accessories: list[str] = field(default_factory=list)
    clothing: list[str] = field(default_factory=list)
    expressions: list[str] = field(
        default_factory=lambda: ["neutral", "happy", "sad", "angry", "surprised"]
    )
    visemes: bool = True
    eye_tracking: bool = True
    full_body_tracking: bool = False
    performance_rank: str = "Medium"  # Excellent, Good, Medium, Poor, Very Poor


class AgentState(MessagesState):
    """State for the VRC Avatar Agent workflow.

    Extends MessagesState to include chat message history
    and adds avatar-specific state fields.
    """

    # User input
    user_request: str = ""

    # Avatar specification (parsed from user input)
    avatar_spec: dict[str, Any] = field(default_factory=dict)

    # Workflow tracking
    current_phase: str = WorkflowPhase.PLANNING.value
    phase_history: Annotated[list[str], operator.add] = field(default_factory=list)

    # Blender state
    blender_project_path: str = ""
    blender_model_ready: bool = False
    blender_operations: Annotated[list[dict[str, Any]], operator.add] = field(
        default_factory=list
    )

    # Unity state
    unity_project_path: str = ""
    unity_avatar_ready: bool = False
    unity_operations: Annotated[list[dict[str, Any]], operator.add] = field(
        default_factory=list
    )

    # VRChat specific
    vrc_avatar_descriptor_set: bool = False
    vrc_pipeline_manager_set: bool = False
    vrc_expression_menu_set: bool = False
    vrc_expression_params_set: bool = False

    # Validation results
    validation_errors: Annotated[list[str], operator.add] = field(default_factory=list)
    validation_warnings: Annotated[list[str], operator.add] = field(default_factory=list)
    polygon_count: int = 0
    material_count: int = 0
    bone_count: int = 0

    # Export
    export_path: str = ""
    exported: bool = False

    # Error handling
    error_message: str = ""
    retry_count: int = 0
    max_retries: int = 3
