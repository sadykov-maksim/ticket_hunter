from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.adapters.base import AdapterError, EventSnapshot
from app.adapters.registry import get_adapter, resolve_adapter_by_url
from app.models import (
    Event,
    SourceHealthStatus,
    SystemLog,
    TicketOffer,
    TicketSource,
    Venue,
)
from app.services.matching import compute_offer_hash


async def upsert_event_snapshot(session: AsyncSession, snapshot: EventSnapshot) -> Event:
    source = (
        await session.execute(select(TicketSource).where(TicketSource.code == snapshot.source_code))
    ).scalar_one_or_none()
    if not source:
        raise AdapterError(f"Источник '{snapshot.source_code}' не зарегистрирован в базе данных.", retryable=False)

    venue_id: Optional[int] = None
    if snapshot.venue_name and snapshot.city:
        venue = (
            await session.execute(
                select(Venue).where(Venue.name == snapshot.venue_name, Venue.city == snapshot.city)
            )
        ).scalar_one_or_none()
        if not venue:
            venue = Venue(
                name=snapshot.venue_name,
                city=snapshot.city,
                address=snapshot.venue_address,
            )
            session.add(venue)
            await session.flush()
        venue_id = venue.id

    now = datetime.now(timezone.utc)
    event = (
        await session.execute(
            select(Event).where(Event.source_id == source.id, Event.external_id == snapshot.external_id)
        )
    ).scalar_one_or_none()

    if not event:
        event = Event(
            source_id=source.id,
            external_id=snapshot.external_id,
            venue_id=venue_id,
            title=snapshot.title,
            artist_or_organizer=snapshot.artist_or_organizer,
            description=snapshot.description,
            image_url=snapshot.image_url,
            official_url=snapshot.official_url,
            city=snapshot.city,
            starts_at=snapshot.starts_at,
            ends_at=snapshot.ends_at,
            min_price_rub=snapshot.min_price_rub,
            has_available_tickets=snapshot.has_available_tickets,
            supports_categories=snapshot.supports_categories,
            supports_sectors=snapshot.supports_sectors,
            supports_adjacent=snapshot.supports_adjacent,
            last_checked_at=now,
            last_check_error=None,
        )
        session.add(event)
        await session.flush()
    else:
        event.venue_id = venue_id or event.venue_id
        event.title = snapshot.title
        event.artist_or_organizer = snapshot.artist_or_organizer or event.artist_or_organizer
        event.description = snapshot.description or event.description
        event.image_url = snapshot.image_url or event.image_url
        event.official_url = snapshot.official_url
        event.city = snapshot.city or event.city
        event.starts_at = snapshot.starts_at or event.starts_at
        event.ends_at = snapshot.ends_at or event.ends_at
        event.min_price_rub = snapshot.min_price_rub
        event.has_available_tickets = snapshot.has_available_tickets
        event.supports_categories = snapshot.supports_categories
        event.supports_sectors = snapshot.supports_sectors
        event.supports_adjacent = snapshot.supports_adjacent
        event.last_checked_at = now
        event.last_check_error = None

    # Replace current active offer snapshot
    await session.execute(delete(TicketOffer).where(TicketOffer.event_id == event.id))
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

    source.health_status = SourceHealthStatus.OK
    source.last_checked_at = now
    source.last_error = None
    await session.flush()
    return event


