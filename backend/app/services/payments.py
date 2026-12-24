from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import (
    Payment,
    PaymentStatus,
    PromoCode,
    Refund,
    SystemLog,
    TrackingStatus,
    TrackingTask,
    User,
)
from app.services.analytics import log_analytics_event
from app.services.tracking import is_repeat_buyer


async def create_pending_payment(
    session: AsyncSession,
    user: User,
    task: TrackingTask,
    rub_equivalent: int,
    promo_code_id: Optional[int] = None,
) -> Payment:
    payload = f"th:{task.id}:{uuid.uuid4().hex[:12]}"
    payment = Payment(
        user_id=user.id,
        tracking_task_id=task.id,
        promo_code_id=promo_code_id,
        provider="telegram_stars",
        currency="XTR",
        amount_stars=task.price_stars_snapshot,
        rub_equivalent=rub_equivalent,
        status=PaymentStatus.PENDING,
        invoice_payload=payload,
    )
    session.add(payment)
    await session.flush()
    return payment


async def confirm_stars_payment(
    session: AsyncSession,
    invoice_payload: str,
    telegram_payment_charge_id: str,
    provider_payment_charge_id: Optional[str] = None,
) -> tuple[Payment, TrackingTask]:
    payment = (
        await session.execute(
            select(Payment)
            .options(selectinload(Payment.user), selectinload(Payment.tracking_task))
            .where(Payment.invoice_payload == invoice_payload)
        )
    ).scalar_one_or_none()
    if not payment:
        raise ValueError(f"Payment not found for payload {invoice_payload}")

    now = datetime.now(timezone.utc)
    if payment.status == PaymentStatus.PAID:
        return payment, payment.tracking_task

    payment.status = PaymentStatus.PAID
    payment.telegram_payment_charge_id = telegram_payment_charge_id
    payment.provider_payment_charge_id = provider_payment_charge_id
    payment.paid_at = now

    if payment.promo_code_id:
        promo = (await session.execute(select(PromoCode).where(PromoCode.id == payment.promo_code_id))).scalar_one_or_none()
        if promo:
            promo.used_count += 1

    task = payment.tracking_task
    task.status = TrackingStatus.ACTIVE
    task.activated_at = now
    task.last_error = None
    await session.flush()

    await log_analytics_event(
        session,
        "purchase_success",
        user=payment.user,
        event_id=task.event_id,
        tracking_task_id=task.id,
        properties={"amount_stars": payment.amount_stars, "charge_id": telegram_payment_charge_id},
    )
    await log_analytics_event(
        session,
        "tracking_started",
        user=payment.user,
        event_id=task.event_id,
        tracking_task_id=task.id,
    )
    if await is_repeat_buyer(session, payment.user_id):
        await log_analytics_event(
            session,
            "repeat_purchase",
            user=payment.user,
            event_id=task.event_id,
            tracking_task_id=task.id,
            properties={"amount_stars": payment.amount_stars},
        )
    await session.flush()
    return payment, task


async def refund_stars_payment(
    session: AsyncSession,
    payment_id: int,
    reason: str = "Невозможность оказания услуги",
    admin_note: Optional[str] = None,
) -> Refund:
    payment = (
        await session.execute(
            select(Payment)
            .options(selectinload(Payment.user), selectinload(Payment.tracking_task))
            .where(Payment.id == payment_id)
        )
    ).scalar_one_or_none()
    if not payment:
        raise ValueError("Платёж не найден.")
    if payment.status == PaymentStatus.REFUNDED:
        raise ValueError("Платёж уже возвращён.")
    if payment.status != PaymentStatus.PAID:
        raise ValueError("Возврат возможен только для оплаченного платежа.")

    tg_ok = False
    if settings.BOT_TOKEN and payment.telegram_payment_charge_id and payment.user:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"https://api.telegram.org/bot{settings.BOT_TOKEN}/refundStarPayment",
                    json={
                        "user_id": payment.user.telegram_id,
                        "telegram_payment_charge_id": payment.telegram_payment_charge_id,
                    },
                )
                data = resp.json()
                tg_ok = bool(data.get("ok"))
                if not tg_ok:
                    session.add(
                        SystemLog(
                            level="WARNING",
                            component="refund",
                            message=f"Telegram refundStarPayment returned error: {data}",
                            meta_json={"payment_id": payment.id},
                        )
                    )
        except Exception as exc:
            session.add(
                SystemLog(
                    level="ERROR",
                    component="refund",
                    message=f"Telegram refundStarPayment failed: {exc}",
                    meta_json={"payment_id": payment.id},
                )
            )

    payment.status = PaymentStatus.REFUNDED
    task = payment.tracking_task
    task.status = TrackingStatus.REFUNDED
    task.completed_at = datetime.now(timezone.utc)

    refund = Refund(
        payment_id=payment.id,
        amount_stars=payment.amount_stars,
        reason=reason,
        status="completed" if (tg_ok or not settings.BOT_TOKEN) else "manual_required",
        telegram_refund_ok=tg_ok,
        admin_note=admin_note,
    )
    session.add(refund)
    await log_analytics_event(
        session,
        "refund",
        user=payment.user,
        event_id=task.event_id,
        tracking_task_id=task.id,
        properties={"amount_stars": payment.amount_stars, "reason": reason, "telegram_refund_ok": tg_ok},
    )
    await session.flush()
    return refund
