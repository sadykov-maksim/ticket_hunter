from __future__ import annotations

from typing import Optional

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, LabeledPrice, Message
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import AsyncSessionLocal
from app.models import Event, TrackingStatus, TrackingTask
from app.services.analytics import log_analytics_event
from app.services.payments import create_pending_payment
from app.services.tracking import (
    compute_discounted_stars,
    create_tracking_task,
    get_active_tariff,
    validate_promo_code,
)
from bot.db_helpers import ensure_user
from bot.keyboards import back_to_menu_keyboard, filter_config_keyboard
from bot.states import FilterStates
from bot.texts import format_filter_summary

router = Router(name="tracking")

CATEGORIES = ["Любая категория", "Танцпол", "Фан-зона", "Сидячие места", "VIP"]


async def _get_filter_state(state: FSMContext, event_id: int) -> dict:
    data = await state.get_data()
    if data.get("event_id") != event_id:
        data = {
            "event_id": event_id,
            "quantity": 2,
            "max_price": 5000,
            "category": "Любая категория",
            "adjacent_only": False,
            "promo_code": None,
        }
        await state.update_data(**data)
    return data


async def _render_filter_panel(target: CallbackQuery | Message, state: FSMContext, event_id: int) -> None:
    flt = await _get_filter_state(state, event_id)
    async with AsyncSessionLocal() as session:
        event = (
            await session.execute(select(Event).options(selectinload(Event.venue)).where(Event.id == event_id))
        ).scalar_one_or_none()
        if not event:
            msg = target.message if isinstance(target, CallbackQuery) else target
            await msg.answer("Мероприятие не найдено.")
            return
        tariff = await get_active_tariff(session)
        promo = await validate_promo_code(session, flt["promo_code"]) if flt.get("promo_code") else None
        stars = compute_discounted_stars(tariff.stars_price, promo)

    text = format_filter_summary(
        event_title=event.title,
        quantity=flt["quantity"],
        max_price=flt["max_price"],
        category=flt["category"],
        adjacent_only=flt["adjacent_only"] if event.supports_adjacent else False,
        stars_price=stars,
        rub_ref=tariff.rub_reference_price,
        promo_code=promo.code if promo else None,
    )
    markup = filter_config_keyboard(
        event_id=event.id,
        quantity=flt["quantity"],
        max_price=flt["max_price"],
        category=flt["category"],
        adjacent_only=flt["adjacent_only"],
        supports_categories=event.supports_categories,
        supports_adjacent=event.supports_adjacent,
        stars_price=stars,
    )
    if isinstance(target, CallbackQuery):
        try:
            await target.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
        except Exception:
            await target.message.answer(text, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data.startswith("setup_track:"))
