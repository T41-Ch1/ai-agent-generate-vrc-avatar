"""Blender MCP tool wrappers for avatar modeling operations.

These tools interact with Blender via the Blender MCP server to create,
modify, and export 3D avatar models.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
from langchain_core.tools import tool

from vrc_avatar_agent.config import get_config

logger = logging.getLogger(__name__)

config = get_config()
BLENDER_MCP_URL = config.blender_mcp.server_url


async def _call_blender_mcp(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call the Blender MCP server with a JSON-RPC request.

    Args:
        method: The MCP method to call.
        params: Optional parameters for the method.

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
        response = await client.post(f"{BLENDER_MCP_URL}/jsonrpc", json=payload)
        response.raise_for_status()
        result = response.json()
        if "error" in result:
            raise RuntimeError(f"Blender MCP error: {result['error']}")
        return result.get("result", {})


@tool
async def blender_create_object(
    object_type: str,
    name: str,
    location: list[float] | None = None,
    scale: list[float] | None = None,
) -> str:
    """Create a 3D object in Blender.

    Args:
        object_type: Type of object (MESH, ARMATURE, EMPTY, etc.)
        name: Name for the object.
        location: XYZ location [x, y, z]. Defaults to origin.
        scale: XYZ scale [x, y, z]. Defaults to [1, 1, 1].

    Returns:
        JSON string with the result.
    """
    params = {
        "object_type": object_type,
        "name": name,
        "location": location or [0, 0, 0],
        "scale": scale or [1, 1, 1],
    }
    result = await _call_blender_mcp("tools/call", {"name": "create_object", "arguments": params})
    return json.dumps(result)


@tool
async def blender_modify_object(
    name: str,
    location: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
    visible: bool | None = None,
) -> str:
    """Modify properties of an existing Blender object.

    Args:
        name: Name of the object to modify.
        location: New XYZ location.
        rotation: New XYZ rotation in degrees.
        scale: New XYZ scale.
        visible: Visibility toggle.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {"name": name}
    if location is not None:
        params["location"] = location
    if rotation is not None:
        params["rotation"] = rotation
    if scale is not None:
        params["scale"] = scale
    if visible is not None:
        params["visible"] = visible
    result = await _call_blender_mcp("tools/call", {"name": "modify_object", "arguments": params})
    return json.dumps(result)


