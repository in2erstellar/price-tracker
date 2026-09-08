from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.database import SessionLocal
from app.services.tracker import PriceTracker

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def run_price_check() -> None:
    logger.info("scheduled price check started")
    with SessionLocal() as session:
        results = PriceTracker(session).check_all()
    ok = sum(1 for item in results if item.ok)
    logger.info("scheduled price check finished: %s/%s ok", ok, len(results))


def start_scheduler() -> None:
    settings = get_settings()
    if settings.testing:
        return
    if scheduler.running:
        return
    minutes = max(1, settings.scrape_interval_minutes)
    scheduler.add_job(run_price_check, "interval", minutes=minutes, id="price-check", replace_existing=True)
    scheduler.start()
    logger.info("scheduler started: every %s minutes", minutes)


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
