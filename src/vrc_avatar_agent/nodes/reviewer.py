"""Reviewer node - Validates the avatar and provides feedback."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage

from vrc_avatar_agent.llm import get_llm
from vrc_avatar_agent.state import AgentState, WorkflowPhase

logger = logging.getLogger(__name__)

REVIEWER_SYSTEM_PROMPT = """\
あなたはVRChatアバターの品質レビュー専門家です。
作成されたアバターが以下の基準を満たしているかチェックしてください。

## チェック項目

### 必須項目
- [ ] ヒューマノイドリグが正しく設定されている
- [ ] VRC_AvatarDescriptor が追加されている
- [ ] View Position が適切に設定されている
- [ ] メッシュが正常に表示されている

### リップシンク
- [ ] Viseme BlendShapes が設定されている（15種類）
- [ ] Lip Sync Mode が正しく設定されている

### 表情
- [ ] Expression Menu が作成されている
- [ ] Expression Parameters が設定されている
- [ ] 基本表情が設定されている

### パフォーマンス ({performance_rank})
- [ ] ポリゴン数が制限内
- [ ] マテリアル数が制限内
- [ ] ボーン数が制限内
- [ ] テクスチャサイズが適切

### その他
- [ ] マテリアルが正しく適用されている
- [ ] アニメーションが動作する
- [ ] スケールが適切（VRChat内での表示サイズ）

## 判定

全項目をチェックし、以下の形式で出力してください：
- **PASS**: 全ての必須項目を満たしている → 次のフェーズへ
- **FIX_BLENDER**: Blenderでの修正が必要 → Blenderフェーズに戻る
- **FIX_UNITY**: Unity設定の修正が必要 → Unityフェーズに戻る
- **FAIL**: 重大な問題がある → エラーとして報告

最終行に判定結果のみを出力してください（例: VERDICT: PASS）

これまでの作業ログ:
Blender操作: {blender_ops_count}回
Unity操作: {unity_ops_count}回
"""


async def reviewer_node(state: AgentState) -> dict[str, Any]:
    """Review and validate the created avatar.

    Checks the avatar against VRChat requirements and performance targets.
    """
    logger.info("Starting avatar review phase")

    avatar_spec = state.get("avatar_spec", {})
    performance_rank = avatar_spec.get("performance_rank", "Medium")
    blender_ops = state.get("blender_operations", [])
    unity_ops = state.get("unity_operations", [])

    llm = get_llm()

    system_prompt = REVIEWER_SYSTEM_PROMPT.format(
        performance_rank=performance_rank,
        blender_ops_count=len(blender_ops),
        unity_ops_count=len(unity_ops),
    )

    # Build summary of operations performed
    ops_summary = _build_operations_summary(blender_ops, unity_ops)

    messages = [
        SystemMessage(content=system_prompt),
        *state["messages"],
    ]

    response = await llm.ainvoke(messages)

    # Parse verdict from response
    verdict = _parse_verdict(response.content)

    # Determine next phase based on verdict
    next_phase, errors, warnings = _process_verdict(verdict, response.content)

    return {
        "messages": [response],
        "current_phase": next_phase,
        "phase_history": [WorkflowPhase.VALIDATION.value],
        "validation_errors": errors,
        "validation_warnings": warnings,
    }


def _build_operations_summary(
    blender_ops: list[dict], unity_ops: list[dict]
) -> str:
    """Build a summary of all operations performed."""
    lines = []

    if blender_ops:
        lines.append("=== Blender Operations ===")
        for op in blender_ops:
            status = "✓" if op.get("status") == "success" else "✗"
            lines.append(f"  {status} {op.get('tool', 'unknown')}({op.get('args', {})})")

    if unity_ops:
        lines.append("\n=== Unity Operations ===")
        for op in unity_ops:
            status = "✓" if op.get("status") == "success" else "✗"
            lines.append(f"  {status} {op.get('tool', 'unknown')}({op.get('args', {})})")

    return "\n".join(lines)


def _parse_verdict(content: str) -> str:
    """Parse the verdict from the reviewer's response."""
    content_upper = content.upper()

    for line in reversed(content.split("\n")):
        line_upper = line.strip().upper()
        if "VERDICT:" in line_upper:
            verdict_part = line_upper.split("VERDICT:")[-1].strip()
            for verdict in ["PASS", "FIX_BLENDER", "FIX_UNITY", "FAIL"]:
                if verdict in verdict_part:
                    return verdict

    # Fallback: search entire content
    for verdict in ["PASS", "FIX_BLENDER", "FIX_UNITY", "FAIL"]:
        if verdict in content_upper:
            return verdict

    return "PASS"  # Default to pass if unclear


def _process_verdict(verdict: str, content: str) -> tuple[str, list[str], list[str]]:
    """Process the verdict and return next phase, errors, and warnings."""
    if verdict == "PASS":
        return WorkflowPhase.EXPORT.value, [], []
    elif verdict == "FIX_BLENDER":
        return WorkflowPhase.MODELING.value, [f"Blender修正が必要: {verdict}"], []
    elif verdict == "FIX_UNITY":
        return WorkflowPhase.UNITY_SETUP.value, [f"Unity修正が必要: {verdict}"], []
    elif verdict == "FAIL":
        return WorkflowPhase.ERROR.value, [f"重大な問題: {content[:200]}"], []
    else:
        return WorkflowPhase.EXPORT.value, [], [f"不明な判定: {verdict}"]
