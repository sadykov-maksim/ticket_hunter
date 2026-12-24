from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, ReplyKeyboardRemove, WebAppInfo
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import TrackingStatus, TrackingTask
from app.services.analytics import log_analytics_event
from bot.db_helpers import ensure_user
from bot.keyboards import tracking_item_keyboard
from bot.texts import STATUS_LABELS, format_rub

router = Router(name="start")


def mini_app_launcher_keyboard() -> InlineKeyboardMarkup | None:
    if settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://"):
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🚀 Открыть TICKET HUNTER Mini App",
                        web_app=WebAppInfo(url=settings.WEBAPP_URL),
                    )
                ]
            ]
        )
    return None


async def _remove_legacy_reply_keyboard(message: Message) -> None:
    try:
        tmp = await message.answer("…", reply_markup=ReplyKeyboardRemove())
        await tmp.delete()
    except Exception:
        pass


def _build_start_text() -> str:
    base = (
        "<b>TICKET HUNTER</b>\n\n"
        "🎟 <b>Всё управление ботом доступно в Mini App!</b>\n\n"
        "В приложении удобно:\n"
        "• Выбрать город и найти мероприятие\n"
        "• Бесплатно проверить наличие билетов\n"
        "• Настроить фильтры и запустить автомониторинг\n"
        "• Управлять отслеживаниями, историей и поддержкой\n\n"
        "Уведомления о найденных билетах будут приходить прямо в этот чат."
    )
    if not (settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://")):
        base += "\n\n<i>Для появления кнопки запуска укажите публичный HTTPS-адрес в WEBAPP_URL.</i>"
    return base


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, state: FSMContext) -> None:
    await state.clear()
    await _remove_legacy_reply_keyboard(message)
    payload = command.args if command else None

    async with AsyncSessionLocal() as session:
        user, is_new = await ensure_user(session, message.from_user, start_payload=payload)
        await log_analytics_event(
            session,
            "bot_start",
            user=user,
            properties={"is_new": is_new, "start_payload": payload or "direct", "mode": "miniapp_hub"},
        )
        tasks = (
            await session.execute(
                select(TrackingTask)
                .options(selectinload(TrackingTask.event), selectinload(TrackingTask.filters))
                .where(
                    TrackingTask.user_id == user.id,
                    TrackingTask.status.in_(
                        [
                            TrackingStatus.ACTIVE,
                            TrackingStatus.TICKETS_FOUND,
                            TrackingStatus.PAUSED,
                            TrackingStatus.SOURCE_ERROR,
                        ]
                    ),
                )
                .order_by(TrackingTask.created_at.desc())
                .limit(10)
            )
        ).scalars().all()
        await session.commit()

    await message.answer(
        _build_start_text(),
        reply_markup=mini_app_launcher_keyboard(),
        parse_mode="HTML",
    )

    if tasks:
        await message.answer("📡 <b>Ваши активные отслеживания:</b>", parse_mode="HTML")
        for t in tasks:
            ev = t.event
            is_pop = "🔥 " if (ev and ev.is_popular) else ""
            title = ev.title if ev else "Мероприятие"
            city = f" ({ev.city})" if (ev and ev.city) else ""
            flt = t.filters
            flt_line = ""
            if flt:
                price = format_rub(flt.max_price_per_ticket) if flt.max_price_per_ticket else "любая"
                flt_line = f"\nФильтры: {flt.quantity} бил. • до {price} • {flt.category or 'Любая'}"
            err_line = f"\n⚠️ <i>{t.last_error}</i>" if t.last_error else ""
            text = (
                f"{is_pop}<b>#{t.id} — {title}{city}</b>\n"
                f"Статус: {STATUS_LABELS.get(t.status, t.status.value)}"
                f"{flt_line}"
                f"\nУведомлений отправлено: {t.notifications_sent_count}"
                f"{err_line}"
            )
            await message.answer(
                text,
                reply_markup=tracking_item_keyboard(t.id, t.status),
                parse_mode="HTML",
            )


@router.message(Command("privacy"))
async def cmd_privacy(message: Message) -> None:
    await message.answer(
        f"🔐 <b>Политика конфиденциальности</b>\n\n{settings.PRIVACY_POLICY_URL}",
        reply_markup=mini_app_launcher_keyboard(),
        parse_mode="HTML",
    )


@router.message(Command("terms"))
async def cmd_terms(message: Message) -> None:
    await message.answer(
        f"📄 <b>Условия оказания услуг</b>\n\n{settings.TERMS_OF_SERVICE_URL}\n\n"
        "Бот не бронирует и не покупает билеты самостоятельно — покупка происходит у официального продавца.",
        reply_markup=mini_app_launcher_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text & ~F.text.startswith("/"))
async def fallback_to_miniapp(message: Message) -> None:
    await message.answer(
        "🚀 Управление ботом, поиск и настройки мониторинга доступны в <b>TICKET HUNTER Mini App</b>.\n"
        "Отправьте /start, чтобы открыть приложение и посмотреть активные отслеживания.",
        reply_markup=mini_app_launcher_keyboard(),
        parse_mode="HTML",
    )
