from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import parse_qsl

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.adapters.base import AdapterError
from app.config import settings
from app.database import get_db
from app.models import (
    Event,
    Notification,
    Payment,
    SupportTicket,
    TrackingStatus,
    TrackingTask,
    User,
)
from app.services.analytics import get_or_create_traffic_source, log_analytics_event
from app.services.events import (
    refresh_event_availability,
    resolve_event_by_url,
    search_events_across_sources,
)
from app.services.payments import create_pending_payment
from app.services.tracking import (
    compute_discounted_stars,
    create_tracking_task,
    get_active_tariff,
    validate_promo_code,
)

router = APIRouter(prefix="/api/v1/webapp", tags=["webapp"])

TOP_CITIES: list[str] = [
    "Москва",
    "Санкт-Петербург",
    "Екатеринбург",
    "Казань",
    "Новосибирск",
]


def verify_telegram_init_data(init_data: str, bot_token: str) -> dict[str, Any]:
    """Validate Telegram WebApp initData using HMAC-SHA256 per Telegram docs."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise ValueError("Missing hash in initData")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        raise ValueError("Invalid initData signature")

    user_raw = pairs.get("user")
    if not user_raw:
        raise ValueError("Missing user object in initData")

    user_data = json.loads(user_raw)
    user_data["start_param"] = pairs.get("start_param")
    return user_data


async def get_webapp_user(
    x_telegram_init_data: Optional[str] = Header(default=None, alias="X-Telegram-Init-Data"),
    db: AsyncSession = Depends(get_db),
) -> User:
    tg_user: dict[str, Any]
    if x_telegram_init_data and settings.BOT_TOKEN:
        try:
            tg_user = verify_telegram_init_data(x_telegram_init_data, settings.BOT_TOKEN)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Недействительная подпись Telegram Mini App: {exc}",
            ) from exc
    elif settings.APP_ENV == "development":
        # Safe dev preview fallback when opening /webapp/ in a normal browser
        tg_user = {
            "id": 999000111,
            "username": "webapp_preview",
            "first_name": "Preview",
            "last_name": "User",
            "language_code": "ru",
            "start_param": "webapp_preview",
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Откройте приложение внутри Telegram.",
        )

    telegram_id = int(tg_user["id"])
    user = (await db.execute(select(User).where(User.telegram_id == telegram_id))).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if user:
        user.username = tg_user.get("username") or user.username
        user.first_name = tg_user.get("first_name") or user.first_name
        user.last_name = tg_user.get("last_name") or user.last_name
        if tg_user.get("photo_url"):
            user.avatar_url = tg_user.get("photo_url")
        user.last_active_at = now
        await db.commit()
        return user

    traffic = await get_or_create_traffic_source(db, tg_user.get("start_param") or "webapp")
    user = User(
        telegram_id=telegram_id,
        username=tg_user.get("username"),
        first_name=tg_user.get("first_name"),
        last_name=tg_user.get("last_name"),
        avatar_url=tg_user.get("photo_url"),
        language_code=tg_user.get("language_code") or "ru",
        traffic_source_id=traffic.id,
        last_active_at=now,
    )
    db.add(user)
    await db.flush()
    await log_analytics_event(
        db,
        "bot_start",
        user=user,
        properties={"via": "webapp", "start_payload": tg_user.get("start_param") or "direct"},
    )
    await db.commit()
    await db.refresh(user)
    return user


def _serialize_event(ev: Event) -> dict[str, Any]:
    return {
        "id": ev.id,
        "source_code": ev.source.code if ev.source else None,
        "source_name": ev.source.name if ev.source else None,
        "title": ev.title,
        "artist_or_organizer": ev.artist_or_organizer,
        "description": ev.description,
        "image_url": ev.image_url,
        "official_url": ev.official_url,
        "city": ev.city,
        "venue_name": ev.venue.name if ev.venue else None,
        "venue_address": ev.venue.address if ev.venue else None,
        "starts_at": ev.starts_at.isoformat() if ev.starts_at else None,
        "min_price_rub": ev.min_price_rub,
        "has_available_tickets": ev.has_available_tickets,
        "supports_categories": ev.supports_categories,
        "supports_sectors": ev.supports_sectors,
        "supports_adjacent": ev.supports_adjacent,
        "last_checked_at": ev.last_checked_at.isoformat() if ev.last_checked_at else None,
        "last_check_error": ev.last_check_error,
        "offers": [
            {
                "id": o.id,
                "category": o.category,
                "sector": o.sector,
                "price_rub": o.price_rub,
                "quantity_available": o.quantity_available,
                "is_adjacent_available": o.is_adjacent_available,
                "buy_url": o.buy_url,
            }
            for o in sorted(ev.offers or [], key=lambda x: x.price_rub)
            if o.quantity_available > 0
        ],
    }


class CityBody(BaseModel):
    city: Optional[str] = Field(default=None, max_length=80)


class NotifBody(BaseModel):
    enabled: bool


class UrlCheckBody(BaseModel):
    url: str = Field(min_length=5, max_length=512)


class PromoCheckBody(BaseModel):
    code: str = Field(min_length=1, max_length=64)


class CheckoutBody(BaseModel):
    event_id: int
    quantity: int = Field(ge=1, le=10, default=2)
    max_price_per_ticket: Optional[int] = Field(default=None, ge=100)
    category: Optional[str] = "Любая категория"
    adjacent_only: bool = False
    promo_code: Optional[str] = None


class SupportBody(BaseModel):
    message: str = Field(min_length=3, max_length=2000)


@router.get("/bootstrap")
async def bootstrap(user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    tariff = await get_active_tariff(db)
    return {
        "user": {
            "id": user.id,
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "city": user.city,
            "avatar_url": user.avatar_url,
            "notifications_enabled": user.notifications_enabled,
            "created_at": user.created_at.isoformat(),
        },
        "support_username": settings.SUPPORT_USERNAME,
        "top_cities": TOP_CITIES,
        "tariff": {
            "name": tariff.name,
            "description": tariff.description,
            "stars_price": tariff.stars_price,
            "rub_reference_price": tariff.rub_reference_price,
            "check_interval_seconds": tariff.check_interval_seconds,
        },
        "legal": {
            "privacy_url": settings.PRIVACY_POLICY_URL,
            "terms_url": settings.TERMS_OF_SERVICE_URL,
        },
    }


@router.post("/profile/city")
async def set_city(body: CityBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    cleaned = body.city.strip() if body.city else None
    user.city = cleaned or None
    await log_analytics_event(
        db,
        "city_selected",
        user=user,
        properties={"city": user.city or "all", "via": "webapp"},
    )
    await db.commit()
    return {"city": user.city}


@router.post("/profile/notifications")
async def set_notifications(body: NotifBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    user.notifications_enabled = body.enabled
    await db.commit()
    return {"notifications_enabled": user.notifications_enabled}


@router.get("/events")
async def list_events(
    q: Optional[str] = None,
    city: Optional[str] = None,
    user: User = Depends(get_webapp_user),
    db: AsyncSession = Depends(get_db),
):
    effective_city = None if city == "__all__" else (city if city is not None else user.city)
    if q and q.strip():
        await log_analytics_event(
            db, "search_start", user=user, properties={"via": "webapp", "query": q.strip(), "city": effective_city}
        )
        events, warnings = await search_events_across_sources(db, query=q.strip(), city=effective_city, limit=12)
        fallback_all = False
        if not events and effective_city:
            events, extra = await search_events_across_sources(db, query=q.strip(), city=None, limit=12)
            warnings.extend(extra)
            fallback_all = bool(events)
        if events:
            await log_analytics_event(
                db, "event_found", user=user, event_id=events[0].id, properties={"via": "webapp_search"}
            )
        await db.commit()
        return {
            "events": [_serialize_event(ev) for ev in events],
            "warnings": warnings,
            "fallback_all": fallback_all,
            "applied_city": effective_city,
        }

    stmt = (
        select(Event)
        .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
        .where(Event.is_popular.is_(True))
        .order_by(Event.starts_at.asc())
    )
    if effective_city:
        stmt = stmt.where(Event.city.ilike(f"%{effective_city}%"))
    events = (await db.execute(stmt.limit(12))).scalars().all()
    fallback_all = False
    if not events and effective_city:
        fallback_all = True
        events = (
            await db.execute(
                select(Event)
                .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
                .where(Event.is_popular.is_(True))
                .order_by(Event.starts_at.asc())
                .limit(12)
            )
        ).scalars().all()
    return {
        "events": [_serialize_event(ev) for ev in events],
        "warnings": [],
        "fallback_all": fallback_all,
        "applied_city": effective_city,
    }


@router.post("/events/check-url")
async def check_url(body: UrlCheckBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    await log_analytics_event(db, "search_start", user=user, properties={"via": "webapp_url"})
    try:
        event = await resolve_event_by_url(db, body.url.strip())
    except AdapterError as exc:
        await db.commit()
        raise HTTPException(status_code=502, detail=exc.message) from exc

    await log_analytics_event(db, "event_found", user=user, event_id=event.id, properties={"via": "webapp_url"})
    await log_analytics_event(
        db, "free_check", user=user, event_id=event.id, properties={"available": event.has_available_tickets, "via": "webapp"}
    )
    if not event.has_available_tickets:
        await log_analytics_event(db, "tickets_unavailable", user=user, event_id=event.id)
    await db.commit()
    return _serialize_event(event)


@router.post("/events/{event_id}/recheck")
async def recheck_event(event_id: int, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    try:
        event, _ = await refresh_event_availability(db, event_id)
    except AdapterError as exc:
        await db.commit()
        raise HTTPException(status_code=502, detail=exc.message) from exc

    await log_analytics_event(
        db, "free_check", user=user, event_id=event.id, properties={"available": event.has_available_tickets, "via": "webapp_recheck"}
    )
    if not event.has_available_tickets:
        await log_analytics_event(db, "tickets_unavailable", user=user, event_id=event.id)
    await db.commit()
    return _serialize_event(event)


@router.post("/promo/check")
async def check_promo(body: PromoCheckBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    tariff = await get_active_tariff(db)
    promo = await validate_promo_code(db, body.code)
    if not promo:
        raise HTTPException(status_code=404, detail="Промокод не найден или недействителен.")
    return {
        "code": promo.code,
        "discount_percent": promo.discount_percent,
        "stars_price": compute_discounted_stars(tariff.stars_price, promo),
    }


@router.post("/tracking/checkout")
async def create_checkout(body: CheckoutBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    event = (await db.execute(select(Event).where(Event.id == body.event_id))).scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено.")

    tariff = await get_active_tariff(db)
    promo = await validate_promo_code(db, body.promo_code) if body.promo_code else None

    task = await create_tracking_task(
        session=db,
        user=user,
        event_id=event.id,
        quantity=body.quantity,
        max_price_per_ticket=body.max_price_per_ticket,
        category=body.category or "Любая категория",
        adjacent_only=body.adjacent_only if event.supports_adjacent else False,
        promo_code=promo,
    )
    payment = await create_pending_payment(
        session=db,
        user=user,
        task=task,
        rub_equivalent=tariff.rub_reference_price,
        promo_code_id=promo.id if promo else None,
    )
    await log_analytics_event(
        db,
        "tracking_configured",
        user=user,
        event_id=event.id,
        tracking_task_id=task.id,
        properties={"via": "webapp", "quantity": body.quantity, "max_price": body.max_price_per_ticket},
    )
    await log_analytics_event(
        db,
        "checkout_start",
        user=user,
        event_id=event.id,
        tracking_task_id=task.id,
        properties={"via": "webapp", "amount_stars": payment.amount_stars},
    )
    await db.commit()

    invoice_link: Optional[str] = None
    if settings.BOT_TOKEN:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"https://api.telegram.org/bot{settings.BOT_TOKEN}/createInvoiceLink",
                    json={
                        "title": f"Мониторинг: {event.title[:32]}",
                        "description": f"Автоматическое отслеживание билетов ({body.quantity} шт., {body.category or 'Любая'}) до начала мероприятия.",
                        "payload": payment.invoice_payload,
                        "provider_token": "",
                        "currency": "XTR",
                        "prices": [{"label": "Автомониторинг билетов", "amount": payment.amount_stars}],
                    },
                )
                data = resp.json()
                if data.get("ok"):
                    invoice_link = data.get("result")
        except Exception:
            invoice_link = None

    return {
        "task_id": task.id,
        "payment_id": payment.id,
        "amount_stars": payment.amount_stars,
        "rub_reference_price": tariff.rub_reference_price,
        "invoice_link": invoice_link,
    }


@router.get("/trackings")
async def list_my_trackings(user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    tasks = (
        await db.execute(
            select(TrackingTask)
            .options(selectinload(TrackingTask.event), selectinload(TrackingTask.filters))
            .where(TrackingTask.user_id == user.id)
            .order_by(TrackingTask.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    return [
        {
            "id": t.id,
            "event_id": t.event_id,
            "event_title": t.event.title if t.event else "Мероприятие",
            "event_city": t.event.city if t.event else None,
            "event_image_url": t.event.image_url if t.event else None,
            "event_starts_at": t.event.starts_at.isoformat() if (t.event and t.event.starts_at) else None,
            "status": t.status.value,
            "price_stars_snapshot": t.price_stars_snapshot,
            "notifications_sent_count": t.notifications_sent_count,
            "last_checked_at": t.last_checked_at.isoformat() if t.last_checked_at else None,
            "last_error": t.last_error,
            "created_at": t.created_at.isoformat(),
            "filters": {
                "quantity": t.filters.quantity,
                "max_price_per_ticket": t.filters.max_price_per_ticket,
                "category": t.filters.category,
                "adjacent_only": t.filters.adjacent_only,
            }
            if t.filters
            else None,
        }
        for t in tasks
    ]


@router.post("/trackings/{task_id}/{action}")
async def update_tracking_action(
    task_id: int,
    action: str,
    user: User = Depends(get_webapp_user),
    db: AsyncSession = Depends(get_db),
):
    task = (
        await db.execute(select(TrackingTask).where(TrackingTask.id == task_id, TrackingTask.user_id == user.id))
    ).scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Отслеживание не найдено.")

    if action == "pause":
        task.status = TrackingStatus.PAUSED
    elif action == "resume":
        task.status = TrackingStatus.ACTIVE
        task.last_notified_hash = None
    elif action == "stop":
        task.status = TrackingStatus.COMPLETED
        task.completed_at = datetime.now(timezone.utc)
    else:
        raise HTTPException(status_code=400, detail="Неизвестное действие.")

    await db.commit()
    return {"id": task.id, "status": task.status.value}


@router.get("/cabinet")
async def get_cabinet(user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    notifications = (
        await db.execute(
            select(Notification).where(Notification.user_id == user.id).order_by(Notification.sent_at.desc()).limit(15)
        )
    ).scalars().all()
    payments = (
        await db.execute(
            select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(15)
        )
    ).scalars().all()
    tickets = (
        await db.execute(
            select(SupportTicket).where(SupportTicket.user_id == user.id).order_by(SupportTicket.created_at.desc()).limit(15)
        )
    ).scalars().all()
    return {
        "notifications": [
            {"id": n.id, "title": n.title, "delivered": n.delivered, "sent_at": n.sent_at.isoformat()}
            for n in notifications
        ],
        "payments": [
            {
                "id": p.id,
                "amount_stars": p.amount_stars,
                "status": p.status.value,
                "created_at": p.created_at.isoformat(),
            }
            for p in payments
        ],
        "support_tickets": [
            {
                "id": s.id,
                "message": s.message,
                "admin_reply": s.admin_reply,
                "status": s.status.value,
                "created_at": s.created_at.isoformat(),
            }
            for s in tickets
        ],
    }


@router.post("/support")
async def create_support(body: SupportBody, user: User = Depends(get_webapp_user), db: AsyncSession = Depends(get_db)):
    ticket = SupportTicket(user_id=user.id, subject="Обращение из Mini App", message=body.message.strip())
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return {"id": ticket.id, "status": ticket.status.value, "message": ticket.message}
