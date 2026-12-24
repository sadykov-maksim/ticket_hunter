from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

import redis

from app.adapters.base import AdapterError, BaseTicketAdapter, EventSnapshot, TicketOfferData
from app.config import settings

_MOCK_KEY_PREFIX = "ticket_hunter:mock_state:"
_LOCAL_STATE: dict[str, dict] = {}


MOCK_CATALOG: list[dict] = [
    {
        "external_id": "mock-ekb-concert",
        "title": "Концерт популярного исполнителя",
        "artist": "Артист (Demo)",
        "description": "Большой сольный концерт в Екатеринбурге. Демонстрационное мероприятие для тестирования воронки продаж.",
        "image_url": "https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?w=800&q=80",
        "official_url": "https://demo.tickethunter.local/events/mock-ekb-concert",
        "city": "Екатеринбург",
        "venue_name": "МТС Live Холл",
        "address": "бул. Экспо, 2",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=45),
        "min_price_rub": 3500,
        "initial_available": False,
        "supports_sectors": True,
        "supports_adjacent": True,
        "default_offers": [
            {
                "external_offer_id": "offer-dance-1",
                "category": "Танцпол",
                "sector": "Общий вход",
                "price_rub": 4500,
                "quantity_available": 2,
                "is_adjacent_available": False,
            },
            {
                "external_offer_id": "offer-vip-1",
                "category": "VIP",
                "sector": "Ложа A",
                "price_rub": 9500,
                "quantity_available": 2,
                "is_adjacent_available": True,
            },
        ],
    },
    {
        "external_id": "mock-msk-fest",
        "title": "Летний музыкальный фестиваль",
        "artist": "Various Artists (Demo)",
        "description": "Двухдневный фестиваль электронной и инди-музыки в Москве.",
        "image_url": "https://images.unsplash.com/photo-1459749411175-04bf5292ceea?w=800&q=80",
        "official_url": "https://demo.tickethunter.local/events/mock-msk-fest",
        "city": "Москва",
        "venue_name": "Лужники Арена",
        "address": "ул. Лужники, 24",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=60),
        "min_price_rub": 4200,
        "initial_available": False,
        "supports_sectors": False,
        "supports_adjacent": False,
        "default_offers": [
            {
                "external_offer_id": "offer-fan-1",
                "category": "Фан-зона",
                "sector": None,
                "price_rub": 5200,
                "quantity_available": 4,
                "is_adjacent_available": None,
            },
        ],
    },
    {
        "external_id": "mock-spb-rock",
        "title": "Рок-концерт на арене",
        "artist": "Северный Ветер (Demo)",
        "description": "Юбилейный тур с оркестром. В данный момент билеты в продаже для демонстрации бесплатного сценария.",
        "image_url": "https://images.unsplash.com/photo-1501386761578-eac5c94b800a?w=800&q=80",
        "official_url": "https://demo.tickethunter.local/events/mock-spb-rock",
        "city": "Санкт-Петербург",
        "venue_name": "СК Юбилейный",
        "address": "пр. Добролюбова, 18",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=30),
        "min_price_rub": 2800,
        "initial_available": True,
        "supports_sectors": True,
        "supports_adjacent": True,
        "default_offers": [
            {
                "external_offer_id": "offer-seat-1",
                "category": "Сидячие места",
                "sector": "Сектор B2",
                "price_rub": 3200,
                "quantity_available": 6,
                "is_adjacent_available": True,
            },
            {
                "external_offer_id": "offer-dance-2",
                "category": "Танцпол",
                "sector": "Партер",
                "price_rub": 2800,
                "quantity_available": 10,
                "is_adjacent_available": False,
            },
        ],
    },
    {
        "external_id": "mock-kzn-hiphop",
        "title": "Большой хип-хоп концерт",
        "artist": "Kazan Flow (Demo)",
        "description": "Сольное шоу в Казани. Билеты распроданы — отличный тест автомониторинга.",
        "image_url": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=800&q=80",
        "official_url": "https://demo.tickethunter.local/events/mock-kzn-hiphop",
        "city": "Казань",
        "venue_name": "Татнефть Арена",
        "address": "ул. Чистопольская, 42",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=52),
        "min_price_rub": 3100,
        "initial_available": False,
        "supports_sectors": True,
        "supports_adjacent": True,
        "default_offers": [
            {
                "external_offer_id": "offer-kzn-1",
                "category": "Танцпол",
                "sector": "Партер",
                "price_rub": 3400,
                "quantity_available": 3,
                "is_adjacent_available": False,
            },
        ],
    },
    {
        "external_id": "mock-nsk-indie",
        "title": "Инди-вечер под открытым небом",
        "artist": "Сибирский Свет (Demo)",
        "description": "Атмосферный концерт в Новосибирске для демонстрации поиска по городу.",
        "image_url": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=800&q=80",
        "official_url": "https://demo.tickethunter.local/events/mock-nsk-indie",
        "city": "Новосибирск",
        "venue_name": "Локомотив-Арена",
        "address": "ул. Ипподромская, 18",
        "starts_at": datetime.now(timezone.utc) + timedelta(days=38),
        "min_price_rub": 2600,
        "initial_available": False,
        "supports_sectors": True,
        "supports_adjacent": False,
        "default_offers": [
            {
                "external_offer_id": "offer-nsk-1",
                "category": "Фан-зона",
                "sector": None,
                "price_rub": 2900,
                "quantity_available": 4,
                "is_adjacent_available": None,
            },
        ],
    },
]


