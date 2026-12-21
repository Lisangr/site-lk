import asyncio
import json
from pathlib import Path

import httpx

from app.main import app
from app.seed import _json_items, _to_float

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def test_kopecks_to_rubles_conversion():
    assert _to_float(203800, kopecks=True) == 2038.0
    assert _to_float("1 234,56") == 1234.56
    assert _to_float("") == 0.0
    assert _to_float(None) == 0.0


def test_order_json_items_parsing():
    payload = json.loads((DATA_DIR / "order.json").read_text(encoding="utf-8"))
    items = _json_items(payload)

    assert len(items) == 10

    matched = [i for i in items if i["item_status"] != "pending"]
    pending = [i for i in items if i["item_status"] == "pending"]

    assert len(matched) == 9
    assert len(pending) == 1

    # Итог по оценённым позициям — 131 786 ₽ (копейки сконвертированы в рубли)
    assert round(sum(i["total"] for i in matched), 2) == 131786.0

    # Необработанная позиция не содержит предложения поставщика и цены
    assert pending[0]["supplier_name"] is None
    assert pending[0]["price"] == 0.0
    assert pending[0]["total"] == 0.0

    # У обработанной позиции есть наименование поставщика и срок отгрузки
    assert matched[0]["supplier_name"]
    assert matched[0]["shipping_eta"]


def test_health_endpoint_without_db():
    """ASGITransport не запускает lifespan — БД не нужна."""

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            resp = await client.get("/api/health")
            assert resp.status_code == 200
            assert resp.json() == {"status": "ok"}

            docs = await client.get("/api/docs")
            assert docs.status_code == 200

    asyncio.run(run())
