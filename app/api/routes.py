from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.schemas import CheckResult, ProductCreate, ProductOut, ProductUpdate, SnapshotOut
from app.services.tracker import PriceTracker
from app.storage.repository import ProductRepository

router = APIRouter(prefix="/api")


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _to_out(repo: ProductRepository, product) -> ProductOut:
    latest = repo.latest_snapshot(product.id)
    return ProductOut(
        id=product.id,
        name=product.name,
        url=product.url,
        selector=product.selector,
        extractor=product.extractor,
        engine=product.engine,
        currency=product.currency,
        target_price=product.target_price,
        active=product.active,
        last_error=product.last_error,
        created_at=product.created_at,
        latest_price=Decimal(latest.price) if latest else None,
        latest_scraped_at=latest.scraped_at if latest else None,
    )


@router.get("/products", response_model=list[ProductOut])
def list_products(session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    return [_to_out(repo, product) for product in repo.list_products()]


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.create(
        name=payload.name,
        url=str(payload.url),
        selector=payload.selector,
        extractor=payload.extractor,
        engine=payload.engine,
        currency=payload.currency,
        target_price=payload.target_price,
        active=payload.active,
    )
    return _to_out(repo, product)


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    return _to_out(repo, product)


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    data = payload.model_dump(exclude_unset=True)
    if "url" in data and data["url"] is not None:
        data["url"] = str(data["url"])
    repo.update(product, **data)
    return _to_out(repo, product)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    repo.delete(product)


@router.get("/products/{product_id}/history", response_model=list[SnapshotOut])
def product_history(product_id: int, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    if repo.get(product_id) is None:
        raise HTTPException(status_code=404, detail="product not found")
    return repo.history(product_id)


@router.post("/products/{product_id}/check", response_model=CheckResult)
def check_product(product_id: int, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    return PriceTracker(session).check_product(product)


@router.post("/check", response_model=list[CheckResult])
def check_all(session: Session = Depends(get_db)):
    return PriceTracker(session).check_all()
