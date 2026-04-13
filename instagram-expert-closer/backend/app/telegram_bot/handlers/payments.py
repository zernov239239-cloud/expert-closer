from aiogram import Router, F, types
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.core.database import get_db
from app.models.expert import Expert
from app.telegram_bot.keyboards.inline import confirm_payment_keyboard
from app.settings import settings

router = Router()

@router.callback_query(F.data.startswith("payment_"))
async def handle_payment_callback(callback: CallbackQuery):
    """Обработка подтверждения/отклонения оплаты"""
    
    if callback.from_user.id != settings.TELEGRAM_ADMIN_ID:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return
    
    data = callback.data.split("_")
    action = data[1]  # confirm или reject
    expert_id = int(data[2])
    
    async with get_db() as session:
        expert = await session.get(Expert, expert_id)
        
        if not expert:
            await callback.answer("Эксперт не найден", show_alert=True)
            return
        
        if action == "confirm":
            expert.payment_status = 'confirmed_by_admin'
            expert.payment_confirmed_by = '+'
            expert.payment_confirmed_at = datetime.now()
            expert.funnel_status = 'payment_received'
            
            text = f"✅ Оплата от @{expert.instagram_username} ПОДТВЕРЖДЕНА\n"
            text += f"Сумма: {expert.payment_expected_amount} ₽"
            
            # Отправляем уведомление в рабочий чат
            from app.telegram_bot.bot import bot
            try:
                await bot.send_message(
                    chat_id=settings.TELEGRAM_ADMIN_ID,
                    text=f"💰 <b>ОПЛАТА ПОДТВЕРЖДЕНА</b>\n\n"
                         f"Эксперт: @{expert.instagram_username}\n"
                         f"Сумма: {expert.payment_expected_amount} ₽\n"
                         f"Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
                )
            except:
                pass
            
        else:  # reject
            expert.payment_status = 'rejected_by_admin'
            expert.payment_confirmed_by = '-'
            
            text = f"❌ Оплата от @{expert.instagram_username} ОТКЛОНЕНА"
        
        await session.commit()
        
        await callback.message.edit_text(text)
        await callback.answer()
        
        # Синхронизируем с Google Sheets
        from app.services.sheets.client import sheets_client
        from app.services.sheets.sync import expert_to_dict
        await sheets_client.sync_expert(expert_to_dict(expert))

@router.callback_query(F.data.startswith("slot_day_"))
async def handle_slot_day(callback: CallbackQuery):
    """Выбор дня недели для слота"""
    
    if callback.from_user.id != settings.TELEGRAM_ADMIN_ID:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return
    
    day = int(callback.data.split("_")[2])
    
    days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    
    await callback.message.edit_text(
        f"📅 Выбран день: <b>{days[day]}</b>\n\n"
        f"Введите время в формате ЧЧ:ММ-ЧЧ:ММ\n"
        f"Например: 14:00-15:00",
        reply_markup=None
    )
    
    from app.telegram_bot.states.dialog_states import SlotStates
    from aiogram.fsm.context import FSMContext
    
    state = FSMContext(storage=callback.message.bot.storage, key=callback.message.chat.id)
    await state.set_state(SlotStates.waiting_time)
    await state.update_data(day=day)