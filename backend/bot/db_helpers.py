from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from aiogram.types import User as TgUser
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.services.analytics import get_or_create_traffic_source


async def ensure_user(
    session: AsyncSession,
    tg_user: TgUser,
    start_payload: Optional[str] = None,
) -> tuple[User, bool]:
    """Fetch or create User row. Returns (user, is_new)."""
    user = (
        await session.execute(select(User).where(User.telegram_id == tg_user.id))
    ).scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if user:
        user.username = tg_user.username
        user.first_name = tg_user.first_name
        user.last_name = tg_user.last_name
        user.language_code = tg_user.language_code or user.language_code
        user.last_active_at = now
        await session.flush()
        return user, False

    traffic = await get_or_create_traffic_source(session, start_payload)
    user = User(
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        last_name=tg_user.last_name,
        language_code=tg_user.language_code or "ru",
        traffic_source_id=traffic.id,
        last_active_at=now,
    )
    session.add(user)
    await session.flush()
    return user, True
