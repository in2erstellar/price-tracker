from decimal import Decimal
from unittest.mock import MagicMock

import requests

from app.collectors.base import CollectResult
from app.collectors.http import HttpCollector
from app.config import Settings


def test_http_css_extract():
    response = MagicMock()
    response.status_code = 200
    response.url = "https://example.com/item"
    response.text = '<html><p class="price">$12.40</p></html>'
    response.raise_for_status = MagicMock()

    session = MagicMock()
    session.headers = {}
    session.get.return_value = response

    settings = Settings(max_retries=1, request_timeout_seconds=5, testing=True)
    result = HttpCollector(settings, session).collect(
        "https://example.com/item", extractor="css", selector="p.price", currency="USD"
    )
    assert result == CollectResult(price=Decimal("12.40"), raw_text="$12.40", currency="USD")


def test_http_json_extract():
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"product": {"price": "8.50"}}
    response.raise_for_status = MagicMock()

    session = MagicMock()
    session.headers = {}
    session.get.return_value = response

    settings = Settings(max_retries=1, testing=True)
    result = HttpCollector(settings, session).collect(
        "https://example.com/api", extractor="json", selector="product.price"
    )
    assert result.price == Decimal("8.50")


def test_http_retries_on_timeout():
    session = MagicMock()
    session.headers = {}
    session.get.side_effect = [
        requests.Timeout("t1"),
        MagicMock(
            status_code=200,
            text='<span id="p">3.00</span>',
            url="https://example.com",
            raise_for_status=MagicMock(),
        ),
    ]
    settings = Settings(max_retries=3, testing=True)
    result = HttpCollector(settings, session).collect(
        "https://example.com", extractor="css", selector="#p"
    )
    assert result.price == Decimal("3.00")
    assert session.get.call_count == 2
