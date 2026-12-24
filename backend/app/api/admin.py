from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.adapters.mock import set_mock_event_state
from app.api.deps import get_current_admin
from app.database import get_db
from app.models import (
    AdminUser,
    AnalyticsEvent,
    Broadcast,
    BroadcastStatus,
    Event,
    Payment,
    PaymentStatus,
    PromoCode,
    SupportStatus,
    SupportTicket,
    SystemLog,
    Tariff,
    TicketSource,
    TrackingStatus,
    TrackingTask,
    TrafficSource,
    User,
)
from app.schemas import (
    AnalyticsReport,
    BroadcastCreate,
    BroadcastOut,
    DashboardStats,
    EventOut,
    EventUpdate,
    FunnelStep,
    MockAvailabilityToggle,
    PaymentOut,
    PromoCodeCreate,
    PromoCodeOut,
    PromoCodeUpdate,
    RefundRequest,
    SourceOut,
    SourceUpdate,
    SupportReplyRequest,
    SupportTicketOut,
    TariffOut,
    TariffUpdate,
    TrackingFilterOut,
    TrackingTaskOut,
    TrafficMetric,
    UserOut,
    UserUpdate,
)
from app.services.analytics import FUNNEL_EVENTS
from app.services.notifications import send_telegram_message_sync
from app.services.payments import refund_stars_payment
from app.worker.tasks import check_event_group, send_broadcast_task

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin)],
)


