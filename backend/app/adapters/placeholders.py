from __future__ import annotations

from typing import Optional

from app.adapters.base import AdapterError, BaseTicketAdapter, EventSnapshot

OPERATOR_METADATA: list[dict] = [
    {
        "code": "mock",
        "name": "Демо-источник (Mock)",
        "base_url": "https://demo.tickethunter.local",
        "priority": 1,
        "requires_partner_api": False,
        "notes": "Встроенный тестовый адаптер для проверки воронки, фильтров, Telegram Stars и уведомлений без внешних токенов.",
    },
    {
        "code": "timepad",
        "name": "Timepad",
        "base_url": "https://timepad.ru",
        "priority": 10,
        "requires_partner_api": True,
        "notes": "Live-проверка 2026-12-24: api.timepad.ru/v1/events.json требует Bearer-токен (HTTP 403). Укажите TIMEPAD_API_TOKEN в .env.",
    },
    {
        "code": "yandex_afisha",
        "name": "Яндекс Афиша",
        "base_url": "https://afisha.yandex.ru",
        "priority": 20,
        "requires_partner_api": True,
        "notes": "Закрытый партнёрский контур (Agent API / протокол YAGA). Требуется заявка и договор с Яндекс Билетами.",
    },
    {
        "code": "kassir",
        "name": "Kassir.ru",
        "base_url": "https://kassir.ru",
        "priority": 30,
        "requires_partner_api": True,
        "notes": "Публичного API нет. Документация выдаётся после заключения прямого субагентского/партнёрского договора.",
    },
    {
        "code": "mts_live",
        "name": "МТС Live (Ticketscloud)",
        "base_url": "https://live.mts.ru",
        "priority": 40,
        "requires_partner_api": True,
        "notes": "Интеграция через партнёрский API МТС Энтертейнмент / Ticketscloud (sets[].amount_vacant). Требуется API-ключ и deal.",
    },
    {
        "code": "ticketland",
        "name": "Ticketland",
        "base_url": "https://ticketland.ru",
        "priority": 50,
        "requires_partner_api": True,
        "notes": "External API (external-api.ticketland.ru) — методы проверки /ticket и бронирования доступны по договору.",
    },
    {
        "code": "redkassa",
        "name": "RedKassa",
        "base_url": "https://redkassa.ru",
        "priority": 60,
        "requires_partner_api": True,
        "notes": "Закрытое API ООО «Билетная Система». Требуется индивидуальный партнёрский договор.",
    },
]


class PlaceholderOperatorAdapter(BaseTicketAdapter):
    """Explicit placeholder for operators requiring partner agreements before live integration."""

    def __init__(self, source_code: str, display_name: str, domains: tuple[str, ...], reason: str):
        self.source_code = source_code
        self.display_name = display_name
        self.domains = domains
        self.reason = reason

    def can_handle_url(self, url: str) -> bool:
        low = url.lower()
        return any(domain in low for domain in self.domains)

    async def search_events(self, query: str, city: Optional[str] = None, limit: int = 10) -> list[EventSnapshot]:
        raise AdapterError(f"{self.display_name}: {self.reason}", status_code=501, retryable=False)

    async def fetch_event_by_url(self, url: str) -> EventSnapshot:
        raise AdapterError(f"{self.display_name}: {self.reason}", status_code=501, retryable=False)

    async def fetch_event_by_id(self, external_id: str) -> EventSnapshot:
        raise AdapterError(f"{self.display_name}: {self.reason}", status_code=501, retryable=False)


PLACEHOLDER_ADAPTERS: list[PlaceholderOperatorAdapter] = [
    PlaceholderOperatorAdapter(
        "yandex_afisha",
        "Яндекс Афиша",
        ("afisha.yandex.ru", "tickets.yandex.ru"),
        "требуется партнёрский доступ Яндекс Билетов (Agent API / YAGA).",
    ),
    PlaceholderOperatorAdapter(
        "kassir",
        "Kassir.ru",
        ("kassir.ru",),
        "требуется прямой партнёрский договор и выдача закрытого API.",
    ),
    PlaceholderOperatorAdapter(
        "mts_live",
        "МТС Live",
        ("live.mts.ru", "ticketscloud.com"),
        "требуется API-ключ МТС Live / Ticketscloud и согласованная сделка (deal).",
    ),
    PlaceholderOperatorAdapter(
        "ticketland",
        "Ticketland",
        ("ticketland.ru",),
        "требуется договор и доступы к External API Ticketland.",
    ),
    PlaceholderOperatorAdapter(
        "redkassa",
        "RedKassa",
        ("redkassa.ru",),
        "требуется партнёрский договор с RedKassa.",
    ),
]
