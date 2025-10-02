"""Main execution pipeline controller."""

from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path
from typing import List, Optional, Tuple

from jinja2 import Template

from .ai_client import AiClient, CostEstimator
from .config import AppSettings
from .converter import ai as ai_converter
from .converter import standard as standard_converter
from .fetcher import http as http_fetcher
from .models import FetchTask, HtmlDocument, MarkdownResult, RuntimeOptions
from .output import derive_html_path, derive_markdown_path, write_text
from .postprocess import html as html_renderer
from .postprocess import images as image_processor
from .postprocess import toc as toc_builder

AiResources = Tuple[Template, AiClient]

logger = logging.getLogger("web2md.runner")


class TaskCollectionError(RuntimeError):
    """Raised when no tasks can be collected from the provided source."""


class ProcessingError(RuntimeError):
    """Raised when one or more tasks fail during processing."""


def run(
    app_settings: AppSettings,
    runtime_options: RuntimeOptions,
    url_source: str,
) -> int:
    """Collect tasks and orchestrate conversion pipeline."""

    tasks = collect_tasks(url_source)
    runtime_options.output_dir.mkdir(parents=True, exist_ok=True)

    total = len(tasks)
    logger.info("処理対象: %d 件", total)

    ai_resources: Optional[AiResources] = None
    if runtime_options.mode == "ai":
        template = ai_converter.load_prompt_template(app_settings.ai.prompt_template)
        estimator = None
        if (
            app_settings.ai.prompt_token_rate is not None
            and app_settings.ai.completion_token_rate is not None
        ):
            estimator = CostEstimator(
                app_settings.ai.prompt_token_rate,
                app_settings.ai.completion_token_rate,
            )
        client = AiClient(app_settings.api, app_settings.ai, estimator=estimator)
        ai_resources = (template, client)

    successes = 0
    failures: List[Tuple[str, Exception]] = []
    total_prompt_tokens = 0
    total_completion_tokens = 0
    estimated_cost_total: Optional[Decimal] = None
    output_paths: List[Path] = []

    for task in tasks:
        logger.info("開始: %s", task.url)
        try:
            html_doc = _fetch(task, app_settings)
            logger.debug("フェッチ完了: %s", task.url)

            markdown_result = _convert(html_doc, runtime_options, app_settings, ai_resources)
            logger.debug("Markdown 変換完了: %s", task.url)

            markdown_text, html_text = _postprocess(
                markdown_result,
                html_doc,
                runtime_options,
                app_settings,
            )
            logger.debug("ポストプロセス完了: %s", task.url)
            output_path = _write_outputs(markdown_text, html_text, html_doc, runtime_options)
            if markdown_result.token_usage:
                total_prompt_tokens += markdown_result.token_usage.prompt_tokens
                total_completion_tokens += markdown_result.token_usage.completion_tokens
                if markdown_result.token_usage.estimated_cost is not None:
                    if estimated_cost_total is None:
                        estimated_cost_total = Decimal("0")
                    estimated_cost_total += markdown_result.token_usage.estimated_cost
            output_paths.append(output_path)
        except Exception as exc:
            logger.error("失敗: %s (%s)", task.url, exc)
            failures.append((task.url, exc))
            continue

        logger.info("完了: %s -> %s", task.url, output_path)
        successes += 1

    summary = f"処理結果: 成功 {successes} 件 / 失敗 {len(failures)} 件 / 総計 {total} 件"
    print(summary)
    logger.info(summary)

    if successes and (total_prompt_tokens or total_completion_tokens):
        if estimated_cost_total is not None:
            token_summary = (
                "トークン使用量: prompt %d / completion %d / 推定コスト $%s"
                % (
                    total_prompt_tokens,
                    total_completion_tokens,
                    estimated_cost_total.quantize(Decimal("0.0001")),
                )
            )
        else:
            token_summary = (
                "トークン使用量: prompt %d / completion %d"
                % (total_prompt_tokens, total_completion_tokens)
            )
        print(token_summary)
        logger.info(token_summary)

    if failures:
        failed_urls = ", ".join(url for url, _ in failures)
        raise ProcessingError(f"失敗したURL: {failed_urls}")

    if output_paths:
        base = runtime_options.output_dir
        lines = ["保存先:"]
        for path in output_paths:
            if runtime_options.relative_paths:
                try:
                    display = path.relative_to(base)
                except ValueError:
                    display = path
            else:
                display = path
            lines.append(f"- {display}")
        dest_summary = "\n".join(lines)
        print(dest_summary)
        logger.info(dest_summary.replace("\n", " | "))

    return successes


def _fetch(task: FetchTask, app_settings: AppSettings) -> HtmlDocument:
    logger.debug("HTTP フェッチ開始: %s", task.url)
    return http_fetcher.fetch(task.url, app_settings.network)


def _convert(
    html_doc: HtmlDocument,
    runtime_options: RuntimeOptions,
    app_settings: AppSettings,
    ai_resources: Optional[AiResources],
) -> MarkdownResult:
    if runtime_options.mode == "standard":
        return standard_converter.convert(html_doc)
    if runtime_options.mode == "ai":
        if ai_resources is None:
            raise RuntimeError("AI resources not initialized")
        template, client = ai_resources
        logger.debug("AI 変換開始: %s", html_doc.url)
        return ai_converter.convert_with_ai(html_doc, app_settings.ai, template, client)
    raise ValueError(f"Unknown conversion mode: {runtime_options.mode}")


def _postprocess(
    markdown_result: MarkdownResult,
    html_doc: HtmlDocument,
    runtime_options: RuntimeOptions,
    app_settings: AppSettings,
) -> tuple[str, Optional[str]]:
    markdown_text = markdown_result.markdown

    if runtime_options.enable_toc:
        logger.debug("TOC 追加: %s", html_doc.url)
        markdown_text = toc_builder.add_toc(markdown_text)

    markdown_text, _ = image_processor.process_images(
        markdown_text,
        runtime_options.images_mode,
        html_doc,
        runtime_options.output_dir,
        app_settings.network,
    )

    html_text: Optional[str] = None
    if runtime_options.output_html:
        html_title = (
            markdown_result.metadata.get("title")
            if markdown_result.metadata else None
        )
        if not html_title:
            html_title = html_doc.title
        logger.debug("HTML 生成: %s", html_doc.url)
        html_text = html_renderer.render_html(
            markdown_text,
            title=html_title,
            source_url=html_doc.url,
            fetched_at=html_doc.fetched_at,
            metadata=markdown_result,
        )

    return markdown_text, html_text


def _write_outputs(
    markdown_text: str,
    html_text: Optional[str],
    html_doc: HtmlDocument,
    runtime_options: RuntimeOptions,
) -> Path:
    markdown_path = derive_markdown_path(html_doc.url, runtime_options.output_dir)
    write_text(markdown_path, markdown_text)

    if html_text is not None:
        html_path = derive_html_path(markdown_path)
        write_text(html_path, html_text)

    return markdown_path


def collect_tasks(source: str) -> List[FetchTask]:
    """Build a list of FetchTask entries from a URL or text file path."""

    path_candidate = Path(source)
    if path_candidate.exists():
        if not path_candidate.is_file():
            raise TaskCollectionError(f"Input path '{source}' is not a file")
        urls = _read_url_file(path_candidate)
        if not urls:
            raise TaskCollectionError(
                f"URL list file '{source}' does not contain any valid URLs"
            )
        return [FetchTask(url=url) for url in urls]

    # Treat as a single URL
    return [FetchTask(url=source)]


def _read_url_file(path: Path) -> List[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    urls: List[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        urls.append(stripped)
    return urls
