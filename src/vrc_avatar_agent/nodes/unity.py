"""Unity node - Sets up the avatar in Unity with VRChat SDK components."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage

from vrc_avatar_agent.llm import get_llm
from vrc_avatar_agent.state import AgentState, WorkflowPhase
from vrc_avatar_agent.tools.unity_tools import unity_tools

logger = logging.getLogger(__name__)

UNITY_SYSTEM_PROMPT = """\
あなたはUnityとVRChat SDKを使ってアバターをセットアップする専門家AIです。
Unity MCP経由でUnity Editorを操作し、VRChat用アバターの設定を行います。

## セットアップ手順

1. **FBXインポート**: BlenderからエクスポートしたFBXファイルをUnityにインポート
2. **インポート設定**: 
   - Rig設定をHumanoidに変更
   - アニメーションタイプをHumanoidに設定
   - ボーンマッピングの確認・修正
3. **マテリアル設定**:
   - VRChat推奨シェーダーの適用（VRChat/Mobile/Toon Lit等）
   - テクスチャの割り当て
4. **VRChat Avatar Descriptor設定**:
   - VRC_AvatarDescriptor コンポーネントの追加
   - View Position（目線位置）の設定
   - Lip Sync設定（Viseme BlendShapes）
   - Eye Look設定（アイトラッキング）
5. **Expression Menu & Parameters**:
   - VRCExpressionsMenu の作成
   - VRCExpressionParameters の作成
   - 表情切り替え用のメニュー項目追加
6. **Animator Controller設定**:
   - FXレイヤーの設定
   - Gesture, Action レイヤーの設定
   - 表情アニメーションの設定
7. **Pipeline Manager**:
   - VRC_PipelineManager の設定

## VRChat SDK固有の設定

- Avatar Descriptor の viewPosition は両目の間付近に設定
- Lip Sync Mode: Viseme Blend Shape
- 標準ビゼム: vrc.v_sil, vrc.v_pp, vrc.v_ff, vrc.v_th, vrc.v_dd,
  vrc.v_kk, vrc.v_ss, vrc.v_ch, vrc.v_nn, vrc.v_rr, vrc.v_aa,
  vrc.v_e, vrc.v_ih, vrc.v_oh, vrc.v_ou
- Eye Look: 左右の目のボーンを指定

## パフォーマンス最適化

- 不要なコンポーネントの削除
- テクスチャの圧縮設定
- Dynamic Boneの最適化（必要に応じて）

アバタースペック:
{avatar_spec}
"""


async def unity_setup_node(state: AgentState) -> dict[str, Any]:
    """Set up the avatar in Unity with VRChat SDK components.

    Imports the model from Blender and configures all VRChat-specific
    components and settings.
    """
    logger.info("Starting Unity setup phase")

    avatar_spec = state.get("avatar_spec", {})
    llm = get_llm()
    llm_with_tools = llm.bind_tools(unity_tools)

    system_prompt = UNITY_SYSTEM_PROMPT.format(
        avatar_spec=_format_spec(avatar_spec)
    )

    messages = [
        SystemMessage(content=system_prompt),
        *state["messages"],
    ]

    # Run the agent loop
    unity_ops = []
    max_iterations = 30
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        response = await llm_with_tools.ainvoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            logger.info(f"Unity tool call: {tool_name}({tool_args})")

            tool_fn = _get_tool_by_name(tool_name)
            if tool_fn:
                try:
                    result = await tool_fn.ainvoke(tool_args)
                    unity_ops.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result": result,
                        "status": "success",
                    })
                except Exception as e:
                    result = f"Error: {e}"
                    unity_ops.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result": result,
                        "status": "error",
                    })
                    logger.error(f"Unity tool error: {e}")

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
        "current_phase": WorkflowPhase.VALIDATION.value,
        "phase_history": [WorkflowPhase.UNITY_SETUP.value],
        "unity_avatar_ready": True,
        "unity_operations": unity_ops,
    }


def _get_tool_by_name(name: str):
    """Get a tool function by name."""
    for tool_fn in unity_tools:
        if tool_fn.name == name:
            return tool_fn
    return None


def _format_spec(spec: dict[str, Any]) -> str:
    """Format avatar spec for display in prompt."""
    import json
    return json.dumps(spec, indent=2, ensure_ascii=False)