async def search_events_across_sources(
    session: AsyncSession,
    query: str,
    city: Optional[str] = None,
    limit: int = 8,
) -> tuple[list[Event], list[str]]:
    """Search local DB and enabled external adapters. Returns (events, warnings)."""
    q = (query or "").strip()
    c = (city or "").strip()
    warnings: list[str] = []

    enabled_sources = (
        await session.execute(
            select(TicketSource).where(TicketSource.is_enabled.is_(True)).order_by(TicketSource.priority.asc())
        )
    ).scalars().all()

    found_ids: set[int] = set()
    results: list[Event] = []

    for src in enabled_sources:
        adapter = get_adapter(src.code)
        if not adapter:
            continue
        try:
            snapshots = await adapter.search_events(query=q, city=c or None, limit=limit)
            for snap in snapshots:
                ev = await upsert_event_snapshot(session, snap)
                if ev.id not in found_ids:
                    found_ids.add(ev.id)
                    results.append(ev)
        except AdapterError as exc:
            src.health_status = SourceHealthStatus.ERROR
            src.last_error = exc.message
            warnings.append(f"{src.name}: {exc.message}")
            session.add(
                SystemLog(
                    level="WARNING",
                    component=f"adapter:{src.code}",
                    message=f"Search failed: {exc.message}",
                    meta_json={"query": q, "city": c or None},
                )
            )

    # Also match already cached events in DB
    if q or c:
        stmt = select(Event).options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
        if q:
            pattern = f"%{q}%"
            stmt = stmt.where(
                or_(
                    Event.title.ilike(pattern),
                    Event.artist_or_organizer.ilike(pattern),
                    Event.city.ilike(pattern),
                )
            )
        if c:
            stmt = stmt.where(Event.city.ilike(f"%{c}%"))
        cached = (await session.execute(stmt.limit(limit))).scalars().all()
        for ev in cached:
            if ev.id not in found_ids:
                found_ids.add(ev.id)
                results.append(ev)

    if results:
        ids = [e.id for e in results[:limit]]
        hydrated = (
            await session.execute(
                select(Event)
                .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
                .where(Event.id.in_(ids))
            )
        ).scalars().all()
        order = {eid: idx for idx, eid in enumerate(ids)}
        hydrated.sort(key=lambda e: order.get(e.id, 999))
        return hydrated, warnings

    return [], warnings


async def resolve_event_by_url(session: AsyncSession, url: str) -> Event:
    adapter = resolve_adapter_by_url(url)
    if not adapter:
        raise AdapterError(
            "Этот билетный оператор пока не поддерживается. Поддерживаются ссылки demo.tickethunter.local и Timepad (при наличии API-токена).",
            status_code=400,
            retryable=False,
        )

    source = (
        await session.execute(select(TicketSource).where(TicketSource.code == adapter.source_code))
    ).scalar_one_or_none()
    if source and not source.is_enabled:
        raise AdapterError(
            f"Источник {source.name} сейчас отключён администратором. {source.notes or ''}".strip(),
            status_code=503,
            retryable=False,
        )

    try:
        snapshot = await adapter.fetch_event_by_url(url)
    except AdapterError as exc:
        if source:
            source.health_status = SourceHealthStatus.ERROR
            source.last_error = exc.message
        session.add(
            SystemLog(
                level="ERROR",
                component=f"adapter:{adapter.source_code}",
                message=exc.message,
                meta_json={"url": url},
            )
        )
        raise

    event = await upsert_event_snapshot(session, snapshot)
    return (
        await session.execute(
            select(Event)
            .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
            .where(Event.id == event.id)
        )
    ).scalar_one()


async def refresh_event_availability(session: AsyncSession, event_id: int) -> tuple[Event, Optional[EventSnapshot]]:
    event = (
        await session.execute(
            select(Event)
            .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
            .where(Event.id == event_id)
        )
    ).scalar_one()

    adapter = get_adapter(event.source.code)
    if not adapter:
        raise AdapterError(f"Адаптер для {event.source.code} не найден.", retryable=False)

    try:
        snapshot = await adapter.fetch_event_by_id(event.external_id)
    except AdapterError as exc:
        event.last_checked_at = datetime.now(timezone.utc)
        event.last_check_error = exc.message
        event.source.health_status = SourceHealthStatus.ERROR
        event.source.last_error = exc.message
        raise

    await upsert_event_snapshot(session, snapshot)
    refreshed = (
        await session.execute(
            select(Event)
            .options(selectinload(Event.venue), selectinload(Event.source), selectinload(Event.offers))
            .where(Event.id == event_id)
        )
    ).scalar_one()
    return refreshed, snapshot
