import pytest

from app.adapters.base import AdapterError
from app.adapters.mock import MockTicketAdapter, set_mock_event_state
from app.adapters.registry import resolve_adapter_by_url
from app.adapters.timepad import TimepadAdapter


def test_url_resolution():
    assert isinstance(resolve_adapter_by_url("https://demo.tickethunter.local/events/mock-ekb-concert"), MockTicketAdapter)
    assert isinstance(resolve_adapter_by_url("https://myorg.timepad.ru/event/123456/"), TimepadAdapter)
    assert resolve_adapter_by_url("https://afisha.yandex.ru/moscow/concert/demo").source_code == "yandex_afisha"
    assert resolve_adapter_by_url("https://ekb.kassir.ru/koncert/demo").source_code == "kassir"


@pytest.mark.asyncio
async def test_mock_adapter_toggle_availability():
    adapter = MockTicketAdapter()
    set_mock_event_state("mock-ekb-concert", has_tickets=False)
    sold_out = await adapter.fetch_event_by_id("mock-ekb-concert")
    assert sold_out.has_available_tickets is False
    assert sold_out.offers == []

    set_mock_event_state("mock-ekb-concert", has_tickets=True, category="Танцпол", price_rub=4500, quantity=2)
    available = await adapter.fetch_event_by_id("mock-ekb-concert")
    assert available.has_available_tickets is True
    assert len(available.offers) == 1
    assert available.offers[0].price_rub == 4500


@pytest.mark.asyncio
async def test_timepad_without_token_raises_adapter_error():
    adapter = TimepadAdapter(api_token="")
    with pytest.raises(AdapterError) as exc_info:
        await adapter.fetch_event_by_url("https://timepad.ru/event/123456/")
    assert exc_info.value.status_code == 403
    assert exc_info.value.retryable is False


def test_timepad_payload_parsing():
    adapter = TimepadAdapter(api_token="test-token")
    sample = {
        "id": 999111,
        "name": "Тестовый фестиваль",
        "url": "https://timepad.ru/event/999111/",
        "starts_at": "2027-03-20T19:00:00+05:00",
        "location": {"city": "Екатеринбург", "address": "Экспо"},
        "poster_image": {"default_url": "https://example.com/poster.jpg"},
        "ticket_types": [
            {"id": 1, "name": "Танцпол", "price": 3500, "remaining": 0, "is_active": True},
            {"id": 2, "name": "VIP", "price": 7000, "remaining": 3, "is_active": True},
            {"id": 3, "name": "Закрытый", "price": 1000, "remaining": 5, "is_promocode_locked": True},
        ],
    }
    snap = adapter.parse_event_payload(sample)
    assert snap.external_id == "999111"
    assert snap.city == "Екатеринбург"
    assert snap.has_available_tickets is True
    assert len(snap.offers) == 1
    assert snap.offers[0].category == "VIP"
    assert snap.offers[0].quantity_available == 3
    assert snap.min_price_rub == 7000


@pytest.mark.asyncio
async def test_mock_adapter_top_5_city_search():
    adapter = MockTicketAdapter()
    for city in ("Москва", "Санкт-Петербург", "Екатеринбург", "Казань", "Новосибирск"):
        results = await adapter.search_events(query="", city=city)
        assert len(results) >= 1, f"Expected at least 1 event for {city}"
        assert results[0].city == city
