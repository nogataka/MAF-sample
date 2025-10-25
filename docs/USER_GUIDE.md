# MAF Coding Agent ユーザーガイド（初心者向け）

このガイドは、はじめて MAF Coding Agent を触る方向けに、セットアップから基本操作までを段階的に説明します。Linux / macOS / Windows いずれの環境でも利用可能です。

---

## 1. 事前準備

| 項目 | 推奨バージョン | 確認コマンド例 |
| --- | --- | --- |
| Python | 3.10 以上 | `python --version` |
| pip | 最新 | `python -m pip --version` |
| Git (任意) | 最新 | `git --version` |

> Windows の場合は [Python公式](https://www.python.org/downloads/) から 3.10 以上をインストールし、「Add python.exe to PATH」にチェックを入れてください。

---

## 2. プロジェクトの取得

### 2.1 リポジトリを入手

```bash
git clone https://github.com/nogataka/MAF-sample.git
cd MAF-sample
```

Git が使えない場合は、GitHub から ZIP をダウンロードし、任意のフォルダに展開してください。

### 2.2 仮想環境の作成（推奨）

```bash
python -m venv .venv
source .venv/bin/activate      # Windows の場合: .venv\Scripts\activate
python -m pip install --upgrade pip
```

---

## 3. 依存関係のインストール

```bash
pip install -e .   # カレントディレクトリにある pyproject.toml を利用
```

> インストールに失敗した場合は `pip install agent-framework --pre` を先に実行すると解決することがあります。

---

## 4. API キーと環境変数

### 4.1 `.env` ファイルを作成

```bash
cp .env.example .env
```

`.env` を開き、利用するクラウドプロバイダーの値を入力します。

- OpenAI: `OPENAI_API_KEY`, `OPENAI_TEMPERATURE`
- Anthropic: `ANTHROPIC_API_KEY`, `ANTHROPIC_TEMPERATURE`
- Azure OpenAI: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_TEMPERATURE`

> まだキーを持っていない場合は、各サービスの管理ポータルで発行してください。Azure OpenAI は Azure ポータルの「OpenAI Studio」または Azure OpenAI リソースから管理します。

### 4.2 CLI から設定を保存（任意）

```bash
maf-coding-agent config
```

対話形式で API キーやデフォルトモデルを登録できます。設定は `~/.maf-coding-agent/config.json` に保存され、`.env` の不足分を補う形で読み込まれます。
同じ画面で温度 (temperature) も入力でき、各プロバイダーの既定値として利用されます（空欄ならモデル既定値を使用）。

---

## 5. はじめての実行

### 5.1 インタラクティブモード

```bash
maf-coding-agent chat
```

- `/reset` : 会話履歴を消去
- `/exit` または `Ctrl+C` : 終了

### 5.2 ワンショット実行

```bash
maf-coding-agent run "README.md を要約して"
```

オプションで `--provider` や `--model` を指定できます。

### 5.3 モデル一覧

```bash
maf-coding-agent models --provider azure
```

指定したプロバイダーで利用可能なモデル／デプロイ名が表示されます。

---

## 6. よく使うツール

| ツール | 目的 | 例 |
| --- | --- | --- |
| `list_files` | フォルダ内のファイル一覧 | 「`src` ディレクトリの内容を見せて」 |
| `read_file` | ファイルの内容表示 | 「`README.md` を確認して」 |
| `write_file` | ファイルの更新 | 「`notes.md` にメモを追記して」 |
| `search_files` | ファイル検索 | 「`*.py` を検索して」 |
| `execute_command` | 安全な範囲のシェル実行 | 「`ls -la` を実行して」 |
| `manage_todos` | TODO リスト操作 | 「TODO に『テストを書く』を追加して」 |

各ツールの実行内容はコンソールに色付きで表示されるため、初心者でも流れを追いやすくなっています。

---

## 7. トラブルシューティング

| 症状 | 対処法 |
| --- | --- |
| `maf-coding-agent` コマンドが見つからない | 仮想環境が有効か確認し、`pip install -e .` を再実行 |
| API キーが認識されない | `.env` に値があるか、`maf-coding-agent config` で保存したか確認。`echo $OPENAI_API_KEY` などで環境変数を確認 |
| Azure 接続時にエラー | エンドポイント URL、デプロイ名、API バージョンの綴りを確認。必要に応じて `azure-identity` をインストール |
| ツール実行で権限エラー | 実行しようとしているパスにアクセス権があるか確認し、必要なら `sudo` ではなく適切なパーミッション設定を行う |

---

## 8. 次のステップ

1. テストを自動化したい場合は `pytest` を導入し、ツールの振る舞いを検証
2. `docs/` 以下にチーム向けガイドラインやサンプルプロンプトを追加
3. Azure AD 認証で利用する場合は `azure-identity` の資格情報を整備

困ったときは `maf-coding-agent config` を再実行して設定を見直すか、`--help` オプションでコマンドの説明を確認してください。
