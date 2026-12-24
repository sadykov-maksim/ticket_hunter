from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message, PreCheckoutQuery

from app.database import AsyncSessionLocal
from app.services.payments import confirm_stars_payment
from app.worker.tasks import check_event_group
from bot.keyboards import back_to_menu_keyboard

router = Router(name="payments")


@router.pre_checkout_query()
async def process_pre_checkout(query: PreCheckoutQuery) -> None:
    if not query.invoice_payload.startswith("th:"):
        await query.answer(ok=False, error_message="Некорректный идентификатор счёта.")
        return
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def process_successful_payment(message: Message) -> None:
    sp = message.successful_payment
    async with AsyncSessionLocal() as session:
        payment, task = await confirm_stars_payment(
            session=session,
            invoice_payload=sp.invoice_payload,
            telegram_payment_charge_id=sp.telegram_payment_charge_id,
            provider_payment_charge_id=sp.provider_payment_charge_id,
        )
        event_id = task.event_id
        task_id = task.id
        stars = payment.amount_stars
        await session.commit()

    # Kick off an immediate first check via Celery
    try:
        check_event_group.delay(event_id)
    except Exception:
        pass

    await message.answer(
        f"✅ <b>Оплата прошла успешно ({stars} ⭐)!</b>\n\n"
        f"Мониторинг <b>#{task_id}</b> активирован.\n"
        "Я буду автоматически проверять наличие билетов и сразу пришлю уведомление, "
        "когда появятся подходящие варианты.\n\n"
        "Управлять отслеживанием можно в разделе «🎫 Мои отслеживания».",
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )
