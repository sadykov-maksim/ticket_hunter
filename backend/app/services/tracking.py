from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Payment,
    PaymentStatus,
    PromoCode,
    Tariff,
    TrackingFilter,
    TrackingStatus,
    TrackingTask,
    User,
)


async def get_active_tariff(session: AsyncSession) -> Tariff:
    tariff = (
        await session.execute(select(Tariff).where(Tariff.is_active.is_(True)).order_by(Tariff.id.asc()))
    ).scalars().first()
    if tariff:
        return tariff
    tariff = Tariff(
        code="single_event",
        name="Автомониторинг мероприятия",
        description="Отслеживание билетов до начала мероприятия.",
        stars_price=250,
        rub_reference_price=399,
        check_interval_seconds=60,
        is_active=True,
    )
    session.add(tariff)
    await session.flush()
    return tariff


async def validate_promo_code(session: AsyncSession, code: str) -> Optional[PromoCode]:
    cleaned = code.strip().upper()
    if not cleaned:
        return None
    promo = (
        await session.execute(
            select(PromoCode).where(PromoCode.code == cleaned, PromoCode.is_active.is_(True))
        )
    ).scalar_one_or_none()
    if not promo:
        return None
    if promo.valid_until and promo.valid_until < datetime.now(timezone.utc):
        return None
    if promo.max_uses is not None and promo.used_count >= promo.max_uses:
        return None
    return promo


def compute_discounted_stars(base_stars: int, promo: Optional[PromoCode]) -> int:
    if not promo:
        return base_stars
    discounted = round(base_stars * (100 - promo.discount_percent) / 100)
    return max(1, int(discounted))


async def create_tracking_task(
    session: AsyncSession,
    user: User,
    event_id: int,
    quantity: int,
    max_price_per_ticket: Optional[int],
    category: Optional[str],
    adjacent_only: bool = False,
    sector: Optional[str] = None,
    promo_code: Optional[PromoCode] = None,
) -> TrackingTask:
    tariff = await get_active_tariff(session)
    stars = compute_discounted_stars(tariff.stars_price, promo_code)

    task = TrackingTask(
        user_id=user.id,
        event_id=event_id,
        status=TrackingStatus.PENDING_PAYMENT,
        promo_code_id=promo_code.id if promo_code else None,
        price_stars_snapshot=stars,
    )
    session.add(task)
    await session.flush()

    session.add(
        TrackingFilter(
            tracking_task_id=task.id,
            quantity=quantity,
            max_price_per_ticket=max_price_per_ticket,
            category=category,
            sector=sector,
            adjacent_only=adjacent_only,
        )
    )
    await session.flush()
    return (
        await session.execute(
            select(TrackingTask)
            .options(selectinload(TrackingTask.event), selectinload(TrackingTask.filters))
            .where(TrackingTask.id == task.id)
        )
    ).scalar_one()


async def is_repeat_buyer(session: AsyncSession, user_id: int) -> bool:
    paid_count = (
        await session.execute(
            select(func.count(Payment.id)).where(Payment.user_id == user_id, Payment.status == PaymentStatus.PAID)
        )
    ).scalar_one()
    return int(paid_count) > 1
