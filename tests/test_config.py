from decimal import Decimal
from pathlib import Path

import pytest

from web2md.config import load_settings


def test_load_settings_defaults(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    settings = load_settings(environ={}, settings_path=None)
    assert settings.cli.default_mode == "standard"
    assert settings.cli.enable_toc is False
    assert settings.ai.max_input_tokens == 8000
    assert settings.ai.prompt_token_rate is None
    assert settings.api.api_key is None


def test_load_settings_from_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / "settings.ini"
    config_path.write_text(
        """
[cli]
default_mode = ai
enable_toc = true

[ai]
model = custom-model
max_input_tokens = 6000
prompt_token_rate = 0.000001
completion_token_rate = 0.000002

[api]
provider = custom
api_key = config-key

""".strip()
    )
    monkeypatch.chdir(tmp_path)
    settings = load_settings(environ={}, settings_path=config_path)
    assert settings.cli.default_mode == "ai"
    assert settings.cli.enable_toc is True
    assert settings.ai.model == "custom-model"
    assert settings.ai.max_input_tokens == 6000
    assert settings.ai.prompt_token_rate == Decimal("0.000001")
    assert settings.ai.completion_token_rate == Decimal("0.000002")
    assert settings.api.provider == "custom"
    assert settings.api.api_key == "config-key"


def test_env_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / "settings.ini"
    config_path.write_text("[api]\napi_key = config-key\n")
    monkeypatch.setenv("WEB2MD_API_KEY", "env-key")
    settings = load_settings(settings_path=config_path)
    assert settings.api.api_key == "env-key"
