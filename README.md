# Price Tracker — Python + SQL + FastAPI

Working prototype of a price-monitoring service: **collect** a product price from HTML or JSON, **store** a time series in SQL, **serve** it over FastAPI, and optionally **notify** Telegram when the price drops.

Search terms this repo is meant to match: `python web scraping`, `price tracker`, `fastapi sqlalchemy`, `apscheduler`.

## Stack

| Layer | Choice |
| --- | --- |
| Collect | `requests` + BeautifulSoup (CSS) or JSON APIs; optional Playwright for JS pages |
| Retries | Tenacity with exponential backoff on timeouts / 5xx |
| Store | SQLAlchemy 2.0 — SQLite by default, PostgreSQL via `DATABASE_URL` |
| Schedule | APScheduler interval job |
| API + UI | FastAPI, OpenAPI at `/docs`, Chart.js history page |
| Alerts | Telegram Bot API when a price drops or hits a target |

## Layout

```
app/
  collectors/     # HTTP / Playwright adapters, price parsing
  storage/        # SQL repository
  services/       # check-and-alert orchestration
  notify/         # Telegram
  api/            # REST routes
  templates/      # dashboard + price chart
  scheduler.py    # APScheduler wiring
  main.py         # FastAPI app
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). On first start the app seeds three demo products:

- two HTML pages from [books.toscrape.com](https://books.toscrape.com) (`p.price_color`)
- one JSON product from [dummyjson.com](https://dummyjson.com/products/1) (`price` field)

Click **Check now**, then open the product page for a line chart of price over time.

```bash
pytest -q
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/products` | List tracked products + latest price |
| `POST` | `/api/products` | Add a product (`url`, `selector`, `extractor`, `engine`, `target_price`) |
| `PATCH` | `/api/products/{id}` | Update fields |
| `DELETE` | `/api/products/{id}` | Remove product and history |
| `GET` | `/api/products/{id}/history` | Price snapshots |
| `POST` | `/api/products/{id}/check` | Scrape once and store |
| `POST` | `/api/check` | Scrape every active product |

Example — track a CSS price:

```bash
curl -X POST http://127.0.0.1:8000/api/products \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Sample book",
    "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
    "selector": "p.price_color",
    "extractor": "css",
    "engine": "http",
    "currency": "GBP",
    "target_price": 50
  }'
```

Example — track a JSON API:

```bash
curl -X POST http://127.0.0.1:8000/api/products \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "DummyJSON product 1",
    "url": "https://dummyjson.com/products/1",
    "selector": "price",
    "extractor": "json",
    "engine": "http",
    "currency": "USD"
  }'
```

`extractor` is `css` (BeautifulSoup `select_one`) or `json` (dotted path such as `data.product.price`). `engine` is `http` or `playwright`.

## Scheduler and Telegram

`SCRAPE_INTERVAL_MINUTES` (default `30`) runs a background job for every `active` product.

Set both to enable drop / target alerts:

```
TELEGRAM_BOT_TOKEN=123:abc
TELEGRAM_CHAT_ID=456789
```

## PostgreSQL

```
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/prices
```

Tables are created on startup (`products`, `price_snapshots`). No separate migration step for this prototype.

## Playwright (JS-heavy pages)

```bash
pip install playwright
python -m playwright install chromium
```

Then create a product with `"engine": "playwright"` and a CSS `selector`. Keep `http` for static HTML and JSON — it is faster and is what the demos use.

## Design notes

- **Retries:** HTTP collection retries on connection errors, timeouts, and 5xx.
- **Failed scrapes** are not written as fake prices; `last_error` is stored on the product instead.
- **Price drops** are detected against the previous snapshot, independent of `target_price`.
- Respect site terms of use. The seeded URLs are public demo catalogs meant for this kind of prototype.
