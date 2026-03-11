"""Unity MCP tool wrappers for VRChat avatar setup.

These tools interact with Unity via the Unity MCP server to configure
avatars with VRChat SDK components and settings.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


# Unity MCP uses stdio transport typically, but we also support HTTP for flexibility.
# The actual MCP client connection is managed in the graph nodes.


async def _call_unity_mcp(
    method: str,
    params: dict[str, Any] | None = None,
    server_url: str = "http://localhost:8500",
) -> dict[str, Any]:
    """Call the Unity MCP server.

    Args:
        method: The MCP tool method to call.
        params: Optional parameters.
        server_url: Unity MCP server URL.

    Returns:
        The result from the MCP server.
    """
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params or {},
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(f"{server_url}/jsonrpc", json=payload)
        response.raise_for_status()
        result = response.json()
        if "error" in result:
            raise RuntimeError(f"Unity MCP error: {result['error']}")
        return result.get("result", {})


@tool
async def unity_manage_scene(
    action: str,
    scene_name: str = "",
    page_size: int = 50,
    cursor: str = "",
) -> str:
    """Manage Unity scenes - load, save, or get hierarchy.

    Args:
        action: Action to perform ('load', 'save', 'get_hierarchy', 'new').
        scene_name: Name of the scene (for load/save).
        page_size: Items per page for hierarchy queries.
        cursor: Pagination cursor.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if scene_name:
        params["scene_name"] = scene_name
    if action == "get_hierarchy":
        params["page_size"] = page_size
        if cursor:
            params["cursor"] = cursor
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_scene", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_gameobject(
    action: str,
    name: str = "",
    path: str = "",
    parent_path: str = "",
    position: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
) -> str:
    """Manage Unity GameObjects - create, modify, delete, or get info.

    Args:
        action: Action ('create', 'modify', 'delete', 'get_components').
        name: GameObject name.
        path: Hierarchy path to the GameObject.
        parent_path: Parent object path (for create).
        position: World position [x, y, z].
        rotation: Euler rotation [x, y, z].
        scale: Scale [x, y, z].

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if name:
        params["name"] = name
    if path:
        params["path"] = path
    if parent_path:
        params["parent_path"] = parent_path
    if position:
        params["position"] = position
    if rotation:
        params["rotation"] = rotation
    if scale:
        params["scale"] = scale
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_gameobject", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_components(
    action: str,
    game_object_path: str,
    component_type: str = "",
    properties: dict[str, Any] | None = None,
) -> str:
    """Manage components on Unity GameObjects.

    Args:
        action: Action ('add', 'remove', 'modify', 'get').
        game_object_path: Path to the target GameObject.
        component_type: Type of component (e.g., 'VRCAvatarDescriptor').
        properties: Component properties to set.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {
        "action": action,
        "game_object_path": game_object_path,
    }
    if component_type:
        params["component_type"] = component_type
    if properties:
        params["properties"] = properties
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_components", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_asset(
    action: str,
    asset_path: str = "",
    asset_type: str = "",
    search_query: str = "",
    page_size: int = 25,
    page_number: int = 1,
) -> str:
    """Manage Unity assets - import, search, or get info.

    Args:
        action: Action ('import', 'search', 'get_info', 'create').
        asset_path: Path to the asset.
        asset_type: Type filter for search.
        search_query: Search query string.
        page_size: Results per page for search.
        page_number: Page number for search.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if asset_path:
        params["asset_path"] = asset_path
    if asset_type:
        params["asset_type"] = asset_type
    if search_query:
        params["search_query"] = search_query
    if action == "search":
        params["page_size"] = page_size
        params["page_number"] = page_number
        params["generate_preview"] = False
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_asset", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_animation(
    action: str,
    game_object_path: str = "",
    animation_clip: str = "",
    controller_path: str = "",
    properties: dict[str, Any] | None = None,
) -> str:
    """Manage animations and Animator controllers in Unity.

    Args:
        action: Action ('create_controller', 'add_layer', 'add_state', 'set_parameter').
        game_object_path: Path to the GameObject with Animator.
        animation_clip: Path to animation clip asset.
        controller_path: Path to the Animator Controller asset.
        properties: Additional animation properties.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if game_object_path:
        params["game_object_path"] = game_object_path
    if animation_clip:
        params["animation_clip"] = animation_clip
    if controller_path:
        params["controller_path"] = controller_path
    if properties:
        params["properties"] = properties
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_animation", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_material(
    action: str,
    material_path: str = "",
    shader_name: str = "",
    properties: dict[str, Any] | None = None,
) -> str:
    """Manage Unity materials.

    Args:
        action: Action ('create', 'modify', 'get_info').
        material_path: Path to the material asset.
        shader_name: Shader to use (e.g., 'Standard', 'VRChat/Mobile/Toon Lit').
        properties: Material properties.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if material_path:
        params["material_path"] = material_path
    if shader_name:
        params["shader_name"] = shader_name
    if properties:
        params["properties"] = properties
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_material", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_create_script(
    script_name: str,
    script_content: str,
    script_path: str = "Assets/Scripts",
) -> str:
    """Create a C# script in the Unity project.

    Useful for creating VRChat-specific components or helper scripts.

    Args:
        script_name: Name of the script (without .cs extension).
        script_content: The C# source code content.
        script_path: Directory path for the script.

    Returns:
        JSON string with the result.
    """
    params = {
        "script_name": script_name,
        "script_content": script_content,
        "script_path": script_path,
    }
    result = await _call_unity_mcp(
        "tools/call", {"name": "create_script", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_manage_editor(
    action: str,
    properties: dict[str, Any] | None = None,
) -> str:
    """Manage Unity Editor state - play mode, build settings, etc.

    Args:
        action: Action ('get_state', 'play', 'pause', 'stop', 'build').
        properties: Additional properties for the action.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"action": action}
    if properties:
        params["properties"] = properties
    result = await _call_unity_mcp(
        "tools/call", {"name": "manage_editor", "arguments": params}
    )
    return json.dumps(result)


@tool
async def unity_read_console(
    log_type: str = "All",
    count: int = 20,
) -> str:
    """Read Unity console output for errors and warnings.

    Args:
        log_type: Filter by type ('All', 'Error', 'Warning', 'Log').
        count: Number of log entries to retrieve.

    Returns:
        JSON string with console output.
    """
    params = {"log_type": log_type, "count": count}
    result = await _call_unity_mcp(
        "tools/call", {"name": "read_console", "arguments": params}
    )
    return json.dumps(result)


# Collect all Unity tools for registration
unity_tools = [
    unity_manage_scene,
    unity_manage_gameobject,
    unity_manage_components,
    unity_manage_asset,
    unity_manage_animation,
    unity_manage_material,
    unity_create_script,
    unity_manage_editor,
    unity_read_console,
]
