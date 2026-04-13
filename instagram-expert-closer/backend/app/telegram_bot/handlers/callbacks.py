from aiogram import Router, F, types
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from datetime import datetime, timedelta
import json

from app.core.database import get_db
from app.models.expert import Expert, CallSlot, ScheduledCall
from app.settings import settings

router = Router()

@router.callback_query(F.data == "main_menu")
async def main_menu_callback(callback: CallbackQuery):
    """Возврат в главное меню"""
    from app.telegram_bot.keyboards.inline import main_menu_keyboard
    
    await callback.message.edit_text(
        "🔥 <b>Expert Closer — Система управления</b>\n\n"
        "Выберите действие:",
        reply_markup=main_menu_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "stats_refresh")
async def stats_refresh_callback(callback: CallbackQuery):
    """Обновление статистики"""
    from app.telegram_bot.handlers.admin import cmd_stats
    
    # Создаем фейковое сообщение для вызова cmd_stats
    fake_message = types.Message(
        message_id=callback.message.message_id,
        date=datetime.now(),
        chat=callback.message.chat,
        from_user=callback.from_user,
        text="/stats"
    )
    
    await cmd_stats(fake_message)
    await callback.answer("Обновлено")

@router.callback_query(F.data == "cancel_slot")
async def cancel_slot_callback(callback: CallbackQuery):
    """Отмена добавления слота"""
    await callback.message.edit_text("❌ Добавление слота отменено")
    await callback.answer()

@router.callback_query(F.data.startswith("schedule_call_"))
async def schedule_call_callback(callback: CallbackQuery):
    """Выбор времени для созвона с экспертом"""
    
    data = callback.data.split("_")
    expert_id = int(data[2])
    slot_time = data[3]  # формат: 2024-01-15T14:00
    
    slot_start = datetime.fromisoformat(slot_time)
    slot_end = slot_start + timedelta(minutes=45)
    
    async with get_db() as session:
        expert = await session.get(Expert, expert_id)
        
        if not expert:
            await callback.answer("Эксперт не найден", show_alert=True)
            return
        
        # Создаем запись о созвоне
        scheduled_call = ScheduledCall(
            expert_id=expert_id,
            slot_start=slot_start,
            slot_end=slot_end,
            status='scheduled'
        )
        
        session.add(scheduled_call)
        
        # Обновляем статус эксперта
        expert.funnel_status = 'call_scheduled'
        expert.call_scheduled_at = slot_start
        
        await session.commit()
        
        # Отправляем уведомление админу
        from app.telegram_bot.bot import bot
        
        await bot.send_message(
            chat_id=settings.TELEGRAM_ADMIN_ID,
            text=f"📞 <b>НАЗНАЧЕН СОЗВОН</b>\n\n"
                 f"Эксперт: @{expert.instagram_username}\n"
                 f"Время: {slot_start.strftime('%d.%m.%Y %H:%M')}\n"
                 f"Telegram: {expert.telegram_channel_username or 'нет'}"
        )
        
        await callback.message.edit_text(
            f"✅ Созвон с @{expert.instagram_username} назначен на:\n"
            f"<b>{slot_start.strftime('%d.%m.%Y %H:%M')}</b>"
        )
        
        # Синхронизируем с Google Sheets
        from app.services.sheets.client import sheets_client
        from app.services.sheets.sync import expert_to_dict
        await sheets_client.sync_expert(expert_to_dict(expert))
    
    await callback.answer("✅ Созвон назначен")

@router.callback_query(F.data.startswith("call_outcome_"))
async def call_outcome_callback(callback: CallbackQuery):
    """Результат созвона"""
    
    if callback.from_user.id != settings.TELEGRAM_ADMIN_ID:
        await callback.answer("❌ Доступ запрещен", show_alert=True)
        return
    
    data = callback.data.split("_")
    outcome = data[2]  # yes или no
    expert_id = int(data[3])
    
    async with get_db() as session:
        expert = await session.get(Expert, expert_id)
        
        if not expert:
            await callback.answer("Эксперт не найден", show_alert=True)
            return
        
        expert.call_outcome = '+' if outcome == 'yes' else '-'
        
        if outcome == 'yes':
            expert.funnel_status = 'call_completed_yes'
            expert.payment_status = 'requested'
            
            # Отправляем реквизиты для оплаты
            payment_text = f"""
💰 <b>РЕКВИЗИТЫ ДЛЯ ОПЛАТЫ</b>

Фиксированная плата: <b>15 000 ₽</b>

💳 Карта Т-Банк: <code>{settings.TINKOFF_CARD}</code>
📱 СБП по номеру: <code>{settings.TINKOFF_PHONE}</code>

После оплаты напишите "Оплатил" в этот чат.
"""
            # Здесь нужно отправить сообщение эксперту через рабочий аккаунт
            from app.services.outreach.message_sender import send_telegram_message
            await send_telegram_message(expert, payment_text)
            
        else:
            expert.funnel_status = 'call_completed_no'
        
        await session.commit()
        
        await callback.message.edit_text(
            f"{'✅' if outcome == 'yes' else '❌'} Результат созвона с @{expert.instagram_username} зафиксирован"
        )
        
        # Синхронизируем с Google Sheets
        from app.services.sheets.client import sheets_client
        from app.services.sheets.sync import expert_to_dict
        await sheets_client.sync_expert(expert_to_dict(expert))
    
    await callback.answer()