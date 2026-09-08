from __future__ import annotations

import logging
from decimal import Decimal

from sqlalchemy.orm import Session

from app.collectors import collect_price
from app.config import Settings, get_settings
from app.database import Product
from app.notify.telegram import TelegramNotifier
from app.schemas import CheckResult
from app.storage.repository import ProductRepository

logger = logging.getLogger(__name__)


class PriceTracker:
    def __init__(self, session: Session, settings: Settings | None = None, notifier: TelegramNotifier | None = None):
        self.settings = settings or get_settings()
        self.repo = ProductRepository(session)
        self.notifier = notifier or TelegramNotifier(self.settings)

    def check_product(self, product: Product) -> CheckResult:
        previous = self.repo.latest_snapshot(product.id)
        try:
            result = collect_price(
                product.url,
                engine=product.engine,
                extractor=product.extractor,
                selector=product.selector,
                currency=product.currency,
                settings=self.settings,
            )
        except Exception as exc:
            logger.exception("collect failed for product %s", product.id)
            self.repo.set_error(product, str(exc))
            return CheckResult(product_id=product.id, ok=False, error=str(exc))

        snapshot = self.repo.add_snapshot(
            product,
            price=result.price,
            currency=result.currency or product.currency,
            raw_text=result.raw_text,
        )
        dropped = previous is not None and Decimal(snapshot.price) < Decimal(previous.price)
        below_target = product.target_price is not None and Decimal(snapshot.price) <= Decimal(
            product.target_price
        )
        if dropped or below_target:
            self._alert(product, Decimal(snapshot.price), dropped=dropped, below_target=below_target)
        return CheckResult(
            product_id=product.id,
            ok=True,
            price=Decimal(snapshot.price),
            dropped=dropped,
            below_target=below_target,
        )

    def check_all(self) -> list[CheckResult]:
        return [self.check_product(product) for product in self.repo.list_products(active_only=True)]

    def _alert(self, product: Product, price: Decimal, *, dropped: bool, below_target: bool) -> None:
        reasons = []
        if dropped:
            reasons.append("price dropped")
        if below_target:
            reasons.append(f"at or below target {product.target_price} {product.currency}")
        text = (
            f"<b>{product.name}</b>\n"
            f"Now: {price} {product.currency}\n"
            f"{', '.join(reasons)}\n"
            f"{product.url}"
        )
        self.notifier.send(text)