# 1. Dashboard
@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(db: AsyncSession = Depends(get_db)):
    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    active_trackings = (
        await db.execute(
            select(func.count(TrackingTask.id)).where(
                TrackingTask.status.in_([TrackingStatus.ACTIVE, TrackingStatus.TICKETS_FOUND])
            )
        )
    ).scalar_one()
    error_trackings = (
        await db.execute(
            select(func.count(TrackingTask.id)).where(TrackingTask.status == TrackingStatus.SOURCE_ERROR)
        )
    ).scalar_one()
    total_events = (await db.execute(select(func.count(Event.id)))).scalar_one()

    paid_orders = (
        await db.execute(select(func.count(Payment.id)).where(Payment.status == PaymentStatus.PAID))
    ).scalar_one()
    refunded_orders = (
        await db.execute(select(func.count(Payment.id)).where(Payment.status == PaymentStatus.REFUNDED))
    ).scalar_one()
    revenue_stars = (
        await db.execute(
            select(func.coalesce(func.sum(Payment.amount_stars), 0)).where(Payment.status == PaymentStatus.PAID)
        )
    ).scalar_one()
    revenue_rub = (
        await db.execute(
            select(func.coalesce(func.sum(Payment.rub_equivalent), 0)).where(Payment.status == PaymentStatus.PAID)
        )
    ).scalar_one()
    open_support = (
        await db.execute(
            select(func.count(SupportTicket.id)).where(SupportTicket.status == SupportStatus.OPEN)
        )
    ).scalar_one()

    starts_cnt = (
        await db.execute(
            select(func.count(func.distinct(AnalyticsEvent.user_id))).where(AnalyticsEvent.event_name == "bot_start")
        )
    ).scalar_one()
    checks_cnt = (
        await db.execute(
            select(func.count(func.distinct(AnalyticsEvent.user_id))).where(AnalyticsEvent.event_name == "free_check")
        )
    ).scalar_one()
    paid_users_cnt = (
        await db.execute(
            select(func.count(func.distinct(Payment.user_id))).where(Payment.status == PaymentStatus.PAID)
        )
    ).scalar_one()

    logs = (
        await db.execute(select(SystemLog).order_by(SystemLog.created_at.desc()).limit(10))
    ).scalars().all()

    return DashboardStats(
        total_users=int(total_users),
        active_trackings=int(active_trackings),
        total_events=int(total_events),
        paid_orders=int(paid_orders),
        refunded_orders=int(refunded_orders),
        revenue_stars=int(revenue_stars),
        revenue_rub_equivalent=int(revenue_rub),
        conversion_bot_to_check=round((checks_cnt / starts_cnt * 100), 1) if starts_cnt else 0.0,
        conversion_check_to_payment=round((paid_users_cnt / checks_cnt * 100), 1) if checks_cnt else 0.0,
        open_support_tickets=int(open_support),
        error_trackings=int(error_trackings),
        recent_logs=[
            {
                "id": log.id,
                "level": log.level,
                "component": log.component,
                "message": log.message,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    )


# 2. Users
@router.get("/users", response_model=list[UserOut])
async def list_users(db: AsyncSession = Depends(get_db)):
    users = (await db.execute(select(User).order_by(User.created_at.desc()).limit(200))).scalars().all()
    out: list[UserOut] = []
    for u in users:
        t_cnt = (await db.execute(select(func.count(TrackingTask.id)).where(TrackingTask.user_id == u.id))).scalar_one()
        p_sum = (
            await db.execute(
                select(func.coalesce(func.sum(Payment.amount_stars), 0)).where(
                    Payment.user_id == u.id, Payment.status == PaymentStatus.PAID
                )
            )
        ).scalar_one()
        out.append(
            UserOut(
                id=u.id,
                telegram_id=u.telegram_id,
                username=u.username,
                first_name=u.first_name,
                last_name=u.last_name,
                city=u.city,
                notifications_enabled=u.notifications_enabled,
                marketing_opt_in=u.marketing_opt_in,
                is_blocked=u.is_blocked,
                created_at=u.created_at,
                last_active_at=u.last_active_at,
                trackings_count=int(t_cnt),
                payments_total_stars=int(p_sum),
            )
        )
    return out


@router.patch("/users/{user_id}", response_model=UserOut)
async def update_user(user_id: int, payload: UserUpdate, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    if payload.is_blocked is not None:
        user.is_blocked = payload.is_blocked
    if payload.notifications_enabled is not None:
        user.notifications_enabled = payload.notifications_enabled
    await db.commit()
    return UserOut(
        id=user.id,
        telegram_id=user.telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        city=user.city,
        notifications_enabled=user.notifications_enabled,
        marketing_opt_in=user.marketing_opt_in,
        is_blocked=user.is_blocked,
        created_at=user.created_at,
        last_active_at=user.last_active_at,
    )


# 3. Events
@router.get("/events", response_model=list[EventOut])
async def list_events(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Event)
            .options(selectinload(Event.venue), selectinload(Event.source))
            .order_by(Event.updated_at.desc())
            .limit(200)
        )
    ).scalars().all()
    return [
        EventOut(
            id=ev.id,
            source_id=ev.source_id,
            source_code=ev.source.code if ev.source else None,
            external_id=ev.external_id,
            title=ev.title,
            artist_or_organizer=ev.artist_or_organizer,
            city=ev.city,
            venue_name=ev.venue.name if ev.venue else None,
            image_url=ev.image_url,
            official_url=ev.official_url,
            starts_at=ev.starts_at,
            min_price_rub=ev.min_price_rub,
            has_available_tickets=ev.has_available_tickets,
            is_popular=ev.is_popular,
            last_checked_at=ev.last_checked_at,
            last_check_error=ev.last_check_error,
        )
        for ev in rows
    ]


@router.patch("/events/{event_id}", response_model=EventOut)
async def update_event(event_id: int, payload: EventUpdate, db: AsyncSession = Depends(get_db)):
    ev = (
        await db.execute(
            select(Event).options(selectinload(Event.venue), selectinload(Event.source)).where(Event.id == event_id)
        )
    ).scalar_one_or_none()
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено.")
    if payload.is_popular is not None:
        ev.is_popular = payload.is_popular
    if payload.has_available_tickets is not None:
        ev.has_available_tickets = payload.has_available_tickets
    if payload.min_price_rub is not None:
        ev.min_price_rub = payload.min_price_rub
    await db.commit()
    return EventOut(
        id=ev.id,
        source_id=ev.source_id,
        source_code=ev.source.code if ev.source else None,
        external_id=ev.external_id,
        title=ev.title,
        artist_or_organizer=ev.artist_or_organizer,
        city=ev.city,
        venue_name=ev.venue.name if ev.venue else None,
        image_url=ev.image_url,
        official_url=ev.official_url,
        starts_at=ev.starts_at,
        min_price_rub=ev.min_price_rub,
        has_available_tickets=ev.has_available_tickets,
        is_popular=ev.is_popular,
        last_checked_at=ev.last_checked_at,
        last_check_error=ev.last_check_error,
    )


# 4. Monitoring
@router.get("/monitoring", response_model=list[TrackingTaskOut])
async def list_tracking_tasks(status: TrackingStatus | None = None, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(TrackingTask)
        .options(selectinload(TrackingTask.user), selectinload(TrackingTask.event), selectinload(TrackingTask.filters))
        .order_by(TrackingTask.updated_at.desc())
        .limit(200)
    )
    if status:
        stmt = stmt.where(TrackingTask.status == status)
    tasks = (await db.execute(stmt)).scalars().all()
    return [
        TrackingTaskOut(
            id=t.id,
            user_id=t.user_id,
            user_telegram_id=t.user.telegram_id if t.user else None,
            event_id=t.event_id,
            event_title=t.event.title if t.event else None,
            status=t.status,
            price_stars_snapshot=t.price_stars_snapshot,
            notifications_sent_count=t.notifications_sent_count,
            last_checked_at=t.last_checked_at,
            last_error=t.last_error,
            activated_at=t.activated_at,
            created_at=t.created_at,
            filters=(
                TrackingFilterOut(
                    quantity=t.filters.quantity,
                    max_price_per_ticket=t.filters.max_price_per_ticket,
                    category=t.filters.category,
                    sector=t.filters.sector,
                    adjacent_only=t.filters.adjacent_only,
                )
                if t.filters
                else None
            ),
        )
        for t in tasks
    ]


@router.post("/monitoring/check/{event_id}")
async def trigger_event_check(event_id: int, db: AsyncSession = Depends(get_db)):
    ev = (await db.execute(select(Event).where(Event.id == event_id))).scalar_one_or_none()
    if not ev:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено.")
    check_event_group.delay(event_id)
    return {"status": "queued", "event_id": event_id}


@router.post("/monitoring/mock-toggle/{event_id}")
async def toggle_mock_availability(
    event_id: int,
    payload: MockAvailabilityToggle,
    db: AsyncSession = Depends(get_db),
):
    """Toggle simulated ticket availability for a mock event and immediately queue a worker check."""
    ev = (
        await db.execute(select(Event).options(selectinload(Event.source)).where(Event.id == event_id))
    ).scalar_one_or_none()
    if not ev or not ev.source or ev.source.code != "mock":
        raise HTTPException(status_code=400, detail="Доступно только для демо-мероприятий (mock).")

    state = set_mock_event_state(
        external_id=ev.external_id,
        has_tickets=payload.has_tickets,
        category=payload.category,
        price_rub=payload.price_rub,
        quantity=payload.quantity,
        adjacent_available=payload.adjacent_available,
    )
    ev.has_available_tickets = payload.has_tickets
    if payload.has_tickets:
        ev.min_price_rub = payload.price_rub
    await db.commit()
    check_event_group.delay(event_id)
    return {"status": "updated_and_queued", "event_id": event_id, "state": state}


# 5. Payments & Refunds
@router.get("/payments", response_model=list[PaymentOut])
async def list_payments(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Payment).options(selectinload(Payment.user)).order_by(Payment.created_at.desc()).limit(200)
        )
    ).scalars().all()
    return [
        PaymentOut(
            id=p.id,
            user_id=p.user_id,
            user_telegram_id=p.user.telegram_id if p.user else None,
            tracking_task_id=p.tracking_task_id,
            provider=p.provider,
            currency=p.currency,
            amount_stars=p.amount_stars,
            rub_equivalent=p.rub_equivalent,
            status=p.status,
            telegram_payment_charge_id=p.telegram_payment_charge_id,
            paid_at=p.paid_at,
            created_at=p.created_at,
        )
        for p in rows
    ]


