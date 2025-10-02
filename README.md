# Web2MD

CLI ツールとして Web ページを Markdown へ保存し、必要に応じて HTML や画像アセットも取得します。標準変換モード（`markdownify` 使用）に加え、生成 AI モードでページ構造を理解した Markdown を生成することもできます。

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

開発時は `python -m pytest` でテストを実行できます。

## 使い方

```bash
web2md --url https://example.com --output-dir output
```

主なオプション:

- `--url` / `-u`: 変換対象 URL または URL を列挙したテキストファイル（1 行 1 URL）
- `--mode`: `standard`（デフォルト）または `ai`
- `--output-dir`: 出力ディレクトリ（未指定時は設定ファイルの `default_output_dir`）
- `--toc`: 目次を冒頭に追記
- `--images`: `ignore` / `download` / `link`
- `--output-html`: Markdown と同名の HTML を併せて保存
- `--relative-paths`: 処理完了時に表示する保存先パスを `output_dir` からの相対パスで表示
- `--log`, `--log-file`, `--quiet`: ログ出力制御

設定ファイル `settings.ini` をカレントディレクトリに置くか、`--config` で明示指定すると CLI オプションより先に読み込まれます。

## settings.ini の例

`docs/settings.sample.ini` を参照してください。主なセクション:

- `[cli]`: デフォルトモード、出力先、TOC/画像設定など
- `[ai]`: モデル名、プロンプトテンプレート、トークン上限、トークン単価（`prompt_token_rate`/`completion_token_rate`）
- `[api]`: プロバイダ、API キー（`WEB2MD_API_KEY` 環境変数で上書き可能）、エンドポイント
- `[network]`: HTTP タイムアウトとリトライ
- `[logging]`: ログレベル

## 生成 AI モード

AI モードを利用するには:

1. `[api]` セクションで `api_key`（または環境変数 `WEB2MD_API_KEY`）を設定
2. `[ai]` に `model` や `prompt_template` を記述
3. トークン単価を設定すれば `prompt_token_rate` / `completion_token_rate` に基づいて概算コストが記録されます

実行時に API キーが設定されていない場合は CLI がエラーを表示して終了します。レスポンスの `usage` 情報からトークン数を集計し、`web2md.ai` ロガーにログが残ります。

## エラー処理

- URL リストファイルが空、または 429/503 エラーが指定回数を超えて続く場合は終了コード 1 で終了します。
- 生成 AI モードで API 呼び出しに失敗した場合もエラーを標準エラー出力へ表示します。

## ライセンス

暫定。プロジェクト整備後に追記予定です。
