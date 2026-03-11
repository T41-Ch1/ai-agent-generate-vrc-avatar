"""Main entry point for the VRC Avatar Agent."""

from __future__ import annotations

import asyncio
import logging
import sys

from langchain_core.messages import HumanMessage
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.prompt import Prompt
from rich.theme import Theme

from vrc_avatar_agent.config import get_config
from vrc_avatar_agent.graph import get_graph
from vrc_avatar_agent.state import WorkflowPhase

# Rich console for styled output
theme = Theme(
    {
        "info": "cyan",
        "warning": "yellow",
        "error": "red bold",
        "success": "green bold",
        "phase": "magenta bold",
    }
)
console = Console(theme=theme)


def setup_logging() -> None:
    """Configure logging with Rich handler."""
    config = get_config()
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


BANNER = r"""
╔══════════════════════════════════════════════════════════╗
║          VRChat Avatar Generator AI Agent                ║
║          Powered by LangGraph + Blender MCP + Unity MCP  ║
╚══════════════════════════════════════════════════════════╝
"""

PHASE_LABELS = {
    WorkflowPhase.PLANNING.value: "📋 計画中...",
    WorkflowPhase.MODELING.value: "🎨 Blenderでモデリング中...",
    WorkflowPhase.TEXTURING.value: "🖌️ テクスチャリング中...",
    WorkflowPhase.RIGGING.value: "🦴 リギング中...",
    WorkflowPhase.UNITY_SETUP.value: "⚙️ Unityセットアップ中...",
    WorkflowPhase.VRC_CONFIG.value: "🎮 VRChat設定中...",
    WorkflowPhase.VALIDATION.value: "✅ バリデーション中...",
    WorkflowPhase.EXPORT.value: "📦 エクスポート中...",
    WorkflowPhase.COMPLETED.value: "🎉 完了！",
    WorkflowPhase.ERROR.value: "❌ エラー",
}


async def run_agent(user_input: str) -> None:
    """Run the avatar creation agent with the given user input.

    Args:
        user_input: User's description of the desired avatar.
    """
    graph = get_graph()

    console.print(
        Panel(
            f"[info]入力内容:[/info] {user_input}",
            title="アバター作成リクエスト",
            border_style="cyan",
        )
    )

    # Initial state
    initial_state = {
        "messages": [HumanMessage(content=user_input)],
        "user_request": user_input,
    }

    # Stream the graph execution
    console.print("\n[phase]ワークフロー開始[/phase]\n")

    last_phase = ""
    async for event in graph.astream(initial_state, stream_mode="values"):
        current_phase = event.get("current_phase", "")
        if current_phase != last_phase and current_phase in PHASE_LABELS:
            console.print(f"  {PHASE_LABELS[current_phase]}")
            last_phase = current_phase

    # Get final state
    final_state = event

    # Display results
    if final_state.get("current_phase") == WorkflowPhase.COMPLETED.value:
        console.print("\n[success]━━━ アバター作成完了 ━━━[/success]\n")

        # Show last AI message as summary
        messages = final_state.get("messages", [])
        for msg in reversed(messages):
            if hasattr(msg, "content") and msg.content:
                console.print(
                    Panel(
                        msg.content,
                        title="作成サマリー",
                        border_style="green",
                    )
                )
                break

        # Show statistics
        blender_ops = final_state.get("blender_operations", [])
        unity_ops = final_state.get("unity_operations", [])
        console.print(f"\n[info]📊 統計:[/info]")
        console.print(f"  Blender操作数: {len(blender_ops)}")
        console.print(f"  Unity操作数: {len(unity_ops)}")

        errors = final_state.get("validation_errors", [])
        warnings = final_state.get("validation_warnings", [])
        if errors:
            console.print(f"  [error]エラー: {len(errors)}[/error]")
        if warnings:
            console.print(f"  [warning]警告: {len(warnings)}[/warning]")

    elif final_state.get("current_phase") == WorkflowPhase.ERROR.value:
        console.print("\n[error]━━━ アバター作成失敗 ━━━[/error]\n")
        error_msg = final_state.get("error_message", "不明なエラー")
        errors = final_state.get("validation_errors", [])
        console.print(f"[error]エラー: {error_msg}[/error]")
        for err in errors:
            console.print(f"  [error]- {err}[/error]")


async def interactive_mode() -> None:
    """Run the agent in interactive mode with a prompt loop."""
    console.print(BANNER, style="cyan")
    console.print(
        "[info]VRChatアバターの説明を入力してください。終了するには 'quit' と入力してください。[/info]\n"
    )

    while True:
        try:
            user_input = Prompt.ask("\n[bold cyan]アバターの説明[/bold cyan]")

            if user_input.lower() in ("quit", "exit", "q"):
                console.print("[info]終了します。[/info]")
                break

            if not user_input.strip():
                console.print("[warning]説明を入力してください。[/warning]")
                continue

            await run_agent(user_input)

        except KeyboardInterrupt:
            console.print("\n[info]中断されました。[/info]")
            break
        except Exception as e:
            console.print(f"\n[error]エラーが発生しました: {e}[/error]")
            logging.exception("Unexpected error")


def main() -> None:
    """Main entry point."""
    setup_logging()

    if len(sys.argv) > 1:
        # Direct input mode
        user_input = " ".join(sys.argv[1:])
        asyncio.run(run_agent(user_input))
    else:
        # Interactive mode
        asyncio.run(interactive_mode())


if __name__ == "__main__":
    main()