async def cb_setup_track(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    event_id = int(callback.data.split(":", 1)[1])
    await state.update_data(
        event_id=event_id,
        quantity=2,
        max_price=5000,
        category="Любая категория",
        adjacent_only=False,
        promo_code=None,
    )
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        await log_analytics_event(session, "offer_view", user=user, event_id=event_id)
        await session.commit()

    await _render_filter_panel(callback, state, event_id)


@router.callback_query(F.data.startswith("flt_qty:"))
async def cb_flt_qty(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    _, event_id_s, qty_s = callback.data.split(":")
    await state.update_data(quantity=int(qty_s))
    await _render_filter_panel(callback, state, int(event_id_s))


@router.callback_query(F.data.startswith("flt_price:"))
async def cb_flt_price(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    _, event_id_s, price_s = callback.data.split(":")
    price: Optional[int] = int(price_s) or None
    await state.update_data(max_price=price)
    await _render_filter_panel(callback, state, int(event_id_s))


@router.callback_query(F.data.startswith("flt_cat:"))
async def cb_flt_cat(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    _, event_id_s, idx_s = callback.data.split(":")
    idx = int(idx_s)
    cat = CATEGORIES[idx] if 0 <= idx < len(CATEGORIES) else "Любая категория"
    await state.update_data(category=cat)
    await _render_filter_panel(callback, state, int(event_id_s))


@router.callback_query(F.data.startswith("flt_adj:"))
async def cb_flt_adj(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    event_id = int(callback.data.split(":", 1)[1])
    flt = await _get_filter_state(state, event_id)
    await state.update_data(adjacent_only=not flt.get("adjacent_only", False))
    await _render_filter_panel(callback, state, event_id)


@router.callback_query(F.data.startswith("flt_custom_price:"))
async def cb_flt_custom_price(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    event_id = int(callback.data.split(":", 1)[1])
    await state.update_data(event_id=event_id)
    await state.set_state(FilterStates.waiting_custom_price)
    await callback.message.answer("Введите максимальную цену за 1 билет в рублях (число, например <code>6500</code>):", parse_mode="HTML")


@router.message(FilterStates.waiting_custom_price)
async def handle_custom_price(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").replace(" ", "").replace("₽", "").strip()
    if not raw.isdigit() or int(raw) < 100:
        await message.answer("Введите корректную сумму в рублях (минимум 100).")
        return
    data = await state.get_data()
    event_id = int(data["event_id"])
    await state.update_data(max_price=int(raw))
    await state.set_state(None)
    await _render_filter_panel(message, state, event_id)


@router.callback_query(F.data.startswith("flt_promo:"))
async def cb_flt_promo(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    event_id = int(callback.data.split(":", 1)[1])
    await state.update_data(event_id=event_id)
    await state.set_state(FilterStates.waiting_promo)
    await callback.message.answer("Введите промокод (например: <code>HUNTER15</code>):", parse_mode="HTML")


@router.message(FilterStates.waiting_promo)
async def handle_promo_input(message: Message, state: FSMContext) -> None:
    code = (message.text or "").strip().upper()
    data = await state.get_data()
    event_id = int(data["event_id"])
    async with AsyncSessionLocal() as session:
        promo = await validate_promo_code(session, code)
    await state.set_state(None)
    if not promo:
        await message.answer("Промокод не найден или недействителен.")
    else:
        await state.update_data(promo_code=promo.code)
        await message.answer(f"🎁 Промокод <b>{promo.code}</b> применён (−{promo.discount_percent}%).", parse_mode="HTML")
    await _render_filter_panel(message, state, event_id)


@router.callback_query(F.data.startswith("pay_stars:"))
async def cb_pay_stars(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    event_id = int(callback.data.split(":", 1)[1])
    flt = await _get_filter_state(state, event_id)

    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        event = (await session.execute(select(Event).where(Event.id == event_id))).scalar_one_or_none()
        if not event:
            await callback.message.answer("Мероприятие не найдено.")
            return

        tariff = await get_active_tariff(session)
        promo = await validate_promo_code(session, flt["promo_code"]) if flt.get("promo_code") else None

        task = await create_tracking_task(
            session=session,
            user=user,
            event_id=event.id,
            quantity=flt["quantity"],
            max_price_per_ticket=flt["max_price"],
            category=flt["category"],
            adjacent_only=flt["adjacent_only"] if event.supports_adjacent else False,
            promo_code=promo,
        )
        payment = await create_pending_payment(
            session=session,
            user=user,
            task=task,
            rub_equivalent=tariff.rub_reference_price,
            promo_code_id=promo.id if promo else None,
        )
        await log_analytics_event(
            session,
            "tracking_configured",
            user=user,
            event_id=event.id,
            tracking_task_id=task.id,
            properties={
                "quantity": flt["quantity"],
                "max_price": flt["max_price"],
                "category": flt["category"],
                "adjacent_only": flt["adjacent_only"],
            },
        )
        await log_analytics_event(
            session,
            "checkout_start",
            user=user,
            event_id=event.id,
            tracking_task_id=task.id,
            properties={"amount_stars": payment.amount_stars},
        )
        await session.commit()

    await callback.message.answer_invoice(
        title=f"Мониторинг: {event.title[:32]}",
        description=f"Автоматическое отслеживание билетов ({flt['quantity']} шт., {flt['category']}) до начала мероприятия.",
        payload=payment.invoice_payload,
        provider_token="",  # Empty string required for Telegram Stars (XTR)
        currency="XTR",
        prices=[LabeledPrice(label="Автомониторинг билетов", amount=payment.amount_stars)],
    )


@router.callback_query(F.data.startswith("track_pause:"))
async def cb_track_pause(callback: CallbackQuery) -> None:
    task_id = int(callback.data.split(":", 1)[1])
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        task = (
            await session.execute(
                select(TrackingTask).where(TrackingTask.id == task_id, TrackingTask.user_id == user.id)
            )
        ).scalar_one_or_none()
        if not task:
            await callback.answer("Отслеживание не найдено.", show_alert=True)
            return
        task.status = TrackingStatus.PAUSED
        await session.commit()
    await callback.answer("⏸ Мониторинг приостановлен.")
    await callback.message.answer(
        f"⏸ Отслеживание #{task_id} приостановлено. Вы можете возобновить его в «Моих отслеживаниях».",
        reply_markup=back_to_menu_keyboard(),
    )


@router.callback_query(F.data.startswith("track_continue:"))
async def cb_track_continue(callback: CallbackQuery) -> None:
    task_id = int(callback.data.split(":", 1)[1])
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        task = (
            await session.execute(
                select(TrackingTask).where(TrackingTask.id == task_id, TrackingTask.user_id == user.id)
            )
        ).scalar_one_or_none()
        if not task:
            await callback.answer("Отслеживание не найдено.", show_alert=True)
            return
        task.status = TrackingStatus.ACTIVE
        task.last_notified_hash = None
        await session.commit()
    await callback.answer("▶️ Мониторинг продолжен!")
    await callback.message.answer(
        f"🟢 Отслеживание #{task_id} активно — сообщим при появлении новых подходящих билетов.",
        reply_markup=back_to_menu_keyboard(),
    )


@router.callback_query(F.data.startswith("track_stop:"))
async def cb_track_stop(callback: CallbackQuery) -> None:
    from datetime import datetime, timezone

    task_id = int(callback.data.split(":", 1)[1])
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        task = (
            await session.execute(
                select(TrackingTask).where(TrackingTask.id == task_id, TrackingTask.user_id == user.id)
            )
        ).scalar_one_or_none()
        if not task:
            await callback.answer("Отслеживание не найдено.", show_alert=True)
            return
        task.status = TrackingStatus.COMPLETED
        task.completed_at = datetime.now(timezone.utc)
        await session.commit()
    await callback.answer("⏹ Мониторинг остановлен.")
    await callback.message.answer(
        f"✅ Отслеживание #{task_id} завершено.",
        reply_markup=back_to_menu_keyboard(),
    )