@tool
async def blender_add_modifier(
    object_name: str,
    modifier_type: str,
    modifier_name: str = "",
    properties: dict[str, Any] | None = None,
) -> str:
    """Add a modifier to a Blender object.

    Args:
        object_name: Name of the target object.
        modifier_type: Type of modifier (MIRROR, SUBSURF, ARMATURE, etc.)
        modifier_name: Optional custom name for the modifier.
        properties: Additional modifier properties.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {
        "object_name": object_name,
        "modifier_type": modifier_type,
    }
    if modifier_name:
        params["modifier_name"] = modifier_name
    if properties:
        params["properties"] = properties
    result = await _call_blender_mcp("tools/call", {"name": "add_modifier", "arguments": params})
    return json.dumps(result)


@tool
async def blender_create_material(
    name: str,
    base_color: list[float] | None = None,
    metallic: float = 0.0,
    roughness: float = 0.5,
) -> str:
    """Create a material in Blender.

    Args:
        name: Material name.
        base_color: RGBA color [r, g, b, a] with values 0-1.
        metallic: Metallic value 0-1.
        roughness: Roughness value 0-1.

    Returns:
        JSON string with the result.
    """
    params: dict[str, Any] = {
        "name": name,
        "base_color": base_color or [0.8, 0.8, 0.8, 1.0],
        "metallic": metallic,
        "roughness": roughness,
    }
    result = await _call_blender_mcp(
        "tools/call", {"name": "create_material", "arguments": params}
    )
    return json.dumps(result)


@tool
async def blender_assign_material(object_name: str, material_name: str) -> str:
    """Assign a material to an object.

    Args:
        object_name: Name of the target object.
        material_name: Name of the material to assign.

    Returns:
        JSON string with the result.
    """
    params = {"object_name": object_name, "material_name": material_name}
    result = await _call_blender_mcp(
        "tools/call", {"name": "assign_material", "arguments": params}
    )
    return json.dumps(result)


@tool
async def blender_create_armature(
    name: str = "Armature",
    bone_structure: str = "humanoid",
) -> str:
    """Create an armature (skeleton) for the avatar.

    Args:
        name: Name for the armature.
        bone_structure: Type of bone structure ('humanoid', 'custom').

    Returns:
        JSON string with the result.
    """
    params = {"name": name, "bone_structure": bone_structure}
    result = await _call_blender_mcp(
        "tools/call", {"name": "create_armature", "arguments": params}
    )
    return json.dumps(result)


@tool
async def blender_add_shape_key(
    object_name: str,
    shape_key_name: str,
    from_mix: bool = False,
) -> str:
    """Add a shape key (blend shape) to an object for expressions/visemes.

    Args:
        object_name: Name of the mesh object.
        shape_key_name: Name for the shape key.
        from_mix: Whether to create from current mix.

    Returns:
        JSON string with the result.
    """
    params = {
        "object_name": object_name,
        "shape_key_name": shape_key_name,
        "from_mix": from_mix,
    }
    result = await _call_blender_mcp(
        "tools/call", {"name": "add_shape_key", "arguments": params}
    )
    return json.dumps(result)


@tool
async def blender_execute_python(code: str) -> str:
    """Execute arbitrary Python code in Blender for complex operations.

    Use this for operations not covered by other tools, such as
    detailed mesh editing, weight painting, UV mapping, etc.

    Args:
        code: Python code to execute in Blender's context.

    Returns:
        JSON string with the execution result.
    """
    params = {"code": code}
    result = await _call_blender_mcp("tools/call", {"name": "execute_code", "arguments": params})
    return json.dumps(result)


@tool
async def blender_export_fbx(
    filepath: str,
    selected_only: bool = False,
    apply_modifiers: bool = True,
    mesh_smooth_type: str = "FACE",
    add_leaf_bones: bool = False,
) -> str:
    """Export the current scene or selection as FBX for Unity import.

    Args:
        filepath: Output file path for the FBX file.
        selected_only: Export only selected objects.
        apply_modifiers: Apply modifiers before export.
        mesh_smooth_type: Smoothing type (FACE, EDGE, OFF).
        add_leaf_bones: Add leaf bones to armature.

    Returns:
        JSON string with the export result.
    """
    params = {
        "filepath": filepath,
        "selected_only": selected_only,
        "apply_modifiers": apply_modifiers,
        "mesh_smooth_type": mesh_smooth_type,
        "add_leaf_bones": add_leaf_bones,
    }
    result = await _call_blender_mcp("tools/call", {"name": "export_fbx", "arguments": params})
    return json.dumps(result)


@tool
async def blender_get_scene_info() -> str:
    """Get information about the current Blender scene.

    Returns:
        JSON string with scene information including objects, materials, etc.
    """
    result = await _call_blender_mcp("tools/call", {"name": "get_scene_info", "arguments": {}})
    return json.dumps(result)


@tool
async def blender_get_object_info(name: str) -> str:
    """Get detailed information about a specific Blender object.

    Args:
        name: Name of the object.

    Returns:
        JSON string with object details (vertices, faces, materials, modifiers, etc.)
    """
    result = await _call_blender_mcp(
        "tools/call", {"name": "get_object_info", "arguments": {"name": name}}
    )
    return json.dumps(result)


# Collect all Blender tools for registration
blender_tools = [
    blender_create_object,
    blender_modify_object,
    blender_add_modifier,
    blender_create_material,
    blender_assign_material,
    blender_create_armature,
    blender_add_shape_key,
    blender_execute_python,
    blender_export_fbx,
    blender_get_scene_info,
    blender_get_object_info,
]
