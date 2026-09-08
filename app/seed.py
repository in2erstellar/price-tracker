from __future__ import annotations

from app.database import SessionLocal
from app.storage.repository import ProductRepository

DEMO_PRODUCTS = [
    {
        "name": "A Light in the Attic (books.toscrape)",
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "selector": "p.price_color",
        "extractor": "css",
        "engine": "http",
        "currency": "GBP",
        "target_price": 50,
    },
    {
        "name": "Tipping the Velvet (books.toscrape)",
        "url": "https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html",
        "selector": "p.price_color",
        "extractor": "css",
        "engine": "http",
        "currency": "GBP",
        "target_price": 50,
    },
    {
        "name": "DummyJSON product 1 (JSON API)",
        "url": "https://dummyjson.com/products/1",
        "selector": "price",
        "extractor": "json",
        "engine": "http",
        "currency": "USD",
        "target_price": 8,
    },
]


def seed_if_empty() -> int:
    with SessionLocal() as session:
        repo = ProductRepository(session)
        if repo.count_products():
            return 0
        for item in DEMO_PRODUCTS:
            repo.create(**item)
        return len(DEMO_PRODUCTS)
