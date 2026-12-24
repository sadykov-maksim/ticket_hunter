from __future__ import annotations

from typing import Any, Optional

import httpx

from app.config import settings


def send_telegram_message_sync(
    telegram_id: int,
    text: str,
    reply_markup: Optional[dict[str, Any]] = None,
    parse_mode: str = "HTML",
) -> tuple[bool, Optional[str]]:
    """Send a Telegram message via Bot API HTTP (safe for Celery sync workers)."""
    if not settings.BOT_TOKEN:
        return False, "BOT_TOKEN не настроен (уведомление сохранено в БД, отправка пропущена)."

    url = f"https://api.telegram.org/bot{settings.BOT_TOKEN}/sendMessage"
    payload: dict[str, Any] = {
        "chat_id": telegram_id,
        "text": text,
        "parse_mode": parse_mode,
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, json=payload)
            data = resp.json()
            if data.get("ok"):
                return True, None
            return False, str(data.get("description") or f"HTTP {resp.status_code}")
    except Exception as exc:
        return False, str(exc)


def format_tickets_found_message(
    event_title: str,
    city: Optional[str],
    category: str,
    quantity: int,
    price_per_ticket: int,
    sector: Optional[str] = None,
) -> str:
    total = price_per_ticket * quantity
    location_line = f"📍 {city}\n" if city else ""
    sector_line = f"Сектор: <b>{sector}</b>\n" if sector else ""
    return (
        "<b>TICKET HUNTER</b>\n\n"
        "🔥 <b>Билеты найдены!</b>\n"
        f"На мероприятие <b>{event_title}</b> появились свободные места.\n"
        f"{location_line}\n"
        f"Количество: <b>{quantity} билет(а)</b>\n"
        f"Категория: <b>{category}</b>\n"
        f"{sector_line}"
        f"Цена за билет: <b>{price_per_ticket:,} ₽</b>\n"
        f"Общая стоимость: <b>{total:,} ₽</b>\n\n"
        "<i>Билеты могут быть выкуплены другими пользователями. Наличие не гарантируется до завершения покупки.</i>"
    ).replace(",", " ")
