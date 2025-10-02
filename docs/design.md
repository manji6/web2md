# Web2MD 設計メモ（ドラフト）

## 全体構成
```
web2md/
  __init__.py
  cli.py             # CLI エントリーポイント
  config.py          # 設定読み込みとマージ
  logging.py         # ログ設定ユーティリティ
  runner.py          # URL キュー処理とパイプライン制御
  models.py          # データクラス定義
  fetcher/
    __init__.py
    http.py          # HTTP フェッチとリトライ制御
  converter/
    __init__.py
    base.py          # 抽象コンバータ定義
    standard.py      # markdownify ベースの変換
    ai.py            # 生成 AI モードの実装
  postprocess/
    __init__.py
    toc.py           # 目次生成ロジック
    images.py        # 画像ダウンロードと参照差し替え
    html.py          # Markdown → HTML 変換
  output.py          # ファイル命名・保存制御
  utils/
    slug.py          # スラッグ化ユーティリティ
    hash.py          # ハッシュ生成
  prompts/
    default_prompt.md
```

モジュール間は依存方向を `cli -> config/logging/runner`、`runner -> fetcher/converter/postprocess/output` に限定し、コンバーター層は共通のインターフェース (`convert(html_doc: HtmlDocument) -> MarkdownResult`) を実装する。

## データモデル
`models.py` に共通データ構造を定義する。

```python
@dataclass
class AppConfig:
    cli: CliConfig
    ai: AiConfig
    api: ApiConfig
    network: NetworkConfig
    logging: LoggingConfig

@dataclass
class CliConfig:
    default_mode: str
    default_output_dir: Path
    enable_toc: bool
    images_mode: str
    log_to_stdout: bool
    log_file: Optional[Path]

@dataclass
class FetchTask:
    url: str
    referer: Optional[str] = None

@dataclass
class HtmlDocument:
    url: str
    title: Optional[str]
    fetched_at: datetime
    content: str
    inferred_encoding: Optional[str]

@dataclass
class MarkdownResult:
    markdown: str
    metadata: Dict[str, Any]
    token_usage: Optional[TokenUsage] = None

@dataclass
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: Optional[Decimal] = None
```

## 主要コンポーネント API

### ConfigLoader (`config.py`)
- `load(cli_args: Namespace) -> AppConfig`
  - カレントディレクトリ `settings.ini` と `--config` を読み込み。
  - INI を `ConfigParser` で取得後、`CliConfig` 等へマッピング。
  - CLI オプションで渡された値は構造体へ再マージ。

### LoggerFactory (`logging.py`)
- `setup_logging(config: AppConfig) -> logging.Logger`
  - stdout/file のハンドラを生成。
  - `--log` / `--log-file` の有無でレベルと出力先を切り替え。

### Runner (`runner.py`)
- `run(config: AppConfig, cli_args: Namespace) -> int`
  - `collect_tasks` で `--url` の値を解釈。ローカルファイルであれば行単位の URL リストとして読み込み、そうでなければ単一 URL として登録。
  - 各タスクについて `process_task` を呼び、終了コードを判定。
- `process_task(task: FetchTask, services: ServiceRegistry) -> TaskResult`
  - HTTP フェッチ → コンバータ選択 → ポストプロセス → 出力。

### HttpFetcher (`fetcher/http.py`)
- `fetch(url: str) -> HtmlDocument`
  - タイムアウト・リトライ実装。
  - Content-Type からエンコーディング推定。
  - 429/503 および `requests` の一時エラーに対して 1 秒バックオフのリトライ。

### Converter Interface (`converter/base.py`)
```python
class Converter(Protocol):
    mode: str
    def supports(self, mode: str) -> bool: ...
    def convert(self, html_doc: HtmlDocument, context: ConversionContext) -> MarkdownResult: ...
```
- `ConversionContext` には TOC 設定、画像モード、AI 設定などを保持。

### StandardConverter (`converter/standard.py`)
- `convert` で `markdownify` を呼び出し、追加のクリーンアップを実施。
- 画像タグ情報を `MarkdownResult.metadata["images"]` に格納。

### AiConverter (`converter/ai.py`)
- `prepare_prompt(html_doc, context) -> str`
  - BeautifulSoup 等で本文と見出しを抽出。
  - `PromptTemplate` に `{title}`, `{url}`, `{fetched_at}`, `{outline}`, `{body}` を埋め込む。
- `call_model(prompt: str, context) -> MarkdownResult`
  - トークンカウントを実行し、上限超過時は短縮。
  - API クライアントを呼び出し、応答を Markdown として返す。

### PostProcessor
- `toc.generate(markdown: str) -> str`
  - 正規表現または Markdown パーサで見出しを抽出。
  - 見出しがない場合は入力をそのまま返す。
- `images.handle(markdown: str, mode: str, doc: HtmlDocument, output_dir: Path) -> Tuple[str, List[DownloadedImage]]`
  - `download` 時は URL ハッシュでファイル名を生成し、既存ファイルがある場合はハッシュを利用して衝突回避。
- `html.render(markdown: str) -> str`
  - `markdown-it-py` などのレンダラを利用、カスタム拡張は最小限。

### OutputManager (`output.py`)
- `derive_markdown_path(url: str, output_dir: Path) -> Path`
  - ホスト＋パスをスラッグ化、重複時ハッシュサフィックス。
- `write_markdown(path: Path, markdown: str) -> None`
- `write_html(path: Path, html: str) -> None`
- 画像保存用 `write_image(path: Path, content: bytes) -> None`

## プロンプトテンプレート構造
- `prompts/default_prompt.md` を Jinja2 互換のテンプレートとして作成。
- プレースホルダ例: `{title}`, `{url}`, `{fetched_at}`, `{summary}`, `{outline}`, `{body}`。
- Mermaid 図生成の指示はテンプレート内のコメントとして記述し、生成可否の条件を明示。

## データフロー
1. CLI で `--url` に渡された値を判定し、単体 URL もしくは URL リストファイルから `FetchTask` を生成してキューを構築。
2. `ConfigLoader` が設定を読み込み、`LoggerFactory` がロガーを初期化。
3. キューから URL を取り出し `HttpFetcher` が HTML を取得。
4. 変換モードに応じて `StandardConverter` または `AiConverter` が Markdown を生成。
5. `PostProcessor` が目次/画像処理/HTML 変換を適用。
6. `OutputManager` がファイルを書き出し、結果をログに記録。

## 拡張性メモ
- コンバータ追加時は `converter.base.Converter` を実装し、`converter.registry` に登録することで CLI から選択可能に。
- プロンプトテンプレートは設定で切り替え可能にし、ホットリロードを想定する場合はファイル変更検知を導入。
- PostProcessor のステップはパイプライン化されており、設定で順番や有効/無効を制御できるようにする。
