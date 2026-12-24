from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.adapters.base import AdapterError
from app.database import AsyncSessionLocal
from app.models import Event
from app.services.analytics import log_analytics_event
from app.services.events import refresh_event_availability, resolve_event_by_url, search_events_across_sources
from bot.db_helpers import ensure_user
from bot.keyboards import (
    back_to_menu_button,
    back_to_menu_keyboard,
    cancel_to_menu_keyboard,
    event_card_keyboard,
)
from bot.states import SearchStates
from bot.texts import format_event_card, format_rub

router = Router(name="search")
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


async def _send_event_card(target: Message | CallbackQuery, event: Event) -> None:
    caption = format_event_card(event)
    markup = event_card_keyboard(event)
    msg = target.message if isinstance(target, CallbackQuery) else target

    if event.image_url:
        try:
            await msg.answer_photo(photo=event.image_url, caption=caption, reply_markup=markup, parse_mode="HTML")
            return
        except Exception:
            pass
    await msg.answer(caption, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data.in_({"menu_search", "new_search"}))
async def cb_menu_search(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SearchStates.waiting_query)
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        city = user.city
        await log_analytics_event(session, "search_start", user=user, properties={"mode": "text", "city": city})
        await session.commit()

    hint = f" (приоритет: <b>{city}</b>)" if city else ""
    await callback.message.answer(
        f"🔍 Введите название мероприятия, исполнителя или город{hint}\n"
        "Например: <i>фестиваль</i>, <i>рок</i>, <i>хип-хоп</i>:",
        reply_markup=cancel_to_menu_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "menu_check_url")
async def cb_menu_check_url(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SearchStates.waiting_url)
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        await log_analytics_event(session, "search_start", user=user, properties={"mode": "url"})
        await session.commit()

    await callback.message.answer(
        "🔗 Отправьте ссылку на страницу мероприятия у поддерживаемого билетного оператора.\n\n"
        "Для теста можно использовать ссылку:\n"
        "<code>https://demo.tickethunter.local/events/mock-ekb-concert</code>",
        reply_markup=cancel_to_menu_keyboard(),
        parse_mode="HTML",
    )


