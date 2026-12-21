import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Order, StatusHistory
from app.repositories import orders as repo
from app.schemas import HistoryEntry, OrderItemOut, OrderOut, StatusUpdateBody


def serialize_order(order: Order) -> OrderOut:
    """Собирает API-представление заявки: итог только по оценённым позициям."""
    payload: dict[str, Any] = json.loads(order.raw_payload or "{}")
    evaluated_items = [i for i in order.items if i.item_status != "pending"]
    total_amount = sum(item.total for item in evaluated_items)
    pending_count = len(order.items) - len(evaluated_items)

    return OrderOut(
        id=order.id,
        number=order.number,
        created_at=order.created_at,
        status=order.status,
        currency=order.currency,
        payment_status=order.payment_status,
        processed_count=(order.processed_count if order.processed_count is not None else len(evaluated_items)),
        total_count=order.total_count if order.total_count is not None else len(order.items),
        pending_count=pending_count,
        raw_requisites=payload,
        buyer=payload.get("buyer") or payload.get("payer") or {"name": "Покупатель (см. raw_requisites)", "inn": "-"},
        supplier=payload.get("supplier") or {},
        items=[OrderItemOut.model_validate(i) for i in order.items],
        total_amount=round(total_amount, 2),
        history=[HistoryEntry.model_validate(h) for h in order.history],
    )


async def get_current_order(db: AsyncSession) -> OrderOut | None:
    order = await repo.get_first_order(db)
    return serialize_order(order) if order else None


async def update_order_status(db: AsyncSession, order_id: int, body: StatusUpdateBody) -> Order | None:
    order = await db.get(Order, order_id)
    if not order:
        return None
    order.status = body.status
    db.add(StatusHistory(order_id=order.id, status=body.status, comment=body.comment))
    await db.commit()
    return order
