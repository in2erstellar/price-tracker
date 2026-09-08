from __future__ import annotations

import logging

from app.collectors.base import CollectResult
from app.collectors.price import parse_price
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class PlaywrightCollector:
    """Collect a price from a JS-rendered page. Requires `playwright` + Chromium."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def collect(
        self,
        url: str,
        *,
        extractor: str,
        selector: str,
        currency: str | None = None,
    ) -> CollectResult:
        if (extractor or "css").lower() != "css":
            raise ValueError("playwright engine only supports css extractors")

        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is not installed. Run: pip install playwright && python -m playwright install chromium"
            ) from exc

        timeout_ms = self.settings.request_timeout_seconds * 1000
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(user_agent=self.settings.user_agent)
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                page.wait_for_selector(selector, timeout=timeout_ms)
                raw = page.locator(selector).first.inner_text().strip()
            finally:
                browser.close()

        return CollectResult(price=parse_price(raw), raw_text=raw, currency=currency)
