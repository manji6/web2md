from datetime import datetime, timezone
from pathlib import Path

import pytest

from web2md.ai_client import AiClient, AiResponse
from web2md.config import AiSettings, ApiSettings
from web2md.converter.ai import (
    PromptContext,
    build_prompt_context,
    convert_with_ai,
    load_prompt_template,
    render_prompt,
)
from web2md.models import HtmlDocument


def _doc() -> HtmlDocument:
    return HtmlDocument(
        url="https://example.com",
        title="Example",
        fetched_at=datetime.now(timezone.utc),
        content="<h1>Main</h1><p>Body</p>",
        inferred_encoding="utf-8",
    )


def test_load_prompt_template(tmp_path: Path) -> None:
    path = tmp_path / "prompt.j2"
    path.write_text("Hello {{ name }}", encoding="utf-8")
    template = load_prompt_template(path)
    rendered = template.render(name="World")
    assert rendered == "Hello World"


def test_render_prompt_context() -> None:
    template = load_prompt_template(Path("prompts/default_prompt.md"))
    context = PromptContext(
        title="Sample",
        url="https://example.com",
        fetched_at=datetime.now(timezone.utc).isoformat(),
        outline="- item",
        body="content",
    )
    prompt = render_prompt(template, context)
    assert "Sample" in prompt
    assert "https://example.com" in prompt
    assert "content" in prompt


def test_build_prompt_context() -> None:
    context = build_prompt_context(_doc())
    assert "Main" in context.outline
    assert "Body" in context.body


def test_convert_with_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    doc = _doc()
    ai_settings = AiSettings(
        model="gpt-5-large",
        max_input_tokens=8000,
        max_output_tokens=4000,
        prompt_template=Path("prompts/default_prompt.md"),
    )
    template = load_prompt_template(ai_settings.prompt_template)

    class DummyClient(AiClient):
        def __init__(self):
            super().__init__(ApiSettings("mock", "key", "base"), ai_settings)

        def complete(self, prompt: str):  # type: ignore[override]
            assert "Main" in prompt
            return AiResponse(
                content="# Markdown\n",
                prompt_tokens=100,
                completion_tokens=200,
                total_tokens=300,
                estimated_cost=None,
            )

    client = DummyClient()
    result = convert_with_ai(doc, ai_settings, template, client)
    assert result.markdown.startswith("# Markdown")
    assert result.token_usage.total_tokens == 300