def _get_redis_client() -> Optional[redis.Redis]:
    try:
        client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return client
    except Exception:
        return None


def set_mock_event_state(
    external_id: str,
    has_tickets: bool,
    category: str = "Танцпол",
    price_rub: int = 4500,
    quantity: int = 2,
    adjacent_available: bool = False,
) -> dict:
    """Persist mock event ticket availability so admin panel toggles reflect immediately in worker & bot."""
    payload = {
        "has_tickets": has_tickets,
        "offers": (
            [
                {
                    "external_offer_id": f"mock-offer-{external_id}-1",
                    "category": category,
                    "sector": "Партер" if adjacent_available else None,
                    "price_rub": price_rub,
                    "quantity_available": quantity,
                    "is_adjacent_available": adjacent_available,
                }
            ]
            if has_tickets
            else []
        ),
    }
    client = _get_redis_client()
    if client is not None:
        client.set(f"{_MOCK_KEY_PREFIX}{external_id}", json.dumps(payload, ensure_ascii=False))
    else:
        _LOCAL_STATE[external_id] = payload
    return payload


def get_mock_event_state(item: dict) -> dict:
    external_id = item["external_id"]
    client = _get_redis_client()
    if client is not None:
        raw = client.get(f"{_MOCK_KEY_PREFIX}{external_id}")
        if raw:
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                pass
    if external_id in _LOCAL_STATE:
        return _LOCAL_STATE[external_id]
    return {
        "has_tickets": item["initial_available"],
        "offers": item["default_offers"] if item["initial_available"] else [],
    }


def _build_snapshot(item: dict) -> EventSnapshot:
    state = get_mock_event_state(item)
    offers = [
        TicketOfferData(
            external_offer_id=o["external_offer_id"],
            category=o["category"],
            sector=o.get("sector"),
            price_rub=int(o["price_rub"]),
            quantity_available=int(o["quantity_available"]),
            is_adjacent_available=o.get("is_adjacent_available"),
            buy_url=item["official_url"],
        )
        for o in state.get("offers", [])
        if int(o.get("quantity_available", 0)) > 0
    ]
    min_price = min((o.price_rub for o in offers), default=item["min_price_rub"])
    return EventSnapshot(
        source_code="mock",
        external_id=item["external_id"],
        title=item["title"],
        artist_or_organizer=item["artist"],
        description=item["description"],
        image_url=item["image_url"],
        official_url=item["official_url"],
        city=item["city"],
        venue_name=item["venue_name"],
        venue_address=item.get("address"),
        starts_at=item["starts_at"],
        min_price_rub=min_price,
        has_available_tickets=bool(offers),
        supports_categories=True,
        supports_sectors=item["supports_sectors"],
        supports_adjacent=item["supports_adjacent"],
        offers=offers,
    )


class MockTicketAdapter(BaseTicketAdapter):
    source_code = "mock"

    def can_handle_url(self, url: str) -> bool:
        return "demo.tickethunter.local" in url.lower()

    async def search_events(
        self,
        query: str,
        city: Optional[str] = None,
        limit: int = 10,
    ) -> list[EventSnapshot]:
        q = (query or "").strip().lower()
        c = (city or "").strip().lower()
        results: list[EventSnapshot] = []
        for item in MOCK_CATALOG:
            haystack = f"{item['title']} {item['artist']} {item['city']} {item['venue_name']}".lower()
            if q and q not in haystack:
                continue
            if c and c not in item["city"].lower():
                continue
            results.append(_build_snapshot(item))
        return results[:limit]

    async def fetch_event_by_url(self, url: str) -> EventSnapshot:
        match = re.search(r"/events/([a-zA-Z0-9_-]+)", url)
        if not match:
            raise AdapterError("Не удалось распознать ID демо-мероприятия в ссылке.", status_code=400, retryable=False)
        return await self.fetch_event_by_id(match.group(1))

    async def fetch_event_by_id(self, external_id: str) -> EventSnapshot:
        for item in MOCK_CATALOG:
            if item["external_id"] == external_id:
                return _build_snapshot(item)
        raise AdapterError(f"Демо-мероприятие {external_id} не найдено.", status_code=404, retryable=False)
