from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    number: Mapped[str] = mapped_column(String(100), default="ЗК-001")
    created_at: Mapped[str] = mapped_column(String(50), default=lambda: datetime.now().strftime("%d.%m.%Y"))
    status: Mapped[str] = mapped_column(String(100), default="Подбор товаров")
    currency: Mapped[str] = mapped_column(String(10), default="RUB")
    payment_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    processed_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_payload: Mapped[str] = mapped_column(Text, default="{}")

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    history: Mapped[list["StatusHistory"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="StatusHistory.id"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    sku: Mapped[str] = mapped_column(String(100), default="")
    name: Mapped[str] = mapped_column(String(500), default="")
    supplier_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    unit: Mapped[str] = mapped_column(String(50), default="шт")
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    price: Mapped[float] = mapped_column(Float, default=0.0)
    total: Mapped[float] = mapped_column(Float, default=0.0)
    shipping_eta: Mapped[str | None] = mapped_column(String(200), nullable=True)
    item_status: Mapped[str] = mapped_column(String(50), default="matched")

    order: Mapped["Order"] = relationship(back_populates="items")


class StatusHistory(Base):
    __tablename__ = "status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(100))
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(50), default=lambda: datetime.now().strftime("%d.%m.%Y %H:%M"))

    order: Mapped["Order"] = relationship(back_populates="history")
