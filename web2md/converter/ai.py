"""AI-assisted converter."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from bs4 import BeautifulSoup
from jinja2 import Template

from ..ai_client import AiClient
from ..config import AiSettings
from ..models import HtmlDocument, MarkdownResult, TokenUsage
from ..utils.slug import slugify


@dataclass
class PromptContext:
    """Data structure passed to the prompt template."""

    title: str
    url: str
    fetched_at: str
    outline: str
    body: str


def load_prompt_template(path: Path) -> Template:
    """Load a Jinja2 template from disk."""

    content = path.read_text(encoding="utf-8")
    return Template(content)


def render_prompt(template: Template, context: PromptContext) -> str:
    """Render the prompt using the provided context."""

    return template.render(
        title=context.title,
        url=context.url,
        fetched_at=context.fetched_at,
        outline=context.outline,
        body=context.body,
    )


def build_prompt_context(html_doc: HtmlDocument) -> PromptContext:
    """Extract structured information from the HTML document for prompting."""

    soup = BeautifulSoup(html_doc.content, "html.parser")

    title = html_doc.title or soup.title.string if soup.title else html_doc.url
    fetched_at = html_doc.fetched_at.astimezone(timezone.utc).isoformat()

    outline_lines: List[str] = []
    for level in range(1, 5):
        for heading in soup.find_all(f"h{level}"):
            text = heading.get_text(strip=True)
            if not text:
                continue
            indent = "  " * (level - 1)
            slug = slugify(text)
            outline_lines.append(f"{indent}- [{text}](#{slug})")
    outline = "\n".join(outline_lines) if outline_lines else "(見出し情報なし)"

    body_text = soup.get_text("\n", strip=True)

    return PromptContext(
        title=title,
        url=html_doc.url,
        fetched_at=fetched_at,
        outline=outline,
        body=body_text,
    )


def convert_with_ai(
    html_doc: HtmlDocument,
    ai_settings: AiSettings,
    prompt_template: Template,
    client: AiClient,
) -> MarkdownResult:
    """Convert HTML to Markdown using an AI client."""

    context = build_prompt_context(html_doc)
    prompt = render_prompt(prompt_template, context)

    response = client.complete(prompt)

    token_usage = TokenUsage(
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
        total_tokens=response.total_tokens,
        estimated_cost=response.estimated_cost,
    )

    metadata = {
        "mode": "ai",
        "model": ai_settings.model,
    }

    return MarkdownResult(
        markdown=response.content.strip(),
        metadata=metadata,
        token_usage=token_usage,
    )
