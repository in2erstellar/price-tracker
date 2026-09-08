from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class CollectResult:
    price: Decimal
    raw_text: str
    currency: str | None = None
