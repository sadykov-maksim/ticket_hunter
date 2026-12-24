from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import AsyncSessionLocal
from app.models import Notification, Payment, SupportTicket, TrackingTask
from bot.db_helpers import ensure_user
from bot.keyboards import back_to_menu_keyboard, cabinet_keyboard, tracking_item_keyboard
from bot.texts import STATUS_LABELS, format_rub

router = Router(name="cabinet")


@router.callback_query(F.data == "cab_trackings")
async def cb_cab_trackings(callback: CallbackQuery) -> None:
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        tasks = (
            await session.execute(
                select(TrackingTask)
                .options(selectinload(TrackingTask.event), selectinload(TrackingTask.filters))
                .where(TrackingTask.user_id == user.id)
                .order_by(TrackingTask.created_at.desc())
                .limit(15)
            )
        ).scalars().all()
        await session.commit()

    if not tasks:
        await callback.message.answer(
            "У вас пока нет отслеживаний. Найдите мероприятие через поиск или ссылку!",
            reply_markup=back_to_menu_keyboard(),
        )
        return

    for t in tasks:
        flt = t.filters
        flt_info = ""
        if flt:
            price = format_rub(flt.max_price_per_ticket) if flt.max_price_per_ticket else "любая"
            flt_info = f"\nФильтры: {flt.quantity} бил. • до {price} • {flt.category or 'Любая'}"
        err_info = f"\n⚠️ <i>{t.last_error}</i>" if t.last_error else ""
        text = (
            f"<b>#{t.id} — {t.event.title if t.event else 'Мероприятие'}</b>\n"
            f"Статус: {STATUS_LABELS.get(t.status, t.status.value)}"
            f"{flt_info}"
            f"\nУведомлений отправлено: {t.notifications_sent_count}"
            f"{err_info}"
        )
        await callback.message.answer(text, reply_markup=tracking_item_keyboard(t.id, t.status), parse_mode="HTML")


@router.callback_query(F.data == "menu_cabinet")
async def cb_menu_cabinet(callback: CallbackQuery) -> None:
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        notif_on = user.notifications_enabled
        city = user.city
        await session.commit()

    city_text = city or "Все города"
    text = (
        "👤 <b>Личный кабинет</b>\n\n"
        f"📍 Город: <b>{city_text}</b>\n\n"
        "Здесь вы можете сменить город, управлять отслеживаниями, просматривать историю найденных билетов, "
        "платежи и настройки уведомлений."
    )
    markup = cabinet_keyboard(notif_on, city=city)
    try:
        await callback.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    except Exception:
        await callback.message.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data == "cab_notifications")
async def cb_cab_notifications(callback: CallbackQuery) -> None:
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        items = (
            await session.execute(
                select(Notification)
                .where(Notification.user_id == user.id)
                .order_by(Notification.sent_at.desc())
                .limit(10)
            )
        ).scalars().all()
        await session.commit()

    if not items:
        await callback.message.answer("История найденных билетов пока пуста.", reply_markup=back_to_menu_keyboard())
        return

    lines = ["📜 <b>Последние уведомления</b>\n"]
    for n in items:
        dt = n.sent_at.strftime("%d.%m %H:%M")
        lines.append(f"• [{dt}] {n.title}")
    await callback.message.answer("\n".join(lines), reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == "cab_payments")
async def cb_cab_payments(callback: CallbackQuery) -> None:
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        payments = (
            await session.execute(
                select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(10)
            )
        ).scalars().all()
        await session.commit()

    if not payments:
        await callback.message.answer("У вас пока нет платежей.", reply_markup=back_to_menu_keyboard())
        return

    status_map = {
        "pending": "⏳ Ожидает",
        "paid": "✅ Оплачен",
        "failed": "❌ Ошибка",
        "refunded": "↩️ Возврат",
    }
    lines = ["💳 <b>История платежей</b>\n"]
    for p in payments:
        dt = p.created_at.strftime("%d.%m.%Y")
        lines.append(
            f"• [{dt}] #{p.id} — {p.amount_stars} ⭐ ({status_map.get(p.status.value, p.status.value)})"
        )
    await callback.message.answer("\n".join(lines), reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == "cab_support")
async def cb_cab_support(callback: CallbackQuery) -> None:
    await callback.answer()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        tickets = (
            await session.execute(
                select(SupportTicket)
                .where(SupportTicket.user_id == user.id)
                .order_by(SupportTicket.created_at.desc())
                .limit(5)
            )
        ).scalars().all()
        await session.commit()

    if not tickets:
        await callback.message.answer("Обращений в поддержку пока нет.", reply_markup=back_to_menu_keyboard())
        return

    lines = ["💬 <b>Ваши обращения</b>\n"]
    for t in tickets:
        reply = f"\n   Ответ: {t.admin_reply}" if t.admin_reply else ""
        lines.append(f"• #{t.id} [{t.status.value}]: {t.message[:100]}{reply}")
    await callback.message.answer("\n".join(lines), reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == "cab_toggle_notif")
async def cb_cab_toggle_notif(callback: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, callback.from_user)
        user.notifications_enabled = not user.notifications_enabled
        enabled = user.notifications_enabled
        city = user.city
        await session.commit()
    await callback.answer("Уведомления включены" if enabled else "Уведомления выключены")
    await callback.message.edit_reply_markup(reply_markup=cabinet_keyboard(enabled, city=city))
