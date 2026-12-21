"""Идемпотентный сидинг учебных данных из DATA_DIR.

CLI: ``python -m app.seed [--force]``
Без --force сеет только пустую БД (безопасно для prod-деплоев).
"""

import argparse
import asyncio
import csv
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import SessionLocal
from app.models import Order, OrderItem, StatusHistory

DATA_DIR = Path(settings.data_dir)


def find_data_file(ext: str) -> Path | None:
    if not DATA_DIR.exists():
        return None
    files = sorted(DATA_DIR.glob(f"*{ext}"))
    return files[0] if files else None


def _first(d: dict[str, Any], *keys: str, default: Any = None) -> Any:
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


def _json_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for it in payload.get("items") or []:
        price = _to_float(_first(it, "unitPriceKopecks", "unit_price_kopecks"), kopecks=True)
        total = _to_float(_first(it, "lineTotalKopecks", "line_total_kopecks"), kopecks=True)
        qty = _to_float(_first(it, "quantity", "qty"))
        if not total and price and qty:
            total = round(price * qty, 2)
        items.append(
            {
                "sku": str(_first(it, "supplierSku", "sku", "supplier_sku", default="-")),
                "name": str(_first(it, "clientName", "name", "client_name", default="Позиция")),
                "supplier_name": _first(it, "supplierName", "supplier_name"),
                "unit": str(_first(it, "unit", "ед", default="шт")),
                "quantity": qty,
                "price": price,
                "total": total,
                "shipping_eta": _first(it, "shippingEta", "shipping_eta", "lead_time"),
                "item_status": str(_first(it, "status", "item_status", default="matched")),
            }
        )
    return items


def _csv_items(csv_file: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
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
        items.append(
            {
                "sku": str(_first(clean, "suppliersku", "sku", "артикул", "code", default="-")),
                "name": str(_first(clean, "clientname", "name", "наименование", "товар", default="Позиция")),
                "supplier_name": _first(clean, "suppliername", "supplier_name", "товар_поставщика"),
                "unit": str(_first(clean, "unit", "ед", "ед. изм.", default="шт")),
                "quantity": qty,
                "price": price,
                "total": total,
                "shipping_eta": _first(clean, "shippingeta", "shipping_eta", "срок_отгрузки", "lead_time"),
                "item_status": str(_first(clean, "status", "item_status", "статус", default="matched")),
            }
        )
    return items


async def seed_database(session: AsyncSession, force: bool = False) -> bool:
    """Загружает демо-заявку из DATA_DIR. Возвращает True, если данные записаны."""
    if not force:
        count = (await session.execute(select(func.count()).select_from(Order))).scalar_one()
        if count:
            return False

    await session.execute(delete(Order))
    await session.commit()

    json_file = find_data_file(".json")
    csv_file = find_data_file(".csv")

    payload: dict[str, Any] = {}
    if json_file:
        payload = json.loads(json_file.read_text(encoding="utf-8"))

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
    return True


async def _run(force: bool) -> None:
    async with SessionLocal() as session:
        seeded = await seed_database(session, force=force)
    if seeded:
        print("Демо-данные загружены из data/")
    else:
        print("БД уже содержит данные — пропуск (для перезаписи используйте --force)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Сидинг учебной заявки из DATA_DIR")
    parser.add_argument("--force", action="store_true", help="перезаписать существующие данные")
    args = parser.parse_args()
    asyncio.run(_run(args.force))


if __name__ == "__main__":
    main()
