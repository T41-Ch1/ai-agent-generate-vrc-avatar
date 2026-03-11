"""Planner node - Analyzes user input and creates avatar specification."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage

from vrc_avatar_agent.llm import get_llm
from vrc_avatar_agent.state import AgentState, WorkflowPhase

logger = logging.getLogger(__name__)

PLANNER_SYSTEM_PROMPT = """\
あなたはVRChatアバター作成の専門家AIです。ユーザーの要望を分析し、\
アバターの詳細な仕様書を作成してください。

以下の項目を必ず含めてJSON形式で出力してください：

1. **description**: アバターの総合的な説明
2. **style**: スタイル (humanoid, anime, furry, robot, fantasy, custom)
3. **height_cm**: 身長（cm）- VRChat推奨: 100-200cm
4. **colors**: 色の指定 (skin, hair, eyes, etc.)
5. **features**: 外見的特徴のリスト (髪型、目の形、耳の形など)
6. **accessories**: アクセサリーのリスト
7. **clothing**: 衣装のリスト
8. **expressions**: 表情のリスト (デフォルト: neutral, happy, sad, angry, surprised)
9. **visemes**: リップシンク用ビゼム (true/false)
10. **eye_tracking**: アイトラッキング (true/false)
11. **full_body_tracking**: フルボディトラッキング対応 (true/false)
12. **performance_rank**: パフォーマンスランク目標 (Excellent, Good, Medium, Poor)

VRChat固有の制約：
- Excellentランク: ポリゴン数 32,000以下、マテリアル数 4以下、ボーン数 75以下
- Goodランク: ポリゴン数 70,000以下、マテリアル数 8以下、ボーン数 150以下
- Mediumランク: ポリゴン数 70,000以下、マテリアル数 8以下、ボーン数 256以下

ユーザーが指定していない項目はデフォルト値を使用してください。
JSON以外のテキストも含めて、計画を説明してください。
"""


async def planner_node(state: AgentState) -> dict[str, Any]:
    """Plan the avatar creation based on user input.

    Analyzes the user's request and generates a detailed avatar specification.
    """
    logger.info("Planning avatar creation from user request")

    llm = get_llm()

    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT),
        *state["messages"],
    ]

    response = await llm.ainvoke(messages)

    # Extract JSON spec from the response
    avatar_spec = _extract_avatar_spec(response.content)

    return {
        "messages": [response],
        "avatar_spec": avatar_spec,
        "current_phase": WorkflowPhase.MODELING.value,
        "phase_history": [WorkflowPhase.PLANNING.value],
    }


def _extract_avatar_spec(content: str) -> dict[str, Any]:
    """Extract avatar specification JSON from LLM response."""
    import json

    # Try to find JSON block in the response
    json_start = content.find("{")
    json_end = content.rfind("}") + 1

    if json_start != -1 and json_end > json_start:
        try:
            json_str = content[json_start:json_end]
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

    # If no valid JSON found, return a basic spec with the full description
    return {
        "description": content,
        "style": "humanoid",
        "height_cm": 160.0,
        "colors": {"skin": "#FFE0BD", "hair": "#3B2F2F", "eyes": "#4A90D9"},
        "features": [],
        "accessories": [],
        "clothing": [],
        "expressions": ["neutral", "happy", "sad", "angry", "surprised"],
        "visemes": True,
        "eye_tracking": True,
        "full_body_tracking": False,
        "performance_rank": "Medium",
    }