@router.post("/payments/{payment_id}/refund")
async def create_refund(payment_id: int, payload: RefundRequest, db: AsyncSession = Depends(get_db)):
    try:
        refund = await refund_stars_payment(db, payment_id, reason=payload.reason, admin_note=payload.admin_note)
        await db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "refund_id": refund.id,
        "status": refund.status,
        "amount_stars": refund.amount_stars,
        "telegram_refund_ok": refund.telegram_refund_ok,
    }


# 6. Tariffs
@router.get("/tariffs", response_model=list[TariffOut])
async def list_tariffs(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(Tariff).order_by(Tariff.id.asc()))).scalars().all()


@router.patch("/tariffs/{tariff_id}", response_model=TariffOut)
async def update_tariff(tariff_id: int, payload: TariffUpdate, db: AsyncSession = Depends(get_db)):
    tariff = (await db.execute(select(Tariff).where(Tariff.id == tariff_id))).scalar_one_or_none()
    if not tariff:
        raise HTTPException(status_code=404, detail="Тариф не найден.")
    for field_name, val in payload.model_dump(exclude_unset=True).items():
        setattr(tariff, field_name, val)
    await db.commit()
    await db.refresh(tariff)
    return tariff


# 7. Sources
@router.get("/sources", response_model=list[SourceOut])
async def list_sources(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(TicketSource).order_by(TicketSource.priority.asc()))).scalars().all()


