from __future__ import annotations

import asyncio
import re
from datetime import datetime
from typing import Any, Optional

import httpx

from app.adapters.base import AdapterError, BaseTicketAdapter, EventSnapshot, TicketOfferData
from app.config import settings

TIMEPAD_EVENT_URL_RE = re.compile(r"timepad\.ru/event/(\d+)", re.IGNORECASE)


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _extract_remaining(tt: dict[str, Any]) -> int:
    """Defensively calculate remaining ticket inventory from Timepad ticket_type payload."""
    if isinstance(tt.get("remaining"), (int, float)):
        return max(0, int(tt["remaining"]))
    limit = tt.get("limit")
    sold = tt.get("sold")
    if isinstance(limit, (int, float)) and isinstance(sold, (int, float)):
        if limit == 0:
            return 0
        return max(0, int(limit) - int(sold))
    # Fallback to is_active status when numeric counters are omitted
    if tt.get("is_active") is True and tt.get("status") in (None, "ok", "active"):
        return 1
    return 0


class TimepadAdapter(BaseTicketAdapter):
    """Timepad API v1 adapter.

    NOTE (verified live on 2026-12-24): api.timepad.ru/v1/events requires a Bearer token
    (returns HTTP 403 'Запрос требует указание токена' without it).
    """

    source_code = "timepad"

    def __init__(self, api_token: Optional[str] = None, base_url: Optional[str] = None):
        self.api_token = api_token if api_token is not None else settings.TIMEPAD_API_TOKEN
        self.base_url = (base_url or settings.TIMEPAD_API_BASE_URL).rstrip("/")

    def can_handle_url(self, url: str) -> bool:
        return bool(TIMEPAD_EVENT_URL_RE.search(url))

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": "TicketHunterBot/1.0",
        }
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return headers

    async def _request(self, path: str, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if not self.api_token:
            raise AdapterError(
                "Timepad API требует Bearer-токен (TIMEPAD_API_TOKEN не задан в настройках сервера).",
                status_code=403,
                retryable=False,
            )

        url = f"{self.base_url}{path}"
        last_error: Optional[Exception] = None

        async with httpx.AsyncClient(timeout=15.0) as client:
            for attempt in range(3):
                try:
                    resp = await client.get(url, params=params, headers=self._headers())
                except httpx.RequestError as exc:
                    last_error = exc
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue

                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("Retry-After", 2.0 * (attempt + 1)))
                    await asyncio.sleep(min(retry_after, 10.0))
                    last_error = AdapterError("Превышен лимит запросов к Timepad API (429).", status_code=429)
                    continue

                if resp.status_code in (401, 403):
                    raise AdapterError(
                        "Нет доступа к Timepad API (неверный или просроченный TIMEPAD_API_TOKEN).",
                        status_code=resp.status_code,
                        retryable=False,
                    )

                if resp.status_code == 404:
                    raise AdapterError(
                        "Мероприятие не найдено на Timepad.",
                        status_code=404,
                        retryable=False,
                    )

                if resp.status_code >= 500:
                    last_error = AdapterError(
                        f"Временная ошибка сервера Timepad ({resp.status_code}).",
                        status_code=resp.status_code,
                    )
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue

                try:
                    return resp.json()
                except ValueError as exc:
                    raise AdapterError("Timepad вернул некорректный JSON.", status_code=resp.status_code) from exc

        raise AdapterError(
            f"Не удалось получить данные от Timepad после повторных попыток: {last_error}",
            retryable=True,
        )

    def parse_event_payload(self, data: dict[str, Any]) -> EventSnapshot:
        event_id = str(data.get("id", ""))
        official_url = data.get("url") or f"https://timepad.ru/event/{event_id}/"
        location = data.get("location") or {}
        poster = data.get("poster_image") or {}
        org = data.get("organization") or {}

        offers: list[TicketOfferData] = []
        all_prices: list[int] = []

        for tt in data.get("ticket_types") or []:
            if tt.get("is_promocode_locked"):
                continue
            price = int(round(float(tt.get("price") or 0)))
            all_prices.append(price)
            remaining = _extract_remaining(tt)
            if remaining > 0 and tt.get("is_active", True):
                offers.append(
                    TicketOfferData(
                        external_offer_id=str(tt.get("id", f"{event_id}-{len(offers)}")),
                        category=str(tt.get("name") or "Стандартный"),
                        price_rub=price,
                        quantity_available=remaining,
                        buy_url=official_url,
                        sector=None,
                        is_adjacent_available=None,
                    )
                )

        min_price = min((o.price_rub for o in offers), default=(min(all_prices) if all_prices else None))

        return EventSnapshot(
            source_code=self.source_code,
            external_id=event_id,
            title=str(data.get("name") or f"Мероприятие #{event_id}"),
            artist_or_organizer=org.get("name"),
            description=data.get("description_short"),
            image_url=poster.get("default_url") or poster.get("uploadcare_url"),
            official_url=official_url,
            city=location.get("city"),
            venue_name=location.get("address") or location.get("city"),
            venue_address=location.get("address"),
            starts_at=_parse_datetime(data.get("starts_at")),
            ends_at=_parse_datetime(data.get("ends_at")),
            min_price_rub=min_price,
            has_available_tickets=bool(offers),
            supports_categories=True,
            supports_sectors=False,
            supports_adjacent=False,
            offers=offers,
        )

    async def search_events(
        self,
        query: str,
        city: Optional[str] = None,
        limit: int = 10,
    ) -> list[EventSnapshot]:
        params: dict[str, Any] = {
            "keywords": query,
            "limit": min(max(limit, 1), 20),
            "fields": "ticket_types,location,poster_image,description_short,organization",
        }
        if city:
            params["cities"] = city
        payload = await self._request("/events.json", params=params)
        return [self.parse_event_payload(item) for item in payload.get("values", [])]

    async def fetch_event_by_url(self, url: str) -> EventSnapshot:
        match = TIMEPAD_EVENT_URL_RE.search(url)
        if not match:
            raise AdapterError("Некорректная ссылка Timepad (ожидается .../event/<id>/).", status_code=400, retryable=False)
        return await self.fetch_event_by_id(match.group(1))

    async def fetch_event_by_id(self, external_id: str) -> EventSnapshot:
        payload = await self._request(
            f"/events/{external_id}.json",
            params={"fields": "ticket_types,location,poster_image,description_short,organization"},
        )
        return self.parse_event_payload(payload)
