# Web2MD

[English README](#english-readme)

Web2MD は Web ページを Markdown 形式でアーカイブし、必要に応じて HTML や画像アセットをローカルに保存する CLI ツールです。通常の HTML→Markdown 変換（`markdownify`）に加えて、生成 AI を使ってページ構造を理解した Markdown を生成するモードも備えています。

## 主な機能
- 単一 URL または URL リスト（1 行 1 URL のテキストファイル）からの一括変換
- HTML→Markdown 標準モードと、生成 AI モードの切り替え
- 画像の取り扱いを `ignore` / `download` / `link` から選択
- Markdown 出力に目次（TOC）を付与するオプション
- Markdown から完全な HTML 文書（`<!DOCTYPE html>`〜`</html>`）を生成
- AI モード時のトークン使用量と推定コストのサマリ表示

## 動作要件
- Python 3.11 以上
- ネットワークアクセス（外部サイトの変換や生成 AI モードを利用する場合）

## インストール手順
1. 仮想環境を作成してアクティブ化します。
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
2. 通常インストールします。
   ```bash
   pip install .
   ```
   これで `web2md` コマンド（または `python -m web2md.cli`）が利用できます。

> **開発者向けメモ**: コード変更をすぐ反映したい場合は `pip install -e .` で editable インストールにすると便利です。

## 設定ファイル
`settings.ini`（INI 形式）で各種オプションを管理します。`docs/settings.sample.ini` をコピーして必要事項を編集してください。

```bash
cp docs/settings.sample.ini SETTINGS.ini
```

主な項目:
- `[cli]` : デフォルトモード、出力ディレクトリ、TOC・画像設定、ログ設定
- `[ai]`  : モデル名、プロンプトテンプレートパス、最大トークン数、トークン単価（推定コスト計算に使用）
- `[api]` : API プロバイダ名、`api_base`、`api_key`
  - OpenRouter を使う場合は `api_base = https://openrouter.ai/api/v1` 等に変更可能
  - API キーは `WEB2MD_API_KEY` 環境変数でも設定可能
- `[network]` : HTTP タイムアウトやリトライ回数
- `[logging]` : 標準出力・ファイル出力のログレベル

## 使い方
### 基本例
```bash
web2md --url https://example.com --output-dir output
```

主な CLI オプション:
- `--mode {standard,ai}` : 変換モードの指定（未指定時は設定ファイルの `default_mode`）
- `--toc` / `--images {ignore,download,link}` / `--output-html`
- `--relative-paths` : 結果サマリに表示する保存先のパスを `output_dir` 基準の相対パスにする
- `--log` / `--log-file` / `--quiet` : ログ出力制御
- `--config` : 独自の設定ファイルを指定

**注意**: CLI の URL 指定で単一 URL を渡した場合はそのページを変換、ファイルパスを渡すと 1 行 1 URL のリストとして処理します。

### HTML 出力
`--output-html` を指定すると Markdown と同名の HTML ファイルも生成されます。生成される HTML には以下のメタ情報が含まれます。
- ページタイトル（変換結果のメタデータや元の HTML から取得）
- 元ページ URL (`<meta name="source-url">`)
- 取得日時 (`<meta name="fetched-at">`)
- 任意の追加メタデータ（変換結果で `metadata` に含まれる項目）

### AI モード
AI モードを利用するには、設定ファイルで以下を設定してください。
- `[ai] model` : 利用したいモデル名（例: `gpt-5-large`, `openrouter/whatever`）
- `[api] api_key` : 生成 AI サービスの API キー
- `[api] api_base` : エンドポイント（例: OpenRouter なら `https://openrouter.ai/api/v1`）

実行例:
```bash
web2md --mode ai --url https://example.com
```

実行後、トークン使用量と推定コスト（`prompt_token_rate` / `completion_token_rate` に基づく）がサマリとして表示されます。

## 開発向け情報
### テスト
```bash
python -m pytest
```

### コードスタイル
必要に応じて `ruff` などを導入すると便利です。`pyproject.toml` に開発依存として定義済みです。

### プロジェクト構成
```
web2md/
├── cli.py              # CLI エントリポイント
├── config.py           # 設定読み込み
├── runner.py           # 実行フロー
├── ai_client.py        # 生成 AI API 呼び出し
├── postprocess/        # TOC・画像・HTML 出力など
├── converter/          # standard / ai コンバーター
└── ...
```

## ユースケースと制限
- 外部サイトを変換するにはネットワークアクセスが必要です。環境によっては DNS 解決や HTTPS 通信がブロックされることがあります。
- 生成 AI モードではページ本文をそのままプロンプトに渡しているため、ページが長い場合は応答に時間がかかることがあります。必要に応じてプロンプトテンプレートを調整してください。
- API キーなどの機密情報は公開リポジトリにコミットしないようご注意ください。

## ライセンス
MITライセンスとなります。

## 貢献
Issue や Pull Request によるフィードバックを歓迎します。バグ報告の際は再現手順とログを添えていただけると助かります。

# English README

Web2MD is a CLI tool that archives web pages as Markdown and optionally stores HTML output and image assets locally. In addition to the standard HTML→Markdown conversion (powered by `markdownify`), it offers an AI-assisted mode that leverages generative AI to produce Markdown that reflects page structure and content.

## Key Features
- Convert a single URL or a list of URLs (plain text with one URL per line)
- Switch between standard conversion and AI-assisted markdown generation
- Control how images are handled (`ignore`, `download`, or `link`)
- Optionally insert a table of contents (TOC) into the generated Markdown
- Generate full HTML documents (with `<!DOCTYPE html>`, metadata, and page titles) from Markdown
- Summaries include token usage and estimated cost for AI mode

## Requirements
- Python 3.11+
- Network access if you want to fetch external sites or invoke AI services

## Installation
```bash
python -m venv .venv
source .venv/bin/activate
pip install .
```
This installs the package normally so that the `web2md` CLI (or `python -m web2md.cli`) can be used.

> **For contributors**: use `pip install -e .` for an editable install when you want immediate reflection of code changes.

## Configuration
Use `settings.ini` to configure CLI defaults, AI options, API credentials, network behavior, and logging. You can start from `docs/settings.sample.ini`:
```bash
cp docs/settings.sample.ini settings.ini
```

Key sections:
- `[cli]`: default mode, output directory, TOC/image defaults, logging preferences
- `[ai]`: model name, prompt template path, token limits, optional token rates for cost estimation
- `[api]`: API provider, base URL, API key (can be overridden via `WEB2MD_API_KEY`)
- `[network]`: HTTP timeout and retry behavior
- `[logging]`: log levels for stdout and file output

## Usage
```bash
web2md --url https://example.com --output-dir output
```

Important options:
- `--mode {standard,ai}` to select the conversion mode
- `--toc`, `--images {ignore,download,link}`, `--output-html`
- `--relative-paths` to print output paths relative to `output_dir`
- `--log`, `--log-file`, `--quiet`
- `--config` to use an alternate configuration file

Passing a file path to `--url` treats the file as a URL list (one per line).

### HTML Output
When `--output-html` is used, complete HTML documents are generated alongside Markdown. The HTML `<head>` contains metadata such as the original URL, fetch timestamp, and any additional metadata recorded in the conversion result.

### AI Mode
To enable AI mode, configure `[ai] model`, `[api] api_key`, and `[api] api_base` in `settings.ini`. Example invocation:

```bash
web2md --mode ai --url https://example.com
```

After completion, the CLI prints token usage and estimated cost based on the configured token rates.

## Development Notes
- Run tests with `python -m pytest`
- Use an editable install (`pip install -e .`) when developing
- Project layout:
  ```
  web2md/
  ├── cli.py            # CLI entry point
  ├── config.py         # settings loader
  ├── runner.py         # pipeline controller
  ├── ai_client.py      # AI API client
  ├── postprocess/      # TOC, images, HTML generation
  ├── converter/        # standard / AI converters
  └── ...
  ```

## Limitations
- External network access is required to fetch web pages or use remote AI APIs.
- AI mode sends entire page text in the prompt; large pages may take longer. Adjust prompt templates as needed.
- Keep API keys and secrets out of public repositories.

## License
TBD. Please set one before publishing.

## Contributing
Issues and pull requests are welcome. Include reproduction steps and logs when reporting problems.
