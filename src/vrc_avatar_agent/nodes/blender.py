"""Blender node - Creates the 3D avatar model using Blender MCP."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage

from vrc_avatar_agent.llm import get_llm
from vrc_avatar_agent.state import AgentState, WorkflowPhase
from vrc_avatar_agent.tools.blender_tools import blender_tools

logger = logging.getLogger(__name__)

BLENDER_SYSTEM_PROMPT = """\
あなたはBlenderを使って3Dアバターモデルを作成する専門家AIです。
Unity MCP経由でBlenderを操作し、VRChat用のアバターモデルを作成します。

利用可能なツールを使って以下の手順でアバターを作成してください：

## モデリング手順

1. **基本メッシュ作成**: 体、頭、手足の基本形状を作成
2. **ディテール追加**: 髪、目、耳などの特徴的な部分をモデリング
3. **服装・アクセサリー**: 衣装やアクセサリーのモデリング
4. **UV展開**: テクスチャマッピング用のUV展開
5. **マテリアル設定**: 各パーツにマテリアルを割り当て
6. **アーマチュア作成**: ヒューマノイドボーン構造の作成
7. **ウェイトペイント**: メッシュとボーンの関連付け
8. **シェイプキー作成**: 表情（Expressions）とビゼム（Visemes）
9. **FBXエクスポート**: Unity用にFBXファイルをエクスポート

## VRChat固有の注意点

- ボーン構造はUnity Humanoidリグに準拠すること
- 必須ボーン: Hips, Spine, Chest, Neck, Head, LeftUpperArm, LeftLowerArm, LeftHand,
  RightUpperArm, RightLowerArm, RightHand, LeftUpperLeg, LeftLowerLeg, LeftFoot,
  RightUpperLeg, RightLowerLeg, RightFoot
- シェイプキーの命名規則: vrc.v_aa, vrc.v_ch, vrc.v_dd, vrc.v_e, vrc.v_ff, etc.
- 表情シェイプキー: happy, sad, angry, surprised, etc.
- メッシュの原点はアバターの足元に配置
- スケール: 1 Blender unit = 1 meter

## パフォーマンスガイドライン (アバタースペックに基づいて調整)

指定されたパフォーマンスランクに応じてポリゴン数を制限してください。

アバタースペック:
{avatar_spec}
"""


async def blender_modeling_node(state: AgentState) -> dict[str, Any]:
    """Create the 3D avatar model in Blender.

    Uses the avatar specification to guide the modeling process,
    interacting with Blender through MCP tools.
    """
    logger.info("Starting Blender modeling phase")

    avatar_spec = state.get("avatar_spec", {})
    llm = get_llm()
    llm_with_tools = llm.bind_tools(blender_tools)

    system_prompt = BLENDER_SYSTEM_PROMPT.format(
        avatar_spec=_format_spec(avatar_spec)
    )

    messages = [
        SystemMessage(content=system_prompt),
        *state["messages"],
    ]

    # Run the agent loop - let the LLM decide which tools to call
    blender_ops = []
    max_iterations = 30
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        response = await llm_with_tools.ainvoke(messages)
        messages.append(response)

        # Check if the LLM wants to call tools
        if not response.tool_calls:
            break

        # Execute each tool call
        from langchain_core.messages import ToolMessage

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            logger.info(f"Blender tool call: {tool_name}({tool_args})")

            # Find and execute the tool
            tool_fn = _get_tool_by_name(tool_name)
            if tool_fn:
                try:
                    result = await tool_fn.ainvoke(tool_args)
                    blender_ops.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result": result,
                        "status": "success",
                    })
                except Exception as e:
                    result = f"Error: {e}"
                    blender_ops.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result": result,
                        "status": "error",
                    })
                    logger.error(f"Blender tool error: {e}")

                messages.append(
                    ToolMessage(content=str(result), tool_call_id=tool_call["id"])
                )
            else:
                messages.append(
                    ToolMessage(
                        content=f"Unknown tool: {tool_name}",
                        tool_call_id=tool_call["id"],
                    )
                )

    return {
        "messages": [messages[-1]] if messages else [],
        "current_phase": WorkflowPhase.UNITY_SETUP.value,
        "phase_history": [WorkflowPhase.MODELING.value],
        "blender_model_ready": True,
        "blender_operations": blender_ops,
    }


def _get_tool_by_name(name: str):
    """Get a tool function by name."""
    for tool_fn in blender_tools:
        if tool_fn.name == name:
            return tool_fn
    return None


def _format_spec(spec: dict[str, Any]) -> str:
    """Format avatar spec for display in prompt."""
    import json
    return json.dumps(spec, indent=2, ensure_ascii=False)
