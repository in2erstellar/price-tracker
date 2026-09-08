from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import PriceSnapshot, Product, utcnow


class ProductRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_products(self, *, active_only: bool = False) -> list[Product]:
        stmt = select(Product).order_by(Product.id)
        if active_only:
            stmt = stmt.where(Product.active.is_(True))
        return list(self.session.scalars(stmt))

    def get(self, product_id: int) -> Product | None:
        return self.session.get(Product, product_id)

    def create(self, **fields) -> Product:
        product = Product(**fields)
        self.session.add(product)
        self.session.commit()
        self.session.refresh(product)
        return product

    def update(self, product: Product, **fields) -> Product:
        for key, value in fields.items():
            if value is not None or key in {"target_price", "last_error"}:
                setattr(product, key, value)
        product.updated_at = utcnow()
        self.session.commit()
        self.session.refresh(product)
        return product

    def delete(self, product: Product) -> None:
        self.session.delete(product)
        self.session.commit()

    def set_error(self, product: Product, error: str | None) -> None:
        product.last_error = error
        product.updated_at = utcnow()
        self.session.commit()

    def add_snapshot(
        self,
        product: Product,
        *,
        price: Decimal,
        currency: str,
        raw_text: str,
        scraped_at: datetime | None = None,
    ) -> PriceSnapshot:
        snapshot = PriceSnapshot(
            product_id=product.id,
            price=price,
            currency=currency,
            raw_text=raw_text,
            scraped_at=scraped_at or utcnow(),
        )
        self.session.add(snapshot)
        product.last_error = None
        product.updated_at = utcnow()
        self.session.commit()
        self.session.refresh(snapshot)
        return snapshot

    def latest_snapshot(self, product_id: int) -> PriceSnapshot | None:
        stmt = (
            select(PriceSnapshot)
            .where(PriceSnapshot.product_id == product_id)
            .order_by(PriceSnapshot.scraped_at.desc())
            .limit(1)
        )
        return self.session.scalars(stmt).first()

    def history(self, product_id: int, *, limit: int = 200) -> list[PriceSnapshot]:
        stmt = (
            select(PriceSnapshot)
            .where(PriceSnapshot.product_id == product_id)
            .order_by(PriceSnapshot.scraped_at.asc())
            .limit(limit)
        )
        return list(self.session.scalars(stmt))

    def count_products(self) -> int:
        return len(self.list_products())
