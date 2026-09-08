from app.collectors.base import CollectResult
from app.collectors.http import HttpCollector
from app.collectors.playwright_engine import PlaywrightCollector
from app.config import Settings, get_settings


def collect_price(
    url: str,
    *,
    engine: str = "http",
    extractor: str = "css",
    selector: str,
    currency: str | None = None,
    settings: Settings | None = None,
) -> CollectResult:
    settings = settings or get_settings()
    engine_name = (engine or "http").lower()
    if engine_name == "playwright":
        return PlaywrightCollector(settings).collect(
            url, extractor=extractor, selector=selector, currency=currency
        )
    if engine_name == "http":
        return HttpCollector(settings).collect(
            url, extractor=extractor, selector=selector, currency=currency
        )
    raise ValueError(f"unknown collector engine {engine!r}")
