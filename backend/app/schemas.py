from typing import Any

from pydantic import BaseModel, ConfigDict


class StatusUpdateBody(BaseModel):
    status: str
    comment: str | None = None


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    supplier_name: str | None = None
    unit: str
    quantity: float
    price: float
    total: float
    shipping_eta: str | None = None
    item_status: str


class HistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    comment: str | None = None
    created_at: str


class OrderOut(BaseModel):
    id: int
    number: str
    created_at: str
    status: str
    currency: str
    payment_status: str | None = None
    processed_count: int | None = None
    total_count: int | None = None
    pending_count: int
    raw_requisites: dict[str, Any]
    buyer: dict[str, Any]
    supplier: dict[str, Any]
    items: list[OrderItemOut]
    total_amount: float
    history: list[HistoryEntry]
