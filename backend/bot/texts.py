from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.models import Event, TrackingStatus

STATUS_LABELS: dict[TrackingStatus, str] = {
    TrackingStatus.PENDING_PAYMENT: "⏳ Ожидает оплаты",
    TrackingStatus.ACTIVE: "🟢 Активен",
    TrackingStatus.TICKETS_FOUND: "🔥 Билеты найдены",
    TrackingStatus.PAUSED: "⏸ Приостановлен",
    TrackingStatus.SOURCE_ERROR: "⚠️ Ошибка источника",
    TrackingStatus.COMPLETED: "✅ Завершён",
    TrackingStatus.REFUNDED: "↩️ Возврат",
}

MONTHS_RU = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря",
}

WELCOME_TEXT = (
    "<b>TICKET HUNTER</b>\n\n"
    "🎟 <b>Билеты закончились?</b>\n\n"
    "Не спеши переплачивать перекупщикам. Я буду отслеживать появление билетов "
    "и сообщу тебе, когда они появятся в продаже.\n\n"
    "Найди мероприятие или отправь ссылку на него."
)


def format_date_ru(dt: Optional[datetime]) -> str:
    if not dt:
        return "Дата уточняется"
    return f"{dt.day} {MONTHS_RU[dt.month]} {dt.year} года"


def format_rub(amount: Optional[int]) -> str:
    if amount is None:
        return "уточняется"
    return f"{amount:,} ₽".replace(",", " ")


def format_event_card(event: Event) -> str:
    lines = [f"<b>{event.title}</b>"]
    if event.city:
        venue = f" • {event.venue.name}" if event.venue else ""
        lines.append(f"📍 {event.city}{venue}")
    if event.starts_at:
        lines.append(f"📅 {format_date_ru(event.starts_at)}")
    if event.min_price_rub is not None:
        lines.append(f"🎫 Стоимость от {format_rub(event.min_price_rub)}")

    lines.append("")
    if event.has_available_tickets:
        lines.append("✅ <b>Билеты есть в продаже!</b>")
        if event.offers:
            top = sorted(event.offers, key=lambda o: o.price_rub)[:3]
            for offer in top:
                lines.append(f"• {offer.category}: {format_rub(offer.price_rub)} (осталось {offer.quantity_available})")
        lines.append("\nПерейди к официальному продавцу для покупки.")
    else:
        lines.append("<b>Билетов сейчас нет</b>")
        lines.append(
            "Билеты могут снова появиться в продаже при возврате, снятии брони или открытии дополнительных мест."
        )
    return "\n".join(lines)


def format_filter_summary(
    event_title: str,
    quantity: int,
    max_price: Optional[int],
    category: str,
    adjacent_only: bool,
    stars_price: int,
    rub_ref: int,
    promo_code: Optional[str] = None,
) -> str:
    budget = f"до {format_rub(max_price * quantity)}" if max_price else "без ограничения"
    price_text = format_rub(max_price) if max_price else "любая"
    adj_text = " • Только соседние места" if adjacent_only else ""
    promo_text = f"\n🎁 Промокод применён: <b>{promo_code}</b>" if promo_code else ""
    return (
        f"⚙️ <b>Настройка мониторинга</b>\n"
        f"Мероприятие: <b>{event_title}</b>\n\n"
        f"• Билетов: <b>{quantity}</b>\n"
        f"• Макс. цена за билет: <b>{price_text}</b>\n"
        f"• Общий бюджет: <b>{budget}</b>\n"
        f"• Категория: <b>{category}</b>{adj_text}\n"
        f"{promo_text}\n"
        f"💳 Стоимость мониторинга до начала мероприятия: <b>{stars_price} ⭐</b> (ориентир ~{format_rub(rub_ref)}, без автопродления).\n\n"
        "<i>Бот не покупает и не бронирует билеты автоматически. Оплата через Telegram Stars.</i>"
    )
