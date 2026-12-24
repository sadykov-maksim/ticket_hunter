from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


class AdapterError(Exception):
    """Raised when a ticket operator API is unavailable, unauthorized, rate-limited, or invalid."""

    def __init__(self, message: str, status_code: Optional[int] = None, retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retryable = retryable


@dataclass
class TicketOfferData:
    external_offer_id: str
    category: str
    price_rub: int
    quantity_available: int
    buy_url: str
    sector: Optional[str] = None
    is_adjacent_available: Optional[bool] = None


@dataclass
class EventSnapshot:
    source_code: str
    external_id: str
    title: str
    official_url: str
    artist_or_organizer: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    city: Optional[str] = None
    venue_name: Optional[str] = None
    venue_address: Optional[str] = None
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    min_price_rub: Optional[int] = None
    has_available_tickets: bool = False
    supports_categories: bool = True
    supports_sectors: bool = False
    supports_adjacent: bool = False
    offers: list[TicketOfferData] = field(default_factory=list)


class BaseTicketAdapter(ABC):
    source_code: str

    @abstractmethod
    def can_handle_url(self, url: str) -> bool:
        """Return True if this adapter handles events from the provided URL."""

    @abstractmethod
    async def search_events(
        self,
        query: str,
        city: Optional[str] = None,
        limit: int = 10,
    ) -> list[EventSnapshot]:
        """Search events by title, artist, city, or keyword."""

    @abstractmethod
    async def fetch_event_by_url(self, url: str) -> EventSnapshot:
        """Fetch event details and live ticket availability by official operator URL."""

    @abstractmethod
    async def fetch_event_by_id(self, external_id: str) -> EventSnapshot:
        """Fetch live event availability snapshot by operator-native event ID."""
