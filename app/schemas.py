from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    url: HttpUrl
    selector: str = Field(min_length=1, max_length=255)
    extractor: str = Field(default="css", pattern="^(css|json)$")
    engine: str = Field(default="http", pattern="^(http|playwright)$")
    currency: str = Field(default="USD", max_length=8)
    target_price: Decimal | None = None
    active: bool = True


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    url: HttpUrl | None = None
    selector: str | None = None
    extractor: str | None = Field(default=None, pattern="^(css|json)$")
    engine: str | None = Field(default=None, pattern="^(http|playwright)$")
    currency: str | None = None
    target_price: Decimal | None = None
    active: bool | None = None


class SnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    price: Decimal
    currency: str
    raw_text: str
    scraped_at: datetime


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    selector: str
    extractor: str
    engine: str
    currency: str
    target_price: Decimal | None
    active: bool
    last_error: str | None
    created_at: datetime
    latest_price: Decimal | None = None
    latest_scraped_at: datetime | None = None


class CheckResult(BaseModel):
    product_id: int
    ok: bool
    price: Decimal | None = None
    dropped: bool = False
    below_target: bool = False
    error: str | None = None