async def _send_popular(target: Message | CallbackQuery, tg_user, force_all: bool = False) -> None:
    msg = target.message if isinstance(target, CallbackQuery) else target
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, tg_user)
        user_city = None if force_all else user.city
        stmt = (
            select(Event)
            .options(selectinload(Event.venue))
            .where(Event.is_popular.is_(True))
            .order_by(Event.starts_at.asc())
        )
        if user_city:
            stmt = stmt.where(Event.city.ilike(f"%{user_city}%"))
        events = (await session.execute(stmt.limit(8))).scalars().all()
        fallback_all = False
        if not events and user_city:
            fallback_all = True
            events = (
                await session.execute(
                    select(Event)
                    .options(selectinload(Event.venue))
                    .where(Event.is_popular.is_(True))
                    .order_by(Event.starts_at.asc())
                    .limit(8)
                )
            ).scalars().all()
        await session.commit()

    if not events:
        await msg.answer(
            "Пока нет популярных мероприятий. Попробуйте поиск или проверку по ссылке.",
            reply_markup=back_to_menu_keyboard(),
        )
        return

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{'✅' if ev.has_available_tickets else '🔴'} {ev.title} ({ev.city or '—'}) • от {format_rub(ev.min_price_rub)}",
                callback_data=f"recheck:{ev.id}",
            )
        ]
        for ev in events
    ]
    if user_city and not fallback_all:
        buttons.append([InlineKeyboardButton(text="🌍 Показать все города", callback_data="show_popular_all")])
    buttons.append(
        [
            InlineKeyboardButton(text="📍 Сменить город", callback_data="open_city_select"),
            back_to_menu_button(),
        ]
    )

    if fallback_all:
        header = (
            f"🔥 <b>Популярные мероприятия</b>\n"
            f"В городе <b>{user_city}</b> пока нет событий — показываю популярные в других городах:"
        )
    elif user_city:
        header = f"🔥 <b>Популярные мероприятия — {user_city}</b>\nВыберите событие для бесплатной проверки:"
    else:
        header = "🔥 <b>Популярные мероприятия (все города)</b>\nВыберите событие для бесплатной проверки:"

    await msg.answer(header, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")


@router.callback_query(F.data == "show_popular")
async def cb_show_popular(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await _send_popular(callback, callback.from_user, force_all=False)


@router.callback_query(F.data == "show_popular_all")
async def cb_show_popular_all(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await _send_popular(callback, callback.from_user, force_all=True)


@router.message(SearchStates.waiting_url)
async def handle_url_input(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    match = URL_RE.search(text)
    if not match:
        await message.answer(
            "Пожалуйста, отправьте корректную ссылку, начинающуюся с http:// или https://",
            reply_markup=cancel_to_menu_keyboard(),
        )
        return

    url = match.group(0)
    await state.clear()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, message.from_user)
        try:
            event = await resolve_event_by_url(session, url)
        except AdapterError as exc:
            await session.commit()
            await message.answer(
                f"⚠️ <b>Ошибка проверки источника</b>\n\n{exc.message}\n\n"
                "Это не означает, что билеты закончились — данные временно недоступны.",
                reply_markup=back_to_menu_keyboard(),
                parse_mode="HTML",
            )
            return

        await log_analytics_event(session, "event_found", user=user, event_id=event.id, properties={"via": "url"})
        await log_analytics_event(
            session, "free_check", user=user, event_id=event.id, properties={"available": event.has_available_tickets}
        )
        if not event.has_available_tickets:
            await log_analytics_event(session, "tickets_unavailable", user=user, event_id=event.id)
        await session.commit()

    await _send_event_card(message, event)


@router.message(SearchStates.waiting_query)
async def handle_search_query(message: Message, state: FSMContext) -> None:
    query = (message.text or "").strip()
    if URL_RE.search(query):
        await handle_url_input(message, state)
        return

    await state.clear()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, message.from_user)
        user_city = user.city
        events, warnings = await search_events_across_sources(session, query=query, city=user_city, limit=6)
        fallback_all = False
        if not events and user_city:
            events, extra_warnings = await search_events_across_sources(session, query=query, city=None, limit=6)
            warnings.extend(extra_warnings)
            fallback_all = bool(events)
        if events:
            await log_analytics_event(
                session,
                "event_found",
                user=user,
                event_id=events[0].id,
                properties={"via": "search", "query": query, "city": user_city, "fallback_all": fallback_all},
            )
        await session.commit()

    if not events:
        warn_text = ("\n\n⚠️ " + "\n⚠️ ".join(warnings)) if warnings else ""
        await message.answer(
            f"По запросу «{query}» ничего не найдено.{warn_text}\n\n"
            "Попробуйте другой запрос или отправьте прямую ссылку на мероприятие.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(text="🔍 Повторить поиск", callback_data="menu_search"),
                        InlineKeyboardButton(text="🔗 Проверить по ссылке", callback_data="menu_check_url"),
                    ],
                    [back_to_menu_button()],
                ]
            ),
        )
        return

    if len(events) == 1:
        async with AsyncSessionLocal() as session:
            user, _ = await ensure_user(session, message.from_user)
            ev = events[0]
            await log_analytics_event(
                session, "free_check", user=user, event_id=ev.id, properties={"available": ev.has_available_tickets}
            )
            if not ev.has_available_tickets:
                await log_analytics_event(session, "tickets_unavailable", user=user, event_id=ev.id)
            await session.commit()
        if fallback_all and user_city:
            await message.answer(
                f"ℹ️ В городе <b>{user_city}</b> совпадений нет, показываю результат по всем городам:",
                parse_mode="HTML",
            )
        await _send_event_card(message, events[0])
        return

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{'✅' if ev.has_available_tickets else '🔴'} {ev.title} • {ev.city or '—'}",
                callback_data=f"recheck:{ev.id}",
            )
        ]
        for ev in events
    ]
    buttons.append([InlineKeyboardButton(text="🔍 Новый поиск", callback_data="menu_search"), back_to_menu_button()])
    city_note = (
        f"\nВ городе <b>{user_city}</b> не найдено — показаны результаты по всем городам:"
        if fallback_all and user_city
        else (f" (город: {user_city})" if user_city else "")
    )
    await message.answer(
        f"Найдено мероприятий по запросу «{query}»: <b>{len(events)}</b>{city_note}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("recheck:"))
async def cb_recheck_event(callback: CallbackQuery) -> None:
    await callback.answer("Проверяем наличие…")
    event_id = int(callback.data.split(":", 1)[1])
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        try:
            event, _ = await refresh_event_availability(session, event_id)
        except AdapterError as exc:
            await session.commit()
            await callback.message.answer(
                f"⚠️ <b>Ошибка проверки источника</b>\n\n{exc.message}\n\n"
                "Билеты могут быть в продаже — источник сейчас не отвечает.",
                reply_markup=back_to_menu_keyboard(),
                parse_mode="HTML",
            )
            return

        await log_analytics_event(
            session,
            "free_check",
            user=user,
            event_id=event.id,
            properties={"available": event.has_available_tickets, "recheck": True},
        )
        if not event.has_available_tickets:
            await log_analytics_event(session, "tickets_unavailable", user=user, event_id=event.id)
        await session.commit()

    await _send_event_card(callback, event)
