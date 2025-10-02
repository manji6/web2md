from pathlib import Path

from web2md.output import (
    derive_html_path,
    derive_image_filename,
    derive_markdown_path,
    ensure_directory,
    write_binary,
    write_text,
)
from web2md.utils.hash import hash_url
from web2md.utils.slug import slugify


def test_slugify_basic() -> None:
    assert slugify("Example Title") == "example-title"
    assert slugify("  Multiple   Spaces  ") == "multiple-spaces"
    assert slugify("Special*&^%Chars") == "special-chars"


def test_hash_url_length() -> None:
    assert len(hash_url("https://example.com")) == 8
    assert hash_url("https://example.com") == hash_url("https://example.com")


def test_derive_markdown_path(tmp_path: Path) -> None:
    output_dir = tmp_path / "out"
    path = derive_markdown_path("https://example.com/docs/getting-started", output_dir)
    assert path.name.startswith("example-com-docs-getting-started")
    assert path.suffix == ".md"


def test_derive_markdown_path_with_query(tmp_path: Path) -> None:
    output_dir = tmp_path / "out"
    path = derive_markdown_path("https://example.com/docs?lang=ja", output_dir)
    assert path.name.startswith("example-com-docs-")


def test_derive_markdown_path_collision(tmp_path: Path) -> None:
    output_dir = tmp_path / "out"
    existing = derive_markdown_path("https://example.com/docs", output_dir)
    write_text(existing, "content")
    second = derive_markdown_path("https://example.com/docs", output_dir)
    assert existing != second


def test_write_text_and_binary(tmp_path: Path) -> None:
    output_path = tmp_path / "nested" / "file.txt"
    write_text(output_path, "hello")
    assert output_path.read_text(encoding="utf-8") == "hello"

    bin_path = tmp_path / "bin" / "data.bin"
    write_binary(bin_path, b"abc")
    assert bin_path.read_bytes() == b"abc"


def test_derive_html_path(tmp_path: Path) -> None:
    md_path = tmp_path / "doc.md"
    html_path = derive_html_path(md_path)
    assert html_path.name == "doc.html"


def test_derive_image_filename_suffix() -> None:
    name = derive_image_filename("https://example.com/image.png", suffix="png")
    assert name.endswith(".png")
