from decimal import Decimal

import pytest

from app.collectors.price import extract_json_value, parse_price


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("$51.99", Decimal("51.99")),
        ("51,99 €", Decimal("51.99")),
        ("GBP 1,234.50", Decimal("1234.50")),
        ("£12", Decimal("12")),
        ("USD 9.5", Decimal("9.5")),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_parse_price_rejects_empty():
    with pytest.raises(ValueError):
        parse_price("   ")


def test_extract_json_value():
    payload = {"data": {"product": {"price": 19.9}}}
    assert extract_json_value(payload, "data.product.price") == 19.9
