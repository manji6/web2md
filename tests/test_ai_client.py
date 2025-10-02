from decimal import Decimal
from pathlib import Path

import pytest
import requests

import web2md.ai_client as ai_client_module
from web2md.ai_client import AiClient, AiResponse, CostEstimator
from web2md.config import AiSettings, ApiSettings


class DummyResponse:
    def __init__(self, json_data, status_code: int = 200):
        self._json = json_data
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self):  # noqa: D401
        return self._json


class DummySession:
    def __init__(self):
        self.called_with = None

    def post(self, url, json, headers, timeout):  # noqa: ANN001
        self.called_with = {
            "url": url,
            "json": json,
            "headers": headers,
            "timeout": timeout,
        }
        return DummyResponse(
            {
                "choices": [
                    {"message": {"content": "# Markdown"}},
                ],
                "usage": {
                    "prompt_tokens": 200,
                    "completion_tokens": 400,
                    "total_tokens": 600,
                },
            }
        )


class QueueSession:
    def __init__(self, queue):
        self.queue = list(queue)
        self.calls = 0

    def post(self, url, json, headers, timeout):  # noqa: ANN001
        self.calls += 1
        outcome = self.queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _client(session=None, estimator=None, **kwargs) -> AiClient:
    return AiClient(
        ApiSettings(provider="openai", api_key="secret", api_base="https://api.openai.com/v1"),
        AiSettings(
            model="gpt-5-large",
            max_input_tokens=8000,
            max_output_tokens=4000,
            prompt_template=Path("prompts/default_prompt.md"),
        ),
        session=session,
        estimator=estimator,
        **kwargs,
    )


def test_cost_estimator() -> None:
    estimator = CostEstimator(Decimal("0.000002"), Decimal("0.000004"))
    cost = estimator.estimate(1000, 500)
    assert cost == Decimal("0.0040")


def test_ai_response_dataclass() -> None:
    resp = AiResponse("content", 100, 50, 150, Decimal("0.001"))
    assert resp.total_tokens == 150
    assert resp.estimated_cost == Decimal("0.001")


def test_ai_client_complete_builds_request() -> None:
    session = DummySession()
    estimator = CostEstimator(Decimal("0.000001"), Decimal("0.000002"))
    client = _client(session=session, estimator=estimator)
    response = client.complete("prompt text")
    assert session.called_with["url"].endswith("/chat/completions")
    assert session.called_with["json"]["model"] == "gpt-5-large"
    assert response.total_tokens == 600
    assert response.estimated_cost == Decimal("0.0010")


def test_ai_client_requires_api_key() -> None:
    client = AiClient(
        ApiSettings(provider="openai", api_key=None, api_base="https://api.openai.com"),
        AiSettings(
            model="gpt-5-large",
            max_input_tokens=8000,
            max_output_tokens=4000,
            prompt_template=Path("prompts/default_prompt.md"),
        ),
    )
    with pytest.raises(ValueError):
        client.complete("prompt")


def test_ai_client_retries_on_network_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_client_module.time, "sleep", lambda _: None)
    session = QueueSession([requests.exceptions.Timeout(), DummyResponse({"choices": [{"message": {"content": "ok"}}], "usage": {}})])
    client = _client(session=session)
    response = client.complete("prompt")
    assert session.calls == 2
    assert response.content == "ok"


def test_ai_client_retries_on_status(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_client_module.time, "sleep", lambda _: None)
    session = QueueSession([
        DummyResponse({}, status_code=429),
        DummyResponse({"choices": [{"message": {"content": "after"}}], "usage": {}}),
    ])
    client = _client(session=session)
    response = client.complete("prompt")
    assert session.calls == 2
    assert response.content == "after"


def test_ai_client_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps = []
    monkeypatch.setattr(ai_client_module.time, "sleep", lambda x: sleeps.append(x))
    monotonic_values = iter([0.0, 0.0, 0.2, 1.2])
    monkeypatch.setattr(ai_client_module.time, "monotonic", lambda: next(monotonic_values))

    session = DummySession()
    client = _client(session=session, rate_limit_per_minute=60)
    client.complete("prompt1")
    client.complete("prompt2")

    assert sleeps and pytest.approx(sleeps[0], rel=1e-3) == 0.8


def test_ai_client_invalid_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    session = DummySession()

    def broken_post(url, json, headers, timeout):  # noqa: ANN001
        return DummyResponse({"choices": []})

    session.post = broken_post  # type: ignore[assignment]
    client = _client(session=session)

    with pytest.raises(RuntimeError):
        client.complete("prompt")
