# VRChat Avatar Generator AI Agent

LangGraph を使用した AI エージェントで、Blender MCP と Unity MCP を活用して VRChat 用アバターを自動生成します。

## アーキテクチャ

```
ユーザー入力 → Planner → Blender Modeling → Unity Setup → Validation → Export
                              ↑                  ↑            │
                              └──── FIX_BLENDER ─┘            │
                                                 └─ FIX_UNITY ┘
```

### ワークフローノード

| ノード               | 説明                                                                             |
| -------------------- | -------------------------------------------------------------------------------- |
| **Planner**          | ユーザーの要望を分析し、アバター仕様書を生成                                     |
| **Blender Modeling** | Blender MCP を通じて 3D モデルを作成（メッシュ、マテリアル、リグ、シェイプキー） |
| **Unity Setup**      | Unity MCP を通じて VRChat SDK コンポーネントを設定                               |
| **Reviewer**         | アバターを VRChat の要件に照らして検証し、必要に応じて修正ループを実行           |
| **Exporter**         | 最終エクスポートとサマリー生成                                                   |

## 必要環境

- Python 3.11+
- [Blender](https://www.blender.org/) + [Blender MCP Server](https://github.com/anthropics/blender-mcp)
- [Unity](https://unity.com/) 2022.3 LTS + [VRChat Creator Companion (VCC)](https://vcc.docs.vrchat.com/)
- [Unity MCP Server](https://github.com/anthropics/unity-mcp)
- OpenAI or Anthropic API キー

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/your-repo/ai-agent-generate-vrc-avatar.git
cd ai-agent-generate-vrc-avatar
```

### 2. Python 環境の構築

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

pip install -e .
```

### 3. 環境変数の設定

```bash
cp .env.example .env
# .env を編集して API キーを設定
```

### 4. Blender MCP Server の起動

Blender を起動し、Blender MCP アドオンを有効化してサーバーを起動してください。
デフォルトでは `http://localhost:8400` でリッスンします。

### 5. Unity プロジェクトの準備

1. VRChat Creator Companion で Unity プロジェクトを作成
2. VRChat SDK (Avatars) をインポート
3. Unity MCP Server をセットアップして接続

## 使用方法

### インタラクティブモード

```bash
vrc-avatar-agent
```

プロンプトが表示されたら、作りたいアバターの説明を入力してください：

```
アバターの説明: アニメ風の女の子キャラ。青い長い髪、赤い目、メイド服を着ている。猫耳と尻尾付き。
```

### コマンドライン引数

```bash
vrc-avatar-agent "ロボット風のアバター。金属的なボディ、LEDの目、翼付き"
```

### Python から直接実行

```python
import asyncio
from vrc_avatar_agent.main import run_agent

asyncio.run(run_agent("黒髪ショートのクールなキャラクター"))
```

## プロジェクト構造

```
src/vrc_avatar_agent/
├── __init__.py           # パッケージ初期化
├── main.py               # エントリーポイント（CLI/インタラクティブ）
├── config.py             # 設定管理
├── llm.py                # LLM プロバイダーファクトリ
├── state.py              # LangGraph 状態定義
├── graph.py              # LangGraph ワークフロー定義
├── nodes/                # グラフノード
│   ├── planner.py        # アバター仕様計画
│   ├── blender.py        # Blender モデリング
│   ├── unity.py          # Unity/VRChat セットアップ
│   ├── reviewer.py       # バリデーション
│   └── exporter.py       # エクスポート
└── tools/                # MCP ツールラッパー
    ├── blender_tools.py  # Blender MCP ツール
    └── unity_tools.py    # Unity MCP ツール
```

## VRChat パフォーマンスランク

| ランク    | ポリゴン数 | マテリアル数 | ボーン数 |
| --------- | ---------- | ------------ | -------- |
| Excellent | ≤ 32,000   | ≤ 4          | ≤ 75     |
| Good      | ≤ 70,000   | ≤ 8          | ≤ 150    |
| Medium    | ≤ 70,000   | ≤ 8          | ≤ 256    |

## ライセンス

MIT
