from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="stats_refresh")],
        [InlineKeyboardButton(text="📞 Созвоны сегодня", callback_data="calls_today")],
        [InlineKeyboardButton(text="💰 Ожидают оплату", callback_data="pending_payments")],
        [InlineKeyboardButton(text="📅 Добавить слот", callback_data="add_slot")],
        [InlineKeyboardButton(text="🔄 Обновить", callback_data="main_menu")]
    ])

def stats_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура статистики"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Обновить", callback_data="stats_refresh")],
        [InlineKeyboardButton(text="📞 Созвоны сегодня", callback_data="calls_today")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ])

def confirm_payment_keyboard(expert_id: int) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения оплаты"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"payment_confirm_{expert_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"payment_reject_{expert_id}")
        ]
    ])

def call_outcome_keyboard(expert_id: int) -> InlineKeyboardMarkup:
    """Клавиатура результата созвона"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Закрыл (+)", callback_data=f"call_outcome_yes_{expert_id}"),
            InlineKeyboardButton(text="❌ Не закрыл (-)", callback_data=f"call_outcome_no_{expert_id}")
        ]
    ])

def schedule_time_keyboard(expert_id: int, available_slots: list) -> InlineKeyboardMarkup:
    """Клавиатура выбора времени для созвона"""
    buttons = []
    
    for slot in available_slots[:6]:  # Показываем до 6 слотов
        time_str = slot.strftime('%d.%m %H:%M')
        buttons.append([
            InlineKeyboardButton(
                text=f"🕐 {time_str}",
                callback_data=f"schedule_call_{expert_id}_{slot.isoformat()}"
            )
        ])
    
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def expert_actions_keyboard(expert_id: int) -> InlineKeyboardMarkup:
    """Клавиатура действий с экспертом"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Закрыть сделку", callback_data=f"close_expert_{expert_id}")],
        [InlineKeyboardButton(text="❌ Проиграно", callback_data=f"lost_expert_{expert_id}")],
        [InlineKeyboardButton(text="🚫 В черный список", callback_data=f"blacklist_expert_{expert_id}")],
        [InlineKeyboardButton(text="📞 Назначить созвон", callback_data=f"schedule_expert_{expert_id}")]
    ])