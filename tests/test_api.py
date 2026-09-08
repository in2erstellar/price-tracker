from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.collectors.base import CollectResult
from app.database import Base, engine, init_db
from app.main import app
from app.seed import DEMO_PRODUCTS


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    init_db()
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def test_create_and_list_product(client):
    payload = {
        "name": "Demo mug",
        "url": "https://example.com/mug",
        "selector": "span.price",
        "currency": "USD",
        "target_price": "9.99",
    }
    created = client.post("/api/products", json=payload)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["name"] == "Demo mug"
    listed = client.get("/api/products")
    assert listed.status_code == 200
    assert any(item["id"] == body["id"] for item in listed.json())


def test_check_records_history_and_detects_drop(client):
    created = client.post(
        "/api/products",
        json={
            "name": "JSON widget",
            "url": "https://example.com/api/widget",
            "selector": "price",
            "extractor": "json",
        },
    )
    product_id = created.json()["id"]

    with patch(
        "app.services.tracker.collect_price",
        side_effect=[
            CollectResult(price=Decimal("20.00"), raw_text="20.00", currency="USD"),
            CollectResult(price=Decimal("15.00"), raw_text="15.00", currency="USD"),
        ],
    ):
        first = client.post(f"/api/products/{product_id}/check")
        second = client.post(f"/api/products/{product_id}/check")

    assert first.json()["ok"] is True
    assert first.json()["dropped"] is False
    assert second.json()["ok"] is True
    assert second.json()["dropped"] is True

    history = client.get(f"/api/products/{product_id}/history")
    assert history.status_code == 200
    prices = [Decimal(str(item["price"])) for item in history.json()]
    assert prices == [Decimal("20.00"), Decimal("15.00")]


def test_dashboard_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Price tracker" in response.text


def test_chart_page_ok(client):
    product_id = client.get("/api/products").json()[0]["id"]
    page = client.get(f"/products/{product_id}")
    assert page.status_code == 200
    assert "price history" in page.text


def test_demo_seed_shape():
    assert all("url" in item and "selector" in item for item in DEMO_PRODUCTS)
