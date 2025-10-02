"""Client for interacting with AI completion APIs."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

import requests
from requests import RequestException

from .config import AiSettings, ApiSettings

logger = logging.getLogger("web2md.ai")


@dataclass
class AiResponse:
    """Represents the AI completion result."""

    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: Optional[Decimal]


class CostEstimator:
    """Utility for estimating completion cost based on token usage."""

    def __init__(self, prompt_rate: Decimal, completion_rate: Decimal) -> None:
        self.prompt_rate = prompt_rate
        self.completion_rate = completion_rate

    def estimate(self, prompt_tokens: int, completion_tokens: int) -> Decimal:
        cost = (
            self.prompt_rate * prompt_tokens
            + self.completion_rate * completion_tokens
        )
        return cost.quantize(Decimal("0.0001"))


class AiClient:
    """Simple AI client wrapper for OpenAI-compatible chat completions API."""

    def __init__(
        self,
        api_settings: ApiSettings,
        ai_settings: AiSettings,
        *,
        session: Optional[requests.Session] = None,
        estimator: Optional[CostEstimator] = None,
        timeout: int = 60,
        max_retries: int = 2,
        retry_backoff: float = 1.0,
        rate_limit_per_minute: Optional[float] = None,
    ) -> None:
        self.api_settings = api_settings
        self.ai_settings = ai_settings
        self.session = session or requests.Session()
        self.estimator = estimator
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff
        self.rate_limit_per_minute = rate_limit_per_minute
        self._last_request_ts: Optional[float] = None

    def complete(self, prompt: str) -> AiResponse:
        """Send the prompt to the AI model and return the result."""

        if not self.api_settings.api_key:
            raise ValueError("API key is not configured")

        url = self._build_endpoint()
        headers = {
            "Authorization": f"Bearer {self.api_settings.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.ai_settings.model,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "max_tokens": self.ai_settings.max_output_tokens,
            "temperature": 0.2,
        }

        logger.info(
            "AI リクエスト送信: model=%s max_tokens=%s prompt_tokens_hint=%d",
            self.ai_settings.model,
            self.ai_settings.max_output_tokens,
            len(prompt.split()),
        )

        for attempt in range(self.max_retries + 1):
            self._respect_rate_limit()
            try:
                response = self.session.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
            except RequestException as exc:
                logger.warning(
                    "AI request error (attempt %d/%d): %s",
                    attempt + 1,
                    self.max_retries + 1,
                    exc,
                )
                if attempt == self.max_retries:
                    raise
                time.sleep(self.retry_backoff * (attempt + 1))
                continue

            if response.status_code >= 500 or response.status_code in {429}:
                logger.warning(
                    "AI request HTTP %s (attempt %d/%d)",
                    response.status_code,
                    attempt + 1,
                    self.max_retries + 1,
                )
                if attempt == self.max_retries:
                    response.raise_for_status()
                time.sleep(self.retry_backoff * (attempt + 1))
                continue

            response.raise_for_status()
            try:
                data = response.json()
            except ValueError as exc:  # pragma: no cover - unexpected payload
                logger.error("AI response JSON decode error: %s", exc)
                raise RuntimeError("AI 応答の解析に失敗しました") from exc
            self._last_request_ts = time.monotonic()
            return self._build_response(data)

        # Should not reach here because loop either returns or raises.
        raise RuntimeError("AI completion failed after retries")

    def _build_response(self, data: dict) -> AiResponse:
        try:
            choices = data["choices"]
            if not isinstance(choices, list) or not choices:
                raise KeyError("choices")
            message = choices[0]["message"]
            content = message["content"]
        except (KeyError, TypeError) as exc:
            logger.error("AI response missing required fields: %s", exc)
            raise RuntimeError("AI 応答に必要な情報が含まれていません") from exc

        if not isinstance(content, str):
            raise RuntimeError("AI 応答の content が文字列ではありません")

        usage = data.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)

        estimated_cost: Optional[Decimal] = None
        if self.estimator:
            estimated_cost = self.estimator.estimate(prompt_tokens, completion_tokens)

        logger.debug(
            "AI response received",
            extra={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "cost": str(estimated_cost) if estimated_cost else None,
            },
        )

        return AiResponse(
            content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            estimated_cost=estimated_cost,
        )

    def _build_endpoint(self) -> str:
        base = self.api_settings.api_base.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    def _respect_rate_limit(self) -> None:
        if not self.rate_limit_per_minute or self.rate_limit_per_minute <= 0:
            return
        interval = 60.0 / self.rate_limit_per_minute
        now = time.monotonic()
        if self._last_request_ts is None:
            return
        elapsed = now - self._last_request_ts
        if elapsed < interval:
            sleep_for = interval - elapsed
            logger.debug("Rate limiting: sleeping %.2fs", sleep_for)
            time.sleep(sleep_for)