@router.patch("/sources/{source_id}", response_model=SourceOut)
async def update_source(source_id: int, payload: SourceUpdate, db: AsyncSession = Depends(get_db)):
    src = (await db.execute(select(TicketSource).where(TicketSource.id == source_id))).scalar_one_or_none()
    if not src:
        raise HTTPException(status_code=404, detail="Источник не найден.")
    for field_name, val in payload.model_dump(exclude_unset=True).items():
        setattr(src, field_name, val)
    await db.commit()
    await db.refresh(src)
    return src


# 8. Broadcasts
@router.get("/broadcasts", response_model=list[BroadcastOut])
async def list_broadcasts(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(Broadcast).order_by(Broadcast.created_at.desc()).limit(100))).scalars().all()


@router.post("/broadcasts", response_model=BroadcastOut)
async def create_and_send_broadcast(payload: BroadcastCreate, db: AsyncSession = Depends(get_db)):
    bc = Broadcast(title=payload.title, message=payload.message, status=BroadcastStatus.QUEUED)
    db.add(bc)
    await db.commit()
    await db.refresh(bc)
    send_broadcast_task.delay(bc.id)
    return bc


# 9. Support
@router.get("/support", response_model=list[SupportTicketOut])
async def list_support(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(SupportTicket).options(selectinload(SupportTicket.user)).order_by(SupportTicket.created_at.desc()).limit(200)
        )
    ).scalars().all()
    return [
        SupportTicketOut(
            id=t.id,
            user_id=t.user_id,
            user_telegram_id=t.user.telegram_id if t.user else None,
            username=t.user.username if t.user else None,
            subject=t.subject,
            message=t.message,
            admin_reply=t.admin_reply,
            status=t.status,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in rows
    ]


@router.post("/support/{ticket_id}/reply", response_model=SupportTicketOut)
async def reply_support(ticket_id: int, payload: SupportReplyRequest, db: AsyncSession = Depends(get_db)):
    ticket = (
        await db.execute(
            select(SupportTicket).options(selectinload(SupportTicket.user)).where(SupportTicket.id == ticket_id)
        )
    ).scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено.")
    ticket.admin_reply = payload.reply
    ticket.status = payload.status
    ticket.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(ticket)

    if ticket.user:
        send_telegram_message_sync(
            telegram_id=ticket.user.telegram_id,
            text=f"💬 <b>Ответ поддержки TICKET HUNTER (#{ticket.id})</b>\n\n{payload.reply}",
        )

    return SupportTicketOut(
        id=ticket.id,
        user_id=ticket.user_id,
        user_telegram_id=ticket.user.telegram_id if ticket.user else None,
        username=ticket.user.username if ticket.user else None,
        subject=ticket.subject,
        message=ticket.message,
        admin_reply=ticket.admin_reply,
        status=ticket.status,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


# 10. Promo codes
@router.get("/promocodes", response_model=list[PromoCodeOut])
async def list_promocodes(db: AsyncSession = Depends(get_db)):
    return (await db.execute(select(PromoCode).order_by(PromoCode.created_at.desc()))).scalars().all()


@router.post("/promocodes", response_model=PromoCodeOut)
async def create_promocode(payload: PromoCodeCreate, db: AsyncSession = Depends(get_db)):
    code = payload.code.strip().upper()
    existing = (await db.execute(select(PromoCode).where(PromoCode.code == code))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Промокод с таким кодом уже существует.")
    promo = PromoCode(
        code=code,
        discount_percent=payload.discount_percent,
        max_uses=payload.max_uses,
        valid_until=payload.valid_until,
        is_active=True,
    )
    db.add(promo)
    await db.commit()
    await db.refresh(promo)
    return promo


@router.patch("/promocodes/{promo_id}", response_model=PromoCodeOut)
async def update_promocode(promo_id: int, payload: PromoCodeUpdate, db: AsyncSession = Depends(get_db)):
    promo = (await db.execute(select(PromoCode).where(PromoCode.id == promo_id))).scalar_one_or_none()
    if not promo:
        raise HTTPException(status_code=404, detail="Промокод не найден.")
    for field_name, val in payload.model_dump(exclude_unset=True).items():
        setattr(promo, field_name, val)
    await db.commit()
    await db.refresh(promo)
    return promo


# 11. Analytics
@router.get("/analytics", response_model=AnalyticsReport)
async def analytics_report(db: AsyncSession = Depends(get_db)):
    funnel: list[FunnelStep] = []
    counts: dict[str, int] = {}
    for code, label in FUNNEL_EVENTS:
        cnt = (
            await db.execute(select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event_name == code))
        ).scalar_one()
        counts[code] = int(cnt)
        funnel.append(FunnelStep(event_name=code, label=label, count=int(cnt)))

    traffic_rows = (await db.execute(select(TrafficSource).order_by(TrafficSource.created_at.desc()).limit(50))).scalars().all()
    traffic: list[TrafficMetric] = []
    for ts in traffic_rows:
        users_count = (await db.execute(select(func.count(User.id)).where(User.traffic_source_id == ts.id))).scalar_one()
        paid_stats = (
            await db.execute(
                select(
                    func.count(func.distinct(Payment.user_id)),
                    func.coalesce(func.sum(Payment.amount_stars), 0),
                    func.coalesce(func.sum(Payment.rub_equivalent), 0),
                )
                .join(User, User.id == Payment.user_id)
                .where(User.traffic_source_id == ts.id, Payment.status == PaymentStatus.PAID)
            )
        ).one()
        paid_users, stars_sum, rub_sum = int(paid_stats[0]), int(paid_stats[1]), int(paid_stats[2])
        traffic.append(
            TrafficMetric(
                utm_source=ts.utm_source or ts.raw_payload,
                utm_campaign=ts.utm_campaign or "—",
                users_count=int(users_count),
                paid_users_count=paid_users,
                revenue_stars=stars_sum,
                revenue_rub_equivalent=rub_sum,
                arpu_stars=round(stars_sum / users_count, 2) if users_count else 0.0,
            )
        )

    total_users = (await db.execute(select(func.count(User.id)))).scalar_one() or 0
    paid_total = (
        await db.execute(
            select(
                func.count(Payment.id),
                func.coalesce(func.sum(Payment.amount_stars), 0),
                func.coalesce(func.sum(Payment.rub_equivalent), 0),
            ).where(Payment.status == PaymentStatus.PAID)
        )
    ).one()
    orders_cnt, total_stars, total_rub = int(paid_total[0]), int(paid_total[1]), int(paid_total[2])
    refunds_cnt = (
        await db.execute(select(func.count(Payment.id)).where(Payment.status == PaymentStatus.REFUNDED))
    ).scalar_one()

    return AnalyticsReport(
        funnel=funnel,
        traffic=traffic,
        summary={
            "avg_check_stars": round(total_stars / orders_cnt, 1) if orders_cnt else 0.0,
            "avg_check_rub": round(total_rub / orders_cnt, 1) if orders_cnt else 0.0,
            "arpu_stars": round(total_stars / total_users, 2) if total_users else 0.0,
            "refund_rate_pct": round(refunds_cnt / (orders_cnt + refunds_cnt) * 100, 1) if (orders_cnt + refunds_cnt) else 0.0,
            "repeat_purchases": counts.get("repeat_purchase", 0),
        },
    )
