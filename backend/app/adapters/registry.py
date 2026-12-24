from __future__ import annotations

from typing import Optional

from app.adapters.base import BaseTicketAdapter
from app.adapters.mock import MockTicketAdapter
from app.adapters.placeholders import PLACEHOLDER_ADAPTERS
from app.adapters.timepad import TimepadAdapter


def build_adapter_registry() -> dict[str, BaseTicketAdapter]:
    adapters: list[BaseTicketAdapter] = [
        MockTicketAdapter(),
        TimepadAdapter(),
        *PLACEHOLDER_ADAPTERS,
    ]
    return {adapter.source_code: adapter for adapter in adapters}


ADAPTER_REGISTRY: dict[str, BaseTicketAdapter] = build_adapter_registry()


def get_adapter(source_code: str) -> Optional[BaseTicketAdapter]:
    return ADAPTER_REGISTRY.get(source_code)


def resolve_adapter_by_url(url: str) -> Optional[BaseTicketAdapter]:
    for adapter in ADAPTER_REGISTRY.values():
        if adapter.can_handle_url(url):
            return adapter
    return None
