from app.adapters.base import TicketOfferData
from app.services.matching import FilterCriteria, find_matching_offers, should_notify


def _make_offer(
    offer_id: str = "o1",
    category: str = "Танцпол",
    price_rub: int = 4500,
    quantity: int = 2,
    sector: str | None = None,
    adjacent: bool | None = False,
) -> TicketOfferData:
    return TicketOfferData(
        external_offer_id=offer_id,
        category=category,
        sector=sector,
        price_rub=price_rub,
        quantity_available=quantity,
        is_adjacent_available=adjacent,
        buy_url="https://demo.tickethunter.local/events/test",
    )


def test_filter_matches_quantity_price_and_category():
    offers = [
        _make_offer("o1", category="VIP", price_rub=9000, quantity=4),
        _make_offer("o2", category="Танцпол", price_rub=4500, quantity=2),
        _make_offer("o3", category="Танцпол", price_rub=4000, quantity=1),
    ]
    criteria = FilterCriteria(quantity=2, max_price_per_ticket=5000, category="Танцпол")
    matched = find_matching_offers(offers, criteria)
    assert [m.external_offer_id for m in matched] == ["o2"]


def test_filter_adjacent_only():
    offers = [
        _make_offer("o1", category="Сидячие места", price_rub=3500, quantity=2, adjacent=False),
        _make_offer("o2", category="Сидячие места", price_rub=3800, quantity=2, adjacent=True),
    ]
    criteria = FilterCriteria(quantity=2, max_price_per_ticket=5000, category="Любая категория", adjacent_only=True)
    matched = find_matching_offers(offers, criteria)
    assert [m.external_offer_id for m in matched] == ["o2"]


def test_dedup_prevents_duplicate_notifications():
    matched = [_make_offer("o1", price_rub=4500, quantity=2)]
    notify_first, hash_first = should_notify(None, matched)
    assert notify_first is True
    assert hash_first is not None

    notify_repeat, hash_repeat = should_notify(hash_first, matched)
    assert notify_repeat is False
    assert hash_repeat == hash_first

    changed = [_make_offer("o1", price_rub=4200, quantity=2)]
    notify_changed, hash_changed = should_notify(hash_first, changed)
    assert notify_changed is True
    assert hash_changed != hash_first
