from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from app.adapters.base import AdapterError
from app.adapters.registry import get_adapter
from app.config import settings
from app.database import SyncSessionLocal
from app.models import (
    AnalyticsEvent,
    Broadcast,
    BroadcastStatus,
    Event,
    Notification,
    SourceHealthStatus,
    SystemLog,
    TicketOffer,
    TrackingStatus,
    TrackingTask,
    User,
)
from app.services.matching import (
    FilterCriteria,
    compute_offer_hash,
    find_matching_offers,
    should_notify,
)
from app.services.notifications import format_tickets_found_message, send_telegram_message_sync
from app.worker.celery_app import celery_app


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@celery_app.task(name="app.worker.tasks.expire_started_events")
def expire_started_events() -> dict:
    """Automatically complete monitoring tasks for events that have already started."""
    now = datetime.now(timezone.utc)
    completed = 0
    with SyncSessionLocal() as session:
        tasks = (
            session.execute(
                select(TrackingTask)
                .options(selectinload(TrackingTask.event))
                .where(
                    TrackingTask.status.in_(
                        [TrackingStatus.ACTIVE, TrackingStatus.TICKETS_FOUND, TrackingStatus.SOURCE_ERROR]
                    )
                )
            )
            .scalars()
            .all()
        )
        for task in tasks:
            if task.event and task.event.starts_at and _as_utc(task.event.starts_at) <= now:
                task.status = TrackingStatus.COMPLETED
                task.completed_at = now
                completed += 1
        if completed:
            session.add(
                SystemLog(
                    level="INFO",
                    component="worker:expire",
                    message=f"Completed {completed} tracking tasks for started events",
                )
            )
        session.commit()
    return {"completed": completed}


@celery_app.task(name="app.worker.tasks.monitor_active_events")
def monitor_active_events() -> dict:
    """Group active tracking tasks by event_id and dispatch one operator check per event."""
    now = datetime.now(timezone.utc)
    dispatched: list[int] = []

    with SyncSessionLocal() as session:
        tasks = (
            session.execute(
                select(TrackingTask)
                .options(selectinload(TrackingTask.event).selectinload(Event.source))
                .where(
                    TrackingTask.status.in_(
                        [TrackingStatus.ACTIVE, TrackingStatus.TICKETS_FOUND, TrackingStatus.SOURCE_ERROR]
                    )
                )
            )
            .scalars()
            .all()
        )

        # Coalesce by event_id so N users watching the same event cause only 1 API call
        events_by_id: dict[int, Event] = {}
        for task in tasks:
            ev = task.event
            if not ev:
                continue
            if ev.starts_at and _as_utc(ev.starts_at) <= now:
                continue
            events_by_id[ev.id] = ev

        for event_id, ev in events_by_id.items():
            interval = ev.source.check_interval_seconds if ev.source else settings.DEFAULT_CHECK_INTERVAL_SECONDS
            if ev.last_checked_at is not None:
                elapsed = (now - _as_utc(ev.last_checked_at)).total_seconds()
                if elapsed < max(30, interval - 2):
                    continue
            check_event_group.delay(event_id)
            dispatched.append(event_id)

    return {"dispatched_events": dispatched}


@celery_app.task(
    name="app.worker.tasks.check_event_group",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=120,
    max_retries=2,
)
def check_event_group(event_id: int) -> dict:
    """Check one event against its operator adapter and notify all matching users without duplicates."""
    now = datetime.now(timezone.utc)
    notified_count = 0

    with SyncSessionLocal() as session:
        event = (
            session.execute(
                select(Event)
                .options(selectinload(Event.source))
                .where(Event.id == event_id)
            )
            .scalar_one_or_none()
        )
        if not event or not event.source:
            return {"status": "skipped", "reason": "event_or_source_missing"}

        tasks = (
            session.execute(
                select(TrackingTask)
                .options(selectinload(TrackingTask.user), selectinload(TrackingTask.filters))
                .where(
                    TrackingTask.event_id == event_id,
                    TrackingTask.status.in_(
                        [TrackingStatus.ACTIVE, TrackingStatus.TICKETS_FOUND, TrackingStatus.SOURCE_ERROR]
                    ),
                )
            )
            .scalars()
            .all()
        )
        if not tasks:
            return {"status": "skipped", "reason": "no_active_tasks"}

        adapter = get_adapter(event.source.code)
        if not adapter or not event.source.is_enabled:
            err_msg = f"Источник {event.source.name} отключён или адаптер недоступен."
            event.last_checked_at = now
            event.last_check_error = err_msg
            for task in tasks:
                task.status = TrackingStatus.SOURCE_ERROR
                task.last_checked_at = now
                task.last_error = err_msg
            session.add(
                SystemLog(level="WARNING", component="worker:monitor", message=err_msg, meta_json={"event_id": event_id})
            )
            session.commit()
            return {"status": "source_error", "error": err_msg}

        try:
            snapshot = asyncio.run(adapter.fetch_event_by_id(event.external_id))
        except AdapterError as exc:
            event.last_checked_at = now
            event.last_check_error = exc.message
            event.source.health_status = SourceHealthStatus.ERROR
            event.source.last_checked_at = now
            event.source.last_error = exc.message
            for task in tasks:
                task.status = TrackingStatus.SOURCE_ERROR
                task.last_checked_at = now
                task.last_error = exc.message
            session.add(
                SystemLog(
                    level="ERROR",
                    component=f"worker:{event.source.code}",
                    message=exc.message,
                    meta_json={"event_id": event_id, "external_id": event.external_id},
                )
            )
            session.commit()
            return {"status": "source_error", "error": exc.message}

        # Update event & offers snapshot
        event.has_available_tickets = snapshot.has_available_tickets
        event.min_price_rub = snapshot.min_price_rub
        event.last_checked_at = now
        event.last_check_error = None
        event.source.health_status = SourceHealthStatus.OK
        event.source.last_checked_at = now
        event.source.last_error = None

        session.execute(delete(TicketOffer).where(TicketOffer.event_id == event.id))
        for offer in snapshot.offers:
            session.add(
                TicketOffer(
                    event_id=event.id,
                    external_offer_id=offer.external_offer_id,
                    category=offer.category,
                    sector=offer.sector,
                    price_rub=offer.price_rub,
                    quantity_available=offer.quantity_available,
                    is_adjacent_available=offer.is_adjacent_available,
                    buy_url=offer.buy_url,
                    is_active=offer.quantity_available > 0,
                    snapshot_hash=compute_offer_hash(offer),
                    seen_at=now,
                )
            )

        for task in tasks:
            task.last_checked_at = now
            task.last_error = None
            if task.status == TrackingStatus.SOURCE_ERROR:
                task.status = TrackingStatus.ACTIVE

            flt = task.filters
            criteria = FilterCriteria(
                quantity=flt.quantity if flt else 1,
                max_price_per_ticket=flt.max_price_per_ticket if flt else None,
                category=flt.category if flt else None,
                sector=flt.sector if flt else None,
                adjacent_only=flt.adjacent_only if flt else False,
            )

            matched = find_matching_offers(snapshot.offers, criteria)
            if not matched:
                # Clear last_notified_hash when sold out again so future restocks trigger a fresh alert
                if task.last_notified_hash:
                    task.last_notified_hash = None
                continue

            do_notify, match_hash = should_notify(task.last_notified_hash, matched)
            if not do_notify or not task.user or not task.user.notifications_enabled:
                continue

            best = matched[0]
            text = format_tickets_found_message(
                event_title=event.title,
                city=event.city,
                category=best.category,
                quantity=criteria.quantity,
                price_per_ticket=best.price_rub,
                sector=best.sector,
            )
            base_redirect = settings.EVENT_REDIRECT_BASE_URL.rstrip("/")
            if "localhost" in base_redirect or "127.0.0.1" in base_redirect:
                buy_button_url = best.buy_url
            else:
                buy_button_url = f"{base_redirect}/{task.id}"
            reply_markup = {
                "inline_keyboard": [
                    [{"text": "🎟 Перейти к покупке", "url": buy_button_url}],
                    [
                        {"text": "▶️ Продолжить отслеживание", "callback_data": f"track_continue:{task.id}"},
                        {"text": "⏹ Остановить", "callback_data": f"track_stop:{task.id}"},
                    ],
                ]
            }

            delivered, send_err = send_telegram_message_sync(
                telegram_id=task.user.telegram_id,
                text=text,
                reply_markup=reply_markup,
            )

            session.add(
                Notification(
                    user_id=task.user.id,
                    tracking_task_id=task.id,
                    offer_hash=match_hash,
                    notification_type="tickets_found",
                    title=f"Билеты найдены: {event.title}",
                    body=text,
                    payload_json={
                        "category": best.category,
                        "sector": best.sector,
                        "price_rub": best.price_rub,
                        "quantity": criteria.quantity,
                        "buy_url": best.buy_url,
                    },
                    delivered=delivered,
                    error_message=send_err,
                    sent_at=now,
                )
            )
            session.add(
                AnalyticsEvent(
                    user_id=task.user.id,
                    event_id=event.id,
                    tracking_task_id=task.id,
                    traffic_source_id=task.user.traffic_source_id,
                    event_name="tickets_found",
                    properties_json={"price_rub": best.price_rub, "category": best.category, "delivered": delivered},
                )
            )
            task.status = TrackingStatus.TICKETS_FOUND
            task.last_notified_hash = match_hash
            task.notifications_sent_count += 1
            notified_count += 1

        session.commit()

    return {"status": "ok", "event_id": event_id, "notified": notified_count}


@celery_app.task(name="app.worker.tasks.send_broadcast_task")
def send_broadcast_task(broadcast_id: int) -> dict:
    now = datetime.now(timezone.utc)
    sent = 0
    failed = 0
    with SyncSessionLocal() as session:
        bc = session.execute(select(Broadcast).where(Broadcast.id == broadcast_id)).scalar_one_or_none()
        if not bc:
            return {"status": "not_found"}

        users = (
            session.execute(
                select(User).where(User.marketing_opt_in.is_(True), User.is_blocked.is_(False))
            )
            .scalars()
            .all()
        )
        bc.recipients_count = len(users)
        text = f"<b>{bc.title}</b>\n\n{bc.message}"
        for user in users:
            ok, _ = send_telegram_message_sync(user.telegram_id, text)
            if ok:
                sent += 1
            else:
                failed += 1
        bc.sent_count = sent
        bc.failed_count = failed
        bc.status = BroadcastStatus.SENT
        bc.sent_at = now
        session.commit()
    return {"status": "sent", "sent": sent, "failed": failed}
