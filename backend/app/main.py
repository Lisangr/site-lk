import io
import json
import logging
import os
import time
import uuid
from datetime import datetime
from typing import Any

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import Workbook
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.db import get_db
from app.models import Order, StatusHistory
from app.seed import find_data_file, seed_database

if os.getenv("SENTRY_DSN"):
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration

    sentry_sdk.init(
        dsn=os.environ["SENTRY_DSN"],
        integrations=[FastApiIntegration()],
        traces_sample_rate=0.1,
    )

app = FastAPI(
    title="Customer Portal API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

access_logger = logging.getLogger("app.access")
if not access_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    access_logger.addHandler(_handler)
    access_logger.setLevel(logging.INFO)
    access_logger.propagate = False


def _log_access(scope: Scope, request_id: str, status_code: int, duration_ms: float, level: str = "info") -> None:
    access_logger.info(
        json.dumps(
            {
                "timestamp": datetime.now().isoformat(timespec="milliseconds"),
                "level": level,
                "request_id": request_id,
                "method": scope.get("method", "-"),
                "path": scope.get("path", "-"),
                "status": status_code,
                "duration_ms": duration_ms,
            },
            ensure_ascii=False,
        )
    )


class RequestContextMiddleware:
    """Pure ASGI: пробрасывает/генерирует X-Request-ID и пишет JSON access-лог.

    BaseHTTPMiddleware не используется сознательно — он ломает asyncpg-пул
    под TestClient ("attached to a different loop").
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_id = next((v for k, v in scope.get("headers") or [] if k == b"x-request-id"), b"")
        request_id = raw_id.decode("latin-1") or uuid.uuid4().hex[:12]
        started = time.perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers") or [])
                headers.append((b"x-request-id", request_id.encode("latin-1")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            _log_access(scope, request_id, 500, (time.perf_counter() - started) * 1000, level="error")
            raise
        _log_access(scope, request_id, status_code, round((time.perf_counter() - started) * 1000, 2))


app.add_middleware(RequestContextMiddleware)


class StatusUpdateBody(BaseModel):
    status: str
    comment: str | None = None


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/orders/current")
async def get_current_order(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    stmt = select(Order).options(selectinload(Order.items), selectinload(Order.history)).limit(1)
    order = (await db.execute(stmt)).scalars().first()
    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    payload: dict[str, Any] = json.loads(order.raw_payload or "{}")
    evaluated_items = [i for i in order.items if i.item_status != "pending"]
    total_amount = sum(item.total for item in evaluated_items)
    pending_count = len(order.items) - len(evaluated_items)

    return {
        "id": order.id,
        "number": order.number,
        "created_at": order.created_at,
        "status": order.status,
        "currency": order.currency,
        "payment_status": order.payment_status,
        "processed_count": order.processed_count if order.processed_count is not None else len(evaluated_items),
        "total_count": order.total_count if order.total_count is not None else len(order.items),
        "pending_count": pending_count,
        "raw_requisites": payload,
        "buyer": payload.get("buyer")
        or payload.get("payer")
        or {"name": "Покупатель (см. raw_requisites)", "inn": "-"},
        "supplier": payload.get("supplier") or {},
        "items": [
            {
                "id": i.id,
                "sku": i.sku,
                "name": i.name,
                "supplier_name": i.supplier_name,
                "unit": i.unit,
                "quantity": i.quantity,
                "price": i.price,
                "total": i.total,
                "shipping_eta": i.shipping_eta,
                "item_status": i.item_status,
            }
            for i in order.items
        ],
        "total_amount": round(total_amount, 2),
        "history": [
            {
                "id": h.id,
                "status": h.status,
                "comment": h.comment,
                "created_at": h.created_at,
            }
            for h in order.history
        ],
    }


@app.patch("/api/orders/{order_id}/status")
async def update_status(order_id: int, body: StatusUpdateBody, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    order.status = body.status
    db.add(StatusHistory(order_id=order.id, status=body.status, comment=body.comment))
    await db.commit()
    return {"ok": True, "status": order.status}


@app.get("/api/orders/{order_id}/invoice.pdf")
async def download_invoice(order_id: int) -> FileResponse:
    pdf_file = find_data_file(".pdf")
    if not pdf_file:
        raise HTTPException(status_code=404, detail="PDF-счёт не найден в папке data/")
    return FileResponse(path=pdf_file, media_type="application/pdf", filename=pdf_file.name)


@app.get("/api/orders/{order_id}/report")
async def download_report(order_id: int, db: AsyncSession = Depends(get_db)) -> StreamingResponse:
    stmt = select(Order).where(Order.id == order_id).options(selectinload(Order.items))
    order = (await db.execute(stmt)).scalars().first()
    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт по заявке"
    ws.append(["Номер заявки", order.number])
    ws.append(["Текущий статус", order.status])
    ws.append(["Дата выгрузки", datetime.now().strftime("%d.%m.%Y %H:%M")])
    ws.append([])
    ws.append(["Артикул", "Наименование", "Ед. изм.", "Количество", "Цена", "Сумма"])
    for item in order.items:
        ws.append([item.sku, item.name, item.unit, item.quantity, item.price, item.total])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="report_order_{order.id}.xlsx"'},
    )


@app.post("/api/orders/reset")
async def reset_demo(db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await seed_database(db, force=True)
    return {"ok": True}
