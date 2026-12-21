from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Order


async def get_first_order(db: AsyncSession) -> Order | None:
    stmt = select(Order).options(selectinload(Order.items), selectinload(Order.history)).order_by(Order.id).limit(1)
    return (await db.execute(stmt)).scalars().first()


async def get_order_with_items(db: AsyncSession, order_id: int) -> Order | None:
    stmt = select(Order).where(Order.id == order_id).options(selectinload(Order.items))
    return (await db.execute(stmt)).scalars().first()
