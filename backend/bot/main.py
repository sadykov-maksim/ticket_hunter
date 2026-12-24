from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import MenuButtonWebApp, WebAppInfo

from app.config import settings
from bot.handlers import payments, start, tracking

logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
logger = logging.getLogger("ticket_hunter.bot")


def _build_storage():
    try:
        return RedisStorage.from_url(settings.REDIS_URL)
    except Exception:
        logger.warning("Falling back to MemoryStorage for FSM")
        return MemoryStorage()


async def main() -> None:
    if not settings.BOT_TOKEN:
        logger.warning(
            "BOT_TOKEN is empty. Bot container is waiting idle; set BOT_TOKEN in .env and restart `bot` service."
        )
        while True:
            await asyncio.sleep(3600)

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=_build_storage())

    # Keep payments (Stars), tracking inline notification callbacks (pause/resume/stop), and /start Mini App hub
    dp.include_router(payments.router)
    dp.include_router(tracking.router)
    dp.include_router(start.router)

    logger.info("Starting TICKET HUNTER Telegram bot polling (Mini App hub mode)...")
    await bot.delete_webhook(drop_pending_updates=True)
    if settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://"):
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="Открыть App", web_app=WebAppInfo(url=settings.WEBAPP_URL))
        )
        logger.info("Registered Telegram Mini App menu button: %s", settings.WEBAPP_URL)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
