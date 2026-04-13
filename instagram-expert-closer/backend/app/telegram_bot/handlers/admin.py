from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
import json

from app.settings import settings
from app.core.database import get_db
from app.models.expert import Expert, CallSlot, ScheduledCall
from app.telegram_bot.keyboards.inline import (
    main_menu_keyboard,
    stats_keyboard,
    confirm_payment_keyboard,
    call_outcome_keyboard
)

router = Router()

# Фильтр для админа
def is_admin(message: types.Message) -> bool:
    return message.from_user.id == settings.TELEGRAM_ADMIN_ID

@router.message(Command("start"), is_admin)
async def cmd_start(message: types.Message):
    """Главное меню"""
    await message.answer(
        "🔥 <b>Expert Closer — Система управления</b>\n\n"
        "Выберите действие:",
        reply_markup=main_menu_keyboard()
    )

@router.message(Command("stats"), is_admin)
async def cmd_stats(message: types.Message):
    """Статистика системы"""
    async with get_db() as session:
        # Общая статистика
        total_experts = await session.scalar(select(func.count()).select_from(Expert))
        
        # По статусам
        status_counts = {}
        statuses = ['discovered', 'analyzed', 'ready_for_outreach', 'offer_sent', 
                   'in_dialog', 'call_scheduled', 'closed_won', 'closed_lost']
        
        for status in statuses:
            count = await session.scalar(
                select(func.count()).select_from(Expert).where(Expert.funnel_status == status)
            )
            status_counts[status] = count
        
        # За сегодня
        today = datetime.now().date()
        discovered_today = await session.scalar(
            select(func.count()).select_from(Expert).where(
                func.date(Expert.discovered_at) == today
            )
        )
        
        closed_today = await session.scalar(
            select(func.count()).select_from(Expert).where(
                Expert.funnel_status == 'closed_won',
                func.date(Expert.closed_at) == today
            )
        )
        
        # Созвоны на сегодня
        calls_today = await session.scalar(
            select(func.count()).select_from(ScheduledCall).where(
                func.date(ScheduledCall.slot_start) == today,
                ScheduledCall.status == 'scheduled'
            )
        )
        
        # Ожидают оплату
        pending_payments = await session.scalar(
            select(func.count()).select_from(Expert).where(
                Expert.payment_status == 'expert_claims_paid'
            )
        )
        
        # Конверсия
        conversion_rate = (status_counts['closed_won'] / status_counts['offer_sent'] * 100) \
                         if status_counts['offer_sent'] > 0 else 0
        
        # Прогноз выручки
        expected_revenue = status_counts['closed_won'] * 15000
        
        text = f"""
📊 <b>СТАТИСТИКА СИСТЕМЫ</b>

<b>Всего экспертов:</b> {total_experts}
<b>Обнаружено сегодня:</b> {discovered_today}
<b>Закрыто сегодня:</b> {closed_today}

<b>Воронка:</b>
🔍 Обнаружено: {status_counts['discovered']}
📊 Проанализировано: {status_counts['analyzed']}
✉️ Оффер отправлен: {status_counts['offer_sent']}
💬 В диалоге: {status_counts['in_dialog']}
📞 Назначен созвон: {status_counts['call_scheduled']}
✅ Закрыто сделок: {status_counts['closed_won']}
❌ Проиграно: {status_counts['closed_lost']}

<b>Конверсия:</b> {conversion_rate:.1f}%

<b>Созвоны сегодня:</b> {calls_today}
<b>Ожидают оплату:</b> {pending_payments}

<b>Прогноз выручки:</b> {expected_revenue:,} ₽
""".replace(',', ' ')
        
        await message.answer(text, reply_markup=stats_keyboard())

@router.message(Command("calls_today"), is_admin)
async def cmd_calls_today(message: types.Message):
    """Список созвонов на сегодня"""
    async with get_db() as session:
        today = datetime.now().date()
        
        query = select(ScheduledCall, Expert).join(
            Expert, ScheduledCall.expert_id == Expert.id
        ).where(
            func.date(ScheduledCall.slot_start) == today,
            ScheduledCall.status == 'scheduled'
        ).order_by(ScheduledCall.slot_start)
        
        result = await session.execute(query)
        calls = result.all()
        
        if not calls:
            await message.answer("📅 На сегодня созвонов нет")
            return
        
        text = f"📞 <b>СОЗВОНЫ НА {today.strftime('%d.%m.%Y')}</b>\n\n"
        
        for call, expert in calls:
            time_str = call.slot_start.strftime('%H:%M')
            text += f"🕐 <b>{time_str}</b> — @{expert.instagram_username}\n"
            text += f"   TG: {expert.telegram_channel_username or 'нет'}\n"
            text += f"   Подписчики: {expert.instagram_followers or '?'}\n\n"
        
        await message.answer(text)

