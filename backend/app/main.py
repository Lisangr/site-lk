import csv
import io
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import Workbook
from pydantic import BaseModel
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://app:app_secret_password@db:5432/customer_portal")
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))

engine = create_async_engine(DATABASE_URL, echo=False)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    number: Mapped[str] = mapped_column(String(100), default="ЗК-001")
    created_at: Mapped[str] = mapped_column(String(50), default=lambda: datetime.now().strftime("%d.%m.%Y"))
    status: Mapped[str] = mapped_column(String(100), default="Подбор товаров")
    currency: Mapped[str] = mapped_column(String(10), default="RUB")
    payment_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    processed_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    raw_payload: Mapped[str] = mapped_column(Text, default="{}")

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    history: Mapped[list["StatusHistory"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    sku: Mapped[str] = mapped_column(String(100), default="")
    name: Mapped[str] = mapped_column(String(500), default="")
    supplier_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    unit: Mapped[str] = mapped_column(String(50), default="шт")
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    price: Mapped[float] = mapped_column(Float, default=0.0)
    total: Mapped[float] = mapped_column(Float, default=0.0)
    shipping_eta: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    item_status: Mapped[str] = mapped_column(String(50), default="matched")

    order: Mapped["Order"] = relationship(back_populates="items")


class StatusHistory(Base):
    __tablename__ = "status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(100))
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(50), default=lambda: datetime.now().strftime("%d.%m.%Y %H:%M"))

    order: Mapped["Order"] = relationship(back_populates="history")


async def get_db():
    async with SessionLocal() as session:
        yield session


def _find_file(ext: str) -> Optional[Path]:
    if not DATA_DIR.exists():
        return None
    files = sorted(DATA_DIR.glob(f"*{ext}"))
    return files[0] if files else None


def _first(d: dict, *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default


def _to_float(value: Any, kopecks: bool = False) -> float:
    if value in (None, ""):
        return 0.0
    try:
        num = float(str(value).replace(",", ".").replace(" ", "").replace("₽", ""))
    except ValueError:
        return 0.0
    return num / 100.0 if kopecks else num


def _json_items(payload: dict) -> list[dict]:
    items = []
    for it in payload.get("items") or []:
        price = _to_float(_first(it, "unitPriceKopecks", "unit_price_kopecks"), kopecks=True)
        total = _to_float(_first(it, "lineTotalKopecks", "line_total_kopecks"), kopecks=True)
        qty = _to_float(_first(it, "quantity", "qty"))
        if not total and price and qty:
            total = round(price * qty, 2)
        items.append({
            "sku": str(_first(it, "supplierSku", "sku", "supplier_sku", default="-")),
            "name": str(_first(it, "clientName", "name", "client_name", default="Позиция")),
            "supplier_name": _first(it, "supplierName", "supplier_name"),
            "unit": str(_first(it, "unit", "ед", default="шт")),
            "quantity": qty,
            "price": price,
            "total": total,
            "shipping_eta": _first(it, "shippingEta", "shipping_eta", "lead_time"),
            "item_status": str(_first(it, "status", "item_status", default="matched")),
        })
    return items


def _csv_items(csv_file: Path) -> list[dict]:
    items = []
    raw_text = csv_file.read_text(encoding="utf-8-sig")
    dialect = csv.Sniffer().sniff(raw_text[:1024], delimiters=",;")
    reader = csv.DictReader(io.StringIO(raw_text), dialect=dialect)
    for row in reader:
        clean = {k.strip().lower(): (v.strip() if v else "") for k, v in row.items() if k}
        qty = _to_float(_first(clean, "quantity", "количество", "кол-во", default=1))
        price_kopecks = _first(clean, "unitpricekopecks", "price_kopecks")
        total_kopecks = _first(clean, "linetotalkopecks", "total_kopecks")
        if price_kopecks is not None or total_kopecks is not None:
            price = _to_float(price_kopecks, kopecks=True)
            total = _to_float(total_kopecks, kopecks=True)
        else:
            price = _to_float(_first(clean, "price", "цена", "unitprice"))
            total = _to_float(_first(clean, "total", "сумма"))
        if not total and price and qty:
            total = round(price * qty, 2)
        items.append({
            "sku": str(_first(clean, "suppliersku", "sku", "артикул", "code", default="-")),
            "name": str(_first(clean, "clientname", "name", "наименование", "товар", default="Позиция")),
            "supplier_name": _first(clean, "suppliername", "supplier_name", "товар_поставщика"),
            "unit": str(_first(clean, "unit", "ед", "ед. изм.", default="шт")),
            "quantity": qty,
            "price": price,
            "total": total,
            "shipping_eta": _first(clean, "shippingeta", "shipping_eta", "срок_отгрузки", "lead_time"),
            "item_status": str(_first(clean, "status", "item_status", "статус", default="matched")),
        })
    return items


async def seed_database(session: AsyncSession):
    await session.execute(delete(Order))
    await session.commit()

    json_file = _find_file(".json")
    csv_file = _find_file(".csv")

    payload: dict[str, Any] = {}
    if json_file:
        payload = json.loads(json_file.read_text(encoding="utf-8"))

    payer = payload.get("payer") or payload.get("buyer") or {}
    supplier = payload.get("supplier") or {}

    order = Order(
        number=str(payload.get("number") or payload.get("order_number") or "УЧЕБНАЯ-ЗАЯВКА-01"),
        created_at=str(payload.get("date") or payload.get("created_at") or datetime.now().strftime("%d.%m.%Y")),
        status=str(payload.get("status") or "Подбор товаров"),
        currency=str(payload.get("currency") or "RUB"),
        payment_status=payload.get("paymentStatus") or payload.get("payment_status"),
        processed_count=payload.get("processedCount") or payload.get("processed_count"),
        total_count=payload.get("totalCount") or payload.get("total_count"),
        raw_payload=json.dumps(payload, ensure_ascii=False),
    )
    session.add(order)
    await session.flush()

    items = _json_items(payload) if payload.get("items") else (_csv_items(csv_file) if csv_file else [])
    for it in items:
        session.add(OrderItem(order_id=order.id, **it))

    session.add(
        StatusHistory(
            order_id=order.id,
            status=order.status,
            comment="Заявка загружена из учебных материалов",
        )
    )
    await session.commit()


_COLUMN_MIGRATIONS = [
    "ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_status VARCHAR(50)",
    "ALTER TABLE orders ADD COLUMN IF NOT EXISTS processed_count INTEGER",
    "ALTER TABLE orders ADD COLUMN IF NOT EXISTS total_count INTEGER",
    "ALTER TABLE order_items ADD COLUMN IF NOT EXISTS supplier_name VARCHAR(500)",
    "ALTER TABLE order_items ADD COLUMN IF NOT EXISTS shipping_eta VARCHAR(200)",
    "ALTER TABLE order_items ADD COLUMN IF NOT EXISTS item_status VARCHAR(50) DEFAULT 'matched'",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        for stmt in _COLUMN_MIGRATIONS:
            await conn.execute(text(stmt))
    async with SessionLocal() as session:
        existing = (await session.execute(select(Order))).scalars().first()
        if not existing:
            await seed_database(session)
    yield


app = FastAPI(
    title="Customer Portal API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)


class StatusUpdateBody(BaseModel):
    status: str
    comment: Optional[str] = None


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
    pdf_file = _find_file(".pdf")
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
    await seed_database(db)
    return {"ok": True}
