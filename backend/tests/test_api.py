"""Интеграционные тесты API на реальном PostgreSQL.

Требуют запущенную БД (в CI — service postgres + alembic upgrade head + seed).
Если БД недоступна, тесты помечаются skipped, а не падают.
"""

import pytest
from fastapi.testclient import TestClient

from app.api.routes import limiter
from app.main import app


@pytest.fixture(scope="session")
def client():
    # with-блок держит один anyio-портал (event loop) на всю сессию —
    # иначе каждый запрос получает новый loop и asyncpg-пул падает
    # с "attached to a different loop".
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def fresh_order(client):
    """Перед каждым тестом пересоздаёт демо-заявку из data/."""
    limiter.reset()  # сброс in-memory rate-limit между тестами
    try:
        resp = client.post("/api/orders/reset")
    except Exception as exc:  # noqa: BLE001 — любой сбой соединения = нет БД
        pytest.skip(f"PostgreSQL недоступен: {exc}")
    assert resp.status_code == 200


def _current_order(client) -> dict:
    resp = client.get("/api/orders/current")
    assert resp.status_code == 200
    return resp.json()


def test_current_order_total_excludes_pending(client):
    order = _current_order(client)

    assert order["number"] == "853933"
    assert len(order["items"]) == 10
    assert order["pending_count"] == 1

    pending = [i for i in order["items"] if i["item_status"] == "pending"]
    assert len(pending) == 1
    # 10-я позиция не оценена: без цены, поставщика и суммы
    assert pending[0]["price"] == 0.0
    assert pending[0]["total"] == 0.0
    assert pending[0]["supplier_name"] is None

    # Итог считается только по 9 оценённым позициям: 131 786 ₽
    assert order["total_amount"] == 131786.0
    matched_sum = round(sum(i["total"] for i in order["items"] if i["item_status"] != "pending"), 2)
    assert matched_sum == order["total_amount"]


def test_status_transition_records_history(client):
    order = _current_order(client)
    order_id = order["id"]
    history_before = len(order["history"])

    resp = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "Счёт сформирован", "comment": "Тестовый комментарий"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "Счёт сформирован"

    updated = _current_order(client)
    assert updated["status"] == "Счёт сформирован"
    assert len(updated["history"]) == history_before + 1

    last = updated["history"][-1]
    assert last["status"] == "Счёт сформирован"
    assert last["comment"] == "Тестовый комментарий"


def test_reset_restores_seed_data(client):
    order = _current_order(client)
    client.patch(
        f"/api/orders/{order['id']}/status",
        json={"status": "Заявка выполнена"},
    )
    assert _current_order(client)["status"] == "Заявка выполнена"

    resp = client.post("/api/orders/reset")
    assert resp.status_code == 200

    reset_order = _current_order(client)
    assert reset_order["status"] == "Подбор товаров"
    assert reset_order["number"] == "853933"
    assert len(reset_order["items"]) == 10


def test_invoice_pdf_download(client):
    order = _current_order(client)
    resp = client.get(f"/api/orders/{order['id']}/invoice.pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")


def test_report_xlsx_download(client):
    order = _current_order(client)
    resp = client.get(f"/api/orders/{order['id']}/report")
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert resp.content.startswith(b"PK")  # xlsx — zip-архив
    assert f"report_order_{order['id']}.xlsx" in resp.headers["content-disposition"]
