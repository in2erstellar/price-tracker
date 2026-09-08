from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_PRICE_RE = re.compile(
    r"(?i)(?:USD|EUR|GBP|[$€¥£\u00a3\u20ac])?\s*"
    r"(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,4})|\d+(?:[.,]\d{1,4}))"
)
_FALLBACK_RE = re.compile(r"(\d+(?:[.,]\d+)?)")


def parse_price(text: str) -> Decimal:
    """Turn messy storefront text into a Decimal.

    Handles `$51.99`, `51,99 €`, `USD 1,234.50`, and similar variants.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("empty price text")

    normalized = cleaned.replace("\xa0", " ")
    match = _PRICE_RE.search(normalized) or _FALLBACK_RE.search(normalized)
    if not match:
        raise ValueError(f"no numeric price in {text!r}")

    raw = match.group(1)
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif raw.count(",") == 1 and len(raw.split(",")[-1]) in (1, 2, 3, 4):
        raw = raw.replace(",", ".")
    else:
        raw = raw.replace(",", "")

    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"invalid price {text!r}") from exc


def extract_json_value(payload: object, path: str) -> object:
    """Walk a dotted path (`price`, `data.product.price`) through JSON."""
    current: object = payload
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit():
            current = current[int(part)]
        else:
            raise ValueError(f"path {path!r} not found in JSON payload")
    return current
