import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import Workbook
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.repositories import orders as repo
from app.schemas import OrderOut, StatusUpdateBody
from app.seed import find_data_file, seed_database
from app.services import orders as service

router = APIRouter(prefix="/api")

limiter = Limiter(key_func=get_remote_address)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/orders/current", response_model=OrderOut)
async def get_current_order(db: AsyncSession = Depends(get_db)) -> OrderOut:
    order = await service.get_current_order(db)
    if order is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return order


@router.patch("/orders/{order_id}/status")
@limiter.limit("10/minute")
async def update_status(
    order_id: int, body: StatusUpdateBody, request: Request, db: AsyncSession = Depends(get_db)
) -> dict[str, object]:
    order = await service.update_order_status(db, order_id, body)
    if order is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return {"ok": True, "status": order.status}


@router.get("/orders/{order_id}/invoice.pdf")
async def download_invoice(order_id: int) -> FileResponse:
    pdf_file = find_data_file(".pdf")
    if not pdf_file:
        raise HTTPException(status_code=404, detail="PDF-счёт не найден в папке data/")
    return FileResponse(path=pdf_file, media_type="application/pdf", filename=pdf_file.name)


@router.get("/orders/{order_id}/report")
async def download_report(order_id: int, db: AsyncSession = Depends(get_db)) -> StreamingResponse:
    order = await repo.get_order_with_items(db, order_id)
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


@router.post("/orders/reset")
@limiter.limit("5/minute")
async def reset_demo(request: Request, db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await seed_database(db, force=True)
    return {"ok": True}
