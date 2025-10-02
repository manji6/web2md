# CLI オプション仕様ドラフト

| オプション | ショート | 引数 | デフォルト | 説明 |
| --- | --- | --- | --- | --- |
| `--url` | `-u` | URL またはファイルパス | 必須 | 単体の URL を直接処理するか、テキストファイルパスを指定して 1 行 1 URL の一括処理を行う。 |
| `--mode` | `-m` | `standard` / `ai` | `settings.ini` の `default_mode` または `standard` | 変換モードを指定。 |
| `--output-dir` | `-o` | ディレクトリ | `settings.ini` の `default_output_dir` または `./output` | 出力先のルートディレクトリ。存在しない場合は作成。 |
| `--toc` | `-t` | なし | `false` | 目次生成を有効にするフラグ。指定時のみ ON。 |
| `--images` | `-I` | `ignore` / `download` / `link` | `settings.ini` の `images_mode` または `download` | 画像扱いを選択。 |
| `--output-html` | `-H` | なし | `false` | 指定時のみ Markdown と併せて HTML ファイルも出力。 |
| `--config` | `-c` | 設定ファイル | `./settings.ini` | 使用する設定ファイルを明示。 |
| `--log` | なし | なし | `settings.ini` の `log_to_stdout` または `false` | 詳細ログを標準出力に出力。 |
| `--log-file` | なし | ファイルパス | `settings.ini` の `log_file` (空の場合は未出力) | 詳細ログをファイルに書き込む。 |
| `--quiet` | `-q` | なし | `false` | 進捗表示を抑制し、必要最小限の出力にする。 |
| `--version` | なし | なし | なし | バージョン情報を表示。 |
| `--help` | `-h` | なし | なし | ヘルプを表示。 |

## 備考
- CLI と設定ファイルの優先順位: コマンドライン指定が設定値を上書き。
- `--url` に与えられた値がローカルファイルとして存在する場合は一括処理とみなし、存在しない場合は URL として扱う。ファイル内は UTF-8 を想定し、空行やコメント行（`#` 先頭）はスキップする。
- プロンプトテンプレートは `settings.ini` で指定し、CLI からの上書き機能は提供しない。
