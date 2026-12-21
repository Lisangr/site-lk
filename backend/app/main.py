import io
import json
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import Workbook
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Order, StatusHistory
from app.seed import find_data_file, seed_database

app = FastAPI(
    title="Customer Portal API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


class StatusUpdateBody(BaseModel):
    status: str
    comment: str | None = None


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/orders/current")
async def get_current_order(db: AsyncSession = Depends(get_db)):
    stmt = select(Order).options(selectinload(Order.items), selectinload(Order.history)).limit(1)
    order = (await db.execute(stmt)).scalars().first()
    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    payload = json.loads(order.raw_payload or "{}")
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
        "buyer": payload.get("buyer") or payload.get("payer") or {"name": "Покупатель (см. raw_requisites)", "inn": "-"},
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
async def update_status(order_id: int, body: StatusUpdateBody, db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    order.status = body.status
    db.add(StatusHistory(order_id=order.id, status=body.status, comment=body.comment))
    await db.commit()
    return {"ok": True, "status": order.status}


@app.get("/api/orders/{order_id}/invoice.pdf")
async def download_invoice(order_id: int):
    pdf_file = find_data_file(".pdf")
    if not pdf_file:
        raise HTTPException(status_code=404, detail="PDF-счёт не найден в папке data/")
    return FileResponse(path=pdf_file, media_type="application/pdf", filename=pdf_file.name)


@app.get("/api/orders/{order_id}/report")
async def download_report(order_id: int, db: AsyncSession = Depends(get_db)):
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
async def reset_demo(db: AsyncSession = Depends(get_db)):
    await seed_database(db, force=True)
    return {"ok": True}
