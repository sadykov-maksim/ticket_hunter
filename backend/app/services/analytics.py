from __future__ import annotations

from typing import Any, Optional
from urllib.parse import parse_qs

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AnalyticsEvent, TrafficSource, User

FUNNEL_EVENTS: list[tuple[str, str]] = [
    ("bot_start", "Запуск бота"),
    ("city_selected", "Выбор города"),
    ("search_start", "Начало поиска"),
    ("event_found", "Мероприятие найдено"),
    ("free_check", "Бесплатная проверка"),
    ("tickets_unavailable", "Билеты отсутствуют"),
    ("offer_view", "Просмотр предложения"),
    ("tracking_configured", "Настройка мониторинга"),
    ("checkout_start", "Начало оплаты"),
    ("purchase_success", "Успешная оплата"),
    ("tracking_started", "Мониторинг активирован"),
    ("tickets_found", "Билеты найдены"),
    ("ticket_link_click", "Переход к продавцу"),
    ("repeat_purchase", "Повторная покупка"),
    ("refund", "Возврат платежа"),
]


def parse_start_payload(payload: Optional[str]) -> dict[str, Optional[str]]:
    """Parse Telegram deep-link start payload into UTM / referral attributes.

    Supported formats:
    - Key-value query style: `src-vk__cmp-summer26__med-cpc` or `utm_source=vk&utm_campaign=summer`
    - Referral code: `ref_ABC123`
    - Simple source tag: `telegram_ads`
    """
    result: dict[str, Optional[str]] = {
        "utm_source": None,
        "utm_medium": None,
        "utm_campaign": None,
        "utm_content": None,
        "utm_term": None,
        "ref_code": None,
    }
    if not payload:
        result["utm_source"] = "direct"
        return result

    raw = payload.strip()[:250]
    if raw.startswith("ref_") or raw.startswith("ref-"):
        result["utm_source"] = "referral"
        result["ref_code"] = raw[4:]
        return result

    if "=" in raw:
        qs = parse_qs(raw, keep_blank_values=False)
        for key in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "ref_code"):
            if qs.get(key):
                result[key] = qs[key][0][:120]
        if not result["utm_source"]:
            result["utm_source"] = raw[:120]
        return result

    if "__" in raw:
        mapping = {
            "src": "utm_source",
            "med": "utm_medium",
            "cmp": "utm_campaign",
            "cnt": "utm_content",
            "trm": "utm_term",
            "ref": "ref_code",
        }
        for chunk in raw.split("__"):
            if "-" in chunk:
                k, v = chunk.split("-", 1)
                target = mapping.get(k.lower())
                if target:
                    result[target] = v[:120]
        if not result["utm_source"]:
            result["utm_source"] = raw[:120]
        return result

    result["utm_source"] = raw[:120]
    return result


async def get_or_create_traffic_source(session: AsyncSession, payload: Optional[str]) -> TrafficSource:
    raw = (payload or "direct").strip()[:255] or "direct"
    existing = (
        await session.execute(select(TrafficSource).where(TrafficSource.raw_payload == raw))
    ).scalar_one_or_none()
    if existing:
        return existing

    parsed = parse_start_payload(raw)
    src = TrafficSource(
        raw_payload=raw,
        utm_source=parsed["utm_source"],
        utm_medium=parsed["utm_medium"],
        utm_campaign=parsed["utm_campaign"],
        utm_content=parsed["utm_content"],
        utm_term=parsed["utm_term"],
        ref_code=parsed["ref_code"],
    )
    session.add(src)
    await session.flush()
    return src


async def log_analytics_event(
    session: AsyncSession,
    event_name: str,
    user: Optional[User] = None,
    event_id: Optional[int] = None,
    tracking_task_id: Optional[int] = None,
    properties: Optional[dict[str, Any]] = None,
) -> AnalyticsEvent:
    record = AnalyticsEvent(
        user_id=user.id if user else None,
        event_id=event_id,
        tracking_task_id=tracking_task_id,
        traffic_source_id=user.traffic_source_id if user else None,
        event_name=event_name,
        properties_json=properties or {},
    )
    session.add(record)
    await session.flush()
    return record
