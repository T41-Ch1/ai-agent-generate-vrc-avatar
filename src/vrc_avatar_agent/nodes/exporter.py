"""Exporter node - Handles final export and packaging of the avatar."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage

from vrc_avatar_agent.llm import get_llm
from vrc_avatar_agent.state import AgentState, WorkflowPhase

logger = logging.getLogger(__name__)


async def exporter_node(state: AgentState) -> dict[str, Any]:
    """Handle the final export phase of the avatar.

    Generates a summary of the completed avatar and marks the workflow as complete.
    """
    logger.info("Starting export phase")

    avatar_spec = state.get("avatar_spec", {})
    blender_ops = state.get("blender_operations", [])
    unity_ops = state.get("unity_operations", [])

    llm = get_llm()

    summary_prompt = f"""\
VRChatアバターの作成が完了しました。以下の内容で最終サマリーを生成してください。

## アバター仕様
{_format_spec(avatar_spec)}

## 作業実績
- Blender操作数: {len(blender_ops)}
- Unity操作数: {len(unity_ops)}
- 成功したBlender操作: {sum(1 for op in blender_ops if op.get('status') == 'success')}
- 成功したUnity操作: {sum(1 for op in unity_ops if op.get('status') == 'success')}

## 出力
以下の形式でサマリーを出力してください：
1. アバターの概要
2. 含まれる機能
3. VRChatでの使用方法
4. 注意事項・制限事項
"""

    messages = [
        SystemMessage(content="あなたはVRChatアバター作成のアシスタントです。作業完了のサマリーを生成してください。"),
        *state["messages"],
        AIMessage(content=summary_prompt),
    ]

    response = await llm.ainvoke(messages)

    return {
        "messages": [response],
        "current_phase": WorkflowPhase.COMPLETED.value,
        "phase_history": [WorkflowPhase.EXPORT.value],
        "exported": True,
    }


def _format_spec(spec: dict[str, Any]) -> str:
    """Format avatar spec for display."""
    import json
    return json.dumps(spec, indent=2, ensure_ascii=False)
