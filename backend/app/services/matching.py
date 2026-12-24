from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Optional

from app.adapters.base import TicketOfferData

ANY_CATEGORY_VALUES = {"", "любая", "любая категория", "any"}


@dataclass(frozen=True)
class FilterCriteria:
    quantity: int = 1
    max_price_per_ticket: Optional[int] = None
    category: Optional[str] = None
    sector: Optional[str] = None
    adjacent_only: bool = False


def compute_offer_hash(offer: TicketOfferData) -> str:
    canonical = {
        "external_offer_id": offer.external_offer_id,
        "category": offer.category.strip().lower(),
        "sector": (offer.sector or "").strip().lower(),
        "price_rub": int(offer.price_rub),
        "quantity_available": int(offer.quantity_available),
        "is_adjacent_available": offer.is_adjacent_available,
    }
    raw = json.dumps(canonical, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def compute_match_batch_hash(offers: list[TicketOfferData]) -> str:
    """Stable hash of all matching offers to prevent duplicate notifications."""
    parts = sorted(compute_offer_hash(o) for o in offers)
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:32]


def matches_filter(offer: TicketOfferData, criteria: FilterCriteria) -> bool:
    if offer.quantity_available < max(1, criteria.quantity):
        return False

    if criteria.max_price_per_ticket is not None and offer.price_rub > criteria.max_price_per_ticket:
        return False

    if criteria.category:
        wanted = criteria.category.strip().lower()
        if wanted not in ANY_CATEGORY_VALUES:
            actual = offer.category.strip().lower()
            if wanted not in actual and actual not in wanted:
                return False

    if criteria.sector:
        wanted_sec = criteria.sector.strip().lower()
        if wanted_sec and wanted_sec not in (offer.sector or "").strip().lower():
            return False

    if criteria.adjacent_only:
        if offer.is_adjacent_available is not True:
            return False

    return True


def find_matching_offers(offers: list[TicketOfferData], criteria: FilterCriteria) -> list[TicketOfferData]:
    matched = [offer for offer in offers if matches_filter(offer, criteria)]
    matched.sort(key=lambda o: (o.price_rub, -o.quantity_available))
    return matched


def should_notify(
    last_notified_hash: Optional[str],
    matched_offers: list[TicketOfferData],
) -> tuple[bool, Optional[str]]:
    if not matched_offers:
        return False, None
    current_hash = compute_match_batch_hash(matched_offers)
    if last_notified_hash == current_hash:
        return False, current_hash
    return True, current_hash
