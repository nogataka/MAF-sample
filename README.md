# MAF Coding Agent

Microsoft Agent Framework (MAF) を使って [TypeScript 製サンプル](https://github.com/nogataka/coding-agent-sample)と同等の機能を実現した、Python 製のコーディングエージェント CLI です。OpenAI / Azure OpenAI / Anthropic の各モデルを切り替えられ、ファイル操作・シェル実行・TODO 管理など開発支援に必要なツールを備えています。

## 主な特徴

- **マルチプロバイダー対応**: OpenAI、Azure OpenAI、Anthropic を同一 CLI から利用可能
- **ツール群の完備**: ファイル閲覧・編集、検索、シェル実行、TODO 管理を AIFunction として提供
- **安全性と再現性**: 危険コマンドの拒否、出力上限、会話履歴のリセット機構
- **豊富な実行モード**: インタラクティブチャット、ワンショット実行、モデル一覧表示、設定ウィザード
- **環境変数と設定ファイル**: `.env` と `~/.maf-coding-agent/config.json` の両方に対応

## セットアップ手順

```bash
# プロジェクトに移動
cd MAF-sample

# 推奨: 仮想環境を作成
python -m venv .venv
source .venv/bin/activate  # Windows は .venv\Scripts\activate

# 依存パッケージをインストール
pip install --upgrade pip
pip install -e .
```

> `agent-framework` はプレリリース段階です。PyPI から取得する際は `--pre` オプションの利用を推奨します。

### 環境変数の設定

`.env.example` をコピーし、利用するプロバイダーの値を設定してください。

```bash
cp .env.example .env
```

| 目的 | 変数例 |
| --- | --- |
| OpenAI | `OPENAI_API_KEY`, `OPENAI_TEMPERATURE` |
| Anthropic | `ANTHROPIC_API_KEY`, `ANTHROPIC_TEMPERATURE` |
| Azure OpenAI | `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_TEMPERATURE` |

`.env` に記載された値は起動時にロードされ、プロセス環境変数として利用されます。続いて `~/.maf-coding-agent/config.json` に保存された値（`maf-coding-agent config` で設定）が存在すれば不足分を補います。どちらも未設定の場合はプロバイダーのデフォルトを使用します。

## 使い方

### 設定ウィザード

```bash
maf-coding-agent config
```

プロバイダーごとの API キー、エンドポイント、デフォルトモデルを対話的に登録します。設定は `~/.maf-coding-agent/config.json` に保存され、`.env` の値より優先して環境変数に反映されます（既存環境変数がある場合は上書きしません）。
また、温度 (temperature) を任意で指定でき、CLI オプションを省略した場合の既定値として利用されます。

### チャットモード（対話）

```bash
maf-coding-agent chat
maf-coding-agent chat --provider anthropic --model claude-3-5-sonnet-20241022
maf-coding-agent chat --provider azure --model my-gpt4o-deployment --temperature 0.2
```

- `/reset` で会話履歴をリセット
- `/exit`、`exit`、`:q` または `Ctrl+C` で終了

### ワンショット実行

```bash
maf-coding-agent run "src ディレクトリの TypeScript ファイルを列挙して" --provider openai
```

単一リクエストを送信し、応答を標準出力に表示します。

### モデル一覧表示

```bash
maf-coding-agent models --provider azure
```

各プロバイダーで利用可能なモデルを表示し、デフォルトには `(default)` を付与します。

## 提供ツール

| ツール名 | 説明 | ソース |
| --- | --- | --- |
| `list_files(directory, recursive=False)` | ディレクトリの内容を一覧表示 | `coding_agent/tools/file.py:18` |
| `read_file(file_path)` | ファイル内容を読み込み（20万文字で打ち切り） | `coding_agent/tools/file.py:52` |
| `write_file(file_path, content)` | テキストを書き込み、親ディレクトリが無ければ作成 | `coding_agent/tools/file.py:68` |
| `search_files(directory, pattern)` | Glob パターンでファイル検索 | `coding_agent/tools/file.py:81` |
| `execute_command(command, working_directory=None, timeout_seconds=30)` | 危険コマンドを拒否しつつシェル実行 | `coding_agent/tools/command.py:38` |
| `manage_todos(action, task=None, todo_id=None)` | `.coding-agent-todos.json` を用いた TODO 管理 | `coding_agent/tools/todo.py:78` |

### ツール呼び出しログ

`ToolLoggingMiddleware` が各ツールの入力・出力を `rich` で見やすく表示します。 (`coding_agent/middleware.py:12`)

## ディレクトリ構成

```
maf-coding-agent/
├── coding_agent/
│   ├── agent.py            # ChatAgent ランタイム生成
│   ├── cli.py              # Typer 製 CLI エントリポイント
│   ├── config.py           # Pydantic ベースの設定管理
│   ├── middleware.py       # ツール実行ログのミドルウェア
│   ├── providers/
│   │   ├── anthropic.py    # Anthropic 用 ChatClient 実装
│   │   ├── azure.py        # Azure OpenAI ラッパー
│   │   ├── base.py         # プロバイダー抽象
│   │   └── openai.py       # OpenAI 用実装
│   ├── tools/              # ファイル/コマンド/TODO ツール
│   └── utils/env.py        # .env ローディングと環境変数注入
├── pyproject.toml
├── README.md
└── .env.example
```

## 追加ドキュメント

- [初心者向けユーザーガイド](docs/USER_GUIDE.md)

## 動作確認

```bash
python -m compileall coding_agent
```

上記コマンドで構文チェックを行っています。必要に応じて `pytest` などを追加して検証してください。

## ライセンス

MIT License
