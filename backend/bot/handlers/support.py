from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import SupportTicket
from bot.db_helpers import ensure_user
from bot.keyboards import back_to_menu_keyboard, cancel_to_menu_keyboard
from bot.states import SupportStates

router = Router(name="support")


@router.callback_query(F.data == "menu_support")
async def cb_menu_support(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SupportStates.waiting_message)
    await callback.message.answer(
        "💬 <b>Поддержка TICKET HUNTER</b>\n\n"
        "Опишите ваш вопрос или проблему (например, по оплате, возврату или мероприятию). "
        "Мы передадим обращение администратору.\n\n"
        f"Прямой контакт: {settings.SUPPORT_USERNAME}",
        reply_markup=cancel_to_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(SupportStates.waiting_message)
async def handle_support_message(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if len(text) < 3:
        await message.answer(
            "Пожалуйста, опишите вопрос чуть подробнее.",
            reply_markup=cancel_to_menu_keyboard(),
        )
        return
    await state.clear()
    async with AsyncSessionLocal() as session:
        user, _ = await ensure_user(session, message.from_user)
        ticket = SupportTicket(user_id=user.id, subject="Обращение из бота", message=text)
        session.add(ticket)
        await session.commit()
        ticket_id = ticket.id

    await message.answer(
        f"✅ Обращение <b>#{ticket_id}</b> зарегистрировано. Администратор ответит прямо в этот чат.",
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )
