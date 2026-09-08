from __future__ import annotations

import logging

import requests
from bs4 import BeautifulSoup
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.collectors.base import CollectResult
from app.collectors.price import extract_json_value, parse_price
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

RETRYABLE = (requests.Timeout, requests.ConnectionError, requests.HTTPError)


class HttpCollector:
    """Fetch a product page or JSON API and extract a price."""

    def __init__(self, settings: Settings | None = None, session: requests.Session | None = None):
        self.settings = settings or get_settings()
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", self.settings.user_agent)

    def collect(
        self,
        url: str,
        *,
        extractor: str,
        selector: str,
        currency: str | None = None,
    ) -> CollectResult:
        return self._collect_with_retry(url, extractor=extractor, selector=selector, currency=currency)

    def _collect_with_retry(self, url: str, *, extractor: str, selector: str, currency: str | None) -> CollectResult:
        attempts = max(1, self.settings.max_retries)

        @retry(
            reraise=True,
            stop=stop_after_attempt(attempts),
            wait=wait_exponential(multiplier=0.4, min=0.4, max=8),
            retry=retry_if_exception_type(RETRYABLE),
            before_sleep=lambda rs: logger.warning(
                "retry %s for %s: %s", rs.attempt_number, url, rs.outcome.exception()
            ),
        )
        def _run() -> CollectResult:
            response = self.session.get(url, timeout=self.settings.request_timeout_seconds)
            if response.status_code >= 500:
                raise requests.HTTPError(f"{response.status_code} from {url}", response=response)
            response.raise_for_status()
            return self._extract(response, extractor=extractor, selector=selector, currency=currency)

        return _run()

    def _extract(
        self,
        response: requests.Response,
        *,
        extractor: str,
        selector: str,
        currency: str | None,
    ) -> CollectResult:
        kind = (extractor or "css").lower()
        if kind == "json":
            payload = response.json()
            value = extract_json_value(payload, selector)
            raw = str(value)
            return CollectResult(price=parse_price(raw), raw_text=raw, currency=currency)
        if kind != "css":
            raise ValueError(f"unsupported extractor {extractor!r}")

        soup = BeautifulSoup(response.text, "lxml")
        node = soup.select_one(selector)
        if node is None:
            raise ValueError(f"selector {selector!r} matched nothing on {response.url}")
        raw = node.get_text(" ", strip=True)
        return CollectResult(price=parse_price(raw), raw_text=raw, currency=currency)