@router.message(Command("pending"), is_admin)
async def cmd_pending_payments(message: types.Message):
    """Список ожидающих подтверждения оплаты"""
    async with get_db() as session:
        query = select(Expert).where(
            Expert.payment_status == 'expert_claims_paid'
        ).order_by(Expert.payment_claimed_at)
        
        result = await session.execute(query)
        experts = result.scalars().all()
        
        if not experts:
            await message.answer("💰 Нет ожидающих подтверждения оплат")
            return
        
        text = "💰 <b>ОЖИДАЮТ ПОДТВЕРЖДЕНИЯ ОПЛАТЫ</b>\n\n"
        
        for expert in experts:
            claimed_time = expert.payment_claimed_at.strftime('%d.%m %H:%M') if expert.payment_claimed_at else 'неизвестно'
            
            text += f"@{expert.instagram_username}\n"
            text += f"Заявлено: {claimed_time}\n"
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"payment_confirm_{expert.id}"),
                 InlineKeyboardButton(text="❌ Отклонить", callback_data=f"payment_reject_{expert.id}")]
            ])
            
            await message.answer(text, reply_markup=keyboard)
            text = ""

@router.message(Command("add_slot"), is_admin)
async def cmd_add_slot_start(message: types.Message, state: FSMContext):
    """Добавление временного слота для созвонов"""
    await message.answer(
        "📅 <b>ДОБАВЛЕНИЕ СЛОТА</b>\n\n"
        "Выберите день недели:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Понедельник", callback_data="slot_day_0")],
            [InlineKeyboardButton(text="Вторник", callback_data="slot_day_1")],
            [InlineKeyboardButton(text="Среда", callback_data="slot_day_2")],
            [InlineKeyboardButton(text="Четверг", callback_data="slot_day_3")],
            [InlineKeyboardButton(text="Пятница", callback_data="slot_day_4")],
            [InlineKeyboardButton(text="Суббота", callback_data="slot_day_5")],
            [InlineKeyboardButton(text="Воскресенье", callback_data="slot_day_6")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_slot")]
        ])
    )

@router.message(Command("close"), is_admin)
async def cmd_close_expert(message: types.Message):
    """Ручное закрытие сделки"""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer("❌ Укажите username: /close @username")
        return
    
    username = args[1].replace('@', '')
    
    async with get_db() as session:
        expert = await session.scalar(
            select(Expert).where(Expert.instagram_username == username)
        )
        
        if not expert:
            await message.answer(f"❌ Эксперт @{username} не найден")
            return
        
        expert.funnel_status = 'closed_won'
        expert.closed_at = datetime.now()
        expert.closed_by = '+'
        
        await session.commit()
        
        await message.answer(f"✅ Сделка с @{username} закрыта УСПЕШНО")
        
        # Синхронизируем с Google Sheets
        from app.services.sheets.client import sheets_client
        from app.services.sheets.sync import expert_to_dict
        await sheets_client.sync_expert(expert_to_dict(expert))

@router.message(Command("lost"), is_admin)
async def cmd_lost_expert(message: types.Message):
    """Отметить сделку как проигранную"""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer("❌ Укажите username: /lost @username")
        return
    
    username = args[1].replace('@', '')
    
    async with get_db() as session:
        expert = await session.scalar(
            select(Expert).where(Expert.instagram_username == username)
        )
        
        if not expert:
            await message.answer(f"❌ Эксперт @{username} не найден")
            return
        
        expert.funnel_status = 'closed_lost'
        expert.closed_at = datetime.now()
        expert.closed_by = '-'
        
        await session.commit()
        
        await message.answer(f"❌ Сделка с @{username} отмечена как ПРОИГРАННАЯ")

@router.message(Command("blacklist"), is_admin)
async def cmd_blacklist_expert(message: types.Message):
    """Добавить в черный список"""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer("❌ Укажите username: /blacklist @username")
        return
    
    username = args[1].replace('@', '')
    
    async with get_db() as session:
        expert = await session.scalar(
            select(Expert).where(Expert.instagram_username == username)
        )
        
        if not expert:
            await message.answer(f"❌ Эксперт @{username} не найден")
            return
        
        expert.funnel_status = 'blacklist'
        
        await session.commit()
        
        await message.answer(f"🚫 @{username} добавлен в ЧЕРНЫЙ СПИСОК")