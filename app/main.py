from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.api.routes import get_db, router
from app.config import get_settings
from app.database import init_db
from app.scheduler import start_scheduler, stop_scheduler
from app.seed import seed_if_empty
from app.storage.repository import ProductRepository

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path("data").mkdir(exist_ok=True)
    init_db()
    seeded = seed_if_empty()
    if seeded:
        logging.getLogger(__name__).info("seeded %s demo products", seeded)
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Price Tracker",
    description="Scrape or poll product prices, store history in SQL, expose a FastAPI + chart UI.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    products = []
    for product in repo.list_products():
        latest = repo.latest_snapshot(product.id)
        latest_at = latest.scraped_at.strftime("%Y-%m-%d %H:%M UTC") if latest and latest.scraped_at else None
        products.append({"product": product, "latest": latest, "latest_at": latest_at})
    settings = get_settings()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "products": products,
            "interval": settings.scrape_interval_minutes,
            "telegram": bool(settings.telegram_bot_token and settings.telegram_chat_id),
        },
    )


@app.get("/products/{product_id}", response_class=HTMLResponse)
def chart_page(product_id: int, request: Request, session: Session = Depends(get_db)):
    repo = ProductRepository(session)
    product = repo.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="product not found")
    history = repo.history(product_id)
    chart_labels = [item.scraped_at.isoformat() for item in history]
    chart_values = [float(item.price) for item in history]
    return templates.TemplateResponse(
        request,
        "chart.html",
        {
            "product": product,
            "history": history,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
        },
    )
