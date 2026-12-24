"""Idempotent database seed: admin user, default tariff, ticket sources, demo events & promo code."""
import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.adapters.mock import MOCK_CATALOG
from app.adapters.placeholders import OPERATOR_METADATA
from app.config import settings
from app.database import AsyncSessionLocal
from app.models import (
    AdminUser,
    Event,
    PromoCode,
    SourceHealthStatus,
    SystemLog,
    Tariff,
    TicketSource,
    Venue,
)
from app.security import hash_password


async def run_seed() -> None:
    async with AsyncSessionLocal() as session:
        # 1. Admin user
        admin = (await session.execute(select(AdminUser).where(AdminUser.email == settings.ADMIN_EMAIL))).scalar_one_or_none()
        if not admin:
            session.add(
                AdminUser(
                    email=settings.ADMIN_EMAIL,
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                    full_name="Главный администратор",
                    role="admin",
                )
            )

        # 2. Default tariff
        tariff = (await session.execute(select(Tariff).where(Tariff.code == "single_event"))).scalar_one_or_none()
        if not tariff:
            session.add(
                Tariff(
                    code="single_event",
                    name="Автомониторинг мероприятия",
                    description="Отслеживание появления билетов на одно мероприятие до его начала. Без автопродления.",
                    stars_price=settings.DEFAULT_STARS_PRICE,
                    rub_reference_price=settings.DEFAULT_RUB_REFERENCE_PRICE,
                    check_interval_seconds=settings.DEFAULT_CHECK_INTERVAL_SECONDS,
                    is_active=True,
                )
            )

        # 3. Ticket sources
        sources_by_code: dict[str, TicketSource] = {}
        for meta in OPERATOR_METADATA:
            src = (await session.execute(select(TicketSource).where(TicketSource.code == meta["code"]))).scalar_one_or_none()
            if not src:
                is_enabled = False
                health = SourceHealthStatus.DISABLED
                if meta["code"] == "mock" and settings.ENABLE_MOCK_SOURCE:
                    is_enabled = True
                    health = SourceHealthStatus.OK
                elif meta["code"] == "timepad" and settings.TIMEPAD_API_TOKEN:
                    is_enabled = True
                    health = SourceHealthStatus.OK

                src = TicketSource(
                    code=meta["code"],
                    name=meta["name"],
                    base_url=meta["base_url"],
                    priority=meta["priority"],
                    is_enabled=is_enabled,
                    requires_partner_api=meta["requires_partner_api"],
                    check_interval_seconds=settings.DEFAULT_CHECK_INTERVAL_SECONDS,
                    health_status=health,
                    notes=meta["notes"],
                )
                session.add(src)
                await session.flush()
            sources_by_code[meta["code"]] = src

        # 4. Seed demo promo code
        promo = (await session.execute(select(PromoCode).where(PromoCode.code == "HUNTER15"))).scalar_one_or_none()
        if not promo:
            session.add(
                PromoCode(
                    code="HUNTER15",
                    discount_percent=15,
                    max_uses=100,
                    valid_until=datetime.now(timezone.utc) + timedelta(days=90),
                    is_active=True,
                )
            )

        # 5. Seed demo events from MockAdapter if enabled
        mock_src = sources_by_code.get("mock")
        if mock_src and settings.ENABLE_MOCK_SOURCE:
            for item in MOCK_CATALOG:
                venue = (
                    await session.execute(
                        select(Venue).where(Venue.name == item["venue_name"], Venue.city == item["city"])
                    )
                ).scalar_one_or_none()
                if not venue:
                    venue = Venue(name=item["venue_name"], city=item["city"], address=item.get("address"))
                    session.add(venue)
                    await session.flush()

                existing = (
                    await session.execute(
                        select(Event).where(Event.source_id == mock_src.id, Event.external_id == item["external_id"])
                    )
                ).scalar_one_or_none()
                if not existing:
                    session.add(
                        Event(
                            source_id=mock_src.id,
                            external_id=item["external_id"],
                            venue_id=venue.id,
                            title=item["title"],
                            artist_or_organizer=item["artist"],
                            description=item["description"],
                            image_url=item["image_url"],
                            official_url=item["official_url"],
                            city=item["city"],
                            starts_at=item["starts_at"],
                            min_price_rub=item["min_price_rub"],
                            has_available_tickets=item["initial_available"],
                            supports_categories=True,
                            supports_sectors=item["supports_sectors"],
                            supports_adjacent=item["supports_adjacent"],
                            is_popular=True,
                        )
                    )

        session.add(
            SystemLog(
                level="INFO",
                component="seed",
                message="Initial seed completed",
                meta_json={
                    "mock_enabled": settings.ENABLE_MOCK_SOURCE,
                    "timepad_token_configured": bool(settings.TIMEPAD_API_TOKEN),
                },
            )
        )
        await session.commit()


if __name__ == "__main__":
    asyncio.run(run_seed())
