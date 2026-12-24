from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Event, Tariff, TicketSource, TrackingTask
from app.schemas import EventOut, TariffOut
from app.services.analytics import log_analytics_event

router = APIRouter(tags=["public"])


@router.get("/health")
async def health():
    return {"status": "ok", "service": "ticket-hunter-api"}


@router.get("/api/v1/tariffs", response_model=list[TariffOut])
async def list_tariffs(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Tariff).where(Tariff.is_active.is_(True)))).scalars().all()
    return rows


@router.get("/api/v1/events", response_model=list[EventOut])
async def list_public_events(q: str | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(Event).options(selectinload(Event.venue), selectinload(Event.source)).order_by(Event.is_popular.desc(), Event.starts_at.asc())
    if q:
        stmt = stmt.where(Event.title.ilike(f"%{q}%"))
    rows = (await db.execute(stmt.limit(30))).scalars().all()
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


@router.get("/api/v1/redirect/{task_id}")
async def track_and_redirect(task_id: int, db: AsyncSession = Depends(get_db)):
    """Track ticket_link_click event and redirect the user to the official ticket seller."""
    task = (
        await db.execute(
            select(TrackingTask)
            .options(selectinload(TrackingTask.event), selectinload(TrackingTask.user))
            .where(TrackingTask.id == task_id)
        )
    ).scalar_one_or_none()
    if not task or not task.event:
        raise HTTPException(status_code=404, detail="Ссылка не найдена.")

    await log_analytics_event(
        db,
        "ticket_link_click",
        user=task.user,
        event_id=task.event_id,
        tracking_task_id=task.id,
        properties={"official_url": task.event.official_url},
    )
    await db.commit()
    return RedirectResponse(url=task.event.official_url, status_code=302)


@router.get("/api/v1/legal/privacy", response_class=HTMLResponse)
async def privacy_policy():
    return HTMLResponse(
        """<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Политика конфиденциальности — TICKET HUNTER</title>
        <style>body{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;line-height:1.6;color:#111827}</style></head>
        <body><h1>Политика конфиденциальности TICKET HUNTER</h1>
        <p>Сервис TICKET HUNTER обрабатывает минимальный набор данных, необходимый для работы Telegram-бота и мониторинга билетов:
        идентификатор Telegram, имя пользователя, выбранные мероприятия, параметры фильтрации, историю уведомлений и платежей (Telegram Stars),
        а также обезличенные события аналитики воронки и источники перехода (UTM/реферальный код).</p>
        <p>Мы не храним данные банковских карт: оплата цифровых услуг осуществляется непосредственно средствами Telegram Stars.</p>
        <p>Вы можете в любой момент отключить уведомления в личном кабинете бота или обратиться в поддержку для удаления данных.</p>
        </body></html>"""
    )


@router.get("/api/v1/legal/terms", response_class=HTMLResponse)
async def terms_of_service():
    return HTMLResponse(
        """<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Условия оказания услуг — TICKET HUNTER</title>
        <style>body{font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;line-height:1.6;color:#111827}</style></head>
        <body><h1>Условия оказания услуг TICKET HUNTER</h1>
        <p>TICKET HUNTER предоставляет цифровую услугу автоматического мониторинга наличия билетов у поддерживаемых официальных продавцов
        и отправки уведомлений в Telegram при появлении билетов, соответствующих выбранным пользователем фильтрам.</p>
        <ul>
          <li>Сервис <b>не бронирует и не выкупает</b> билеты самостоятельно. Покупка осуществляется на стороне официального продавца.</li>
          <li>Наличие билетов после получения уведомления не гарантируется, так как они могут быть выкуплены другими пользователями.</li>
          <li>Услуга действует для одного выбранного мероприятия до его начала, без автопродления.</li>
          <li>Оплата производится в Telegram Stars. При невозможности оказания услуги (например, длительная недоступность источника) предусмотрен возврат Stars.</li>
        </ul></body></html>"""
    )
