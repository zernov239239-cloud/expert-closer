from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy import select
from datetime import datetime
import logging

from app.core.database import get_db
from app.models.expert import Expert, DialogLog
from app.telegram_bot.states.dialog_states import DialogStates
from app.services.outreach.dialog_manager import DialogManager

router = Router()
logger = logging.getLogger(__name__)

dialog_manager = DialogManager()

@router.message(F.chat.type == "private")
async def handle_dialog_message(message: Message, state: FSMContext):
    """Обработка входящих сообщений от экспертов"""
    
    # Ищем эксперта по chat_id
    async with get_db() as session:
        expert = await session.scalar(
            select(Expert).where(Expert.telegram_channel_id == message.chat.id)
        )
        
        if not expert:
            # Проверяем, может это новый диалог
            return
        
        # Логируем входящее сообщение
        log = DialogLog(
            expert_id=expert.id,
            direction='incoming',
            message_text=message.text,
            message_type='other',
            automated=False
        )
        session.add(log)
        
        # Обрабатываем сообщение и генерируем ответ
        response = await dialog_manager.process_incoming_message(expert, message.text)
        
        if response:
            # Отправляем ответ
            await message.answer(response)
            
            # Логируем ответ
            response_log = DialogLog(
                expert_id=expert.id,
                direction='outgoing',
                message_text=response,
                message_type='response',
                automated=True
            )
            session.add(response_log)
            
            # Обновляем статус эксперта
            expert.last_message_at = datetime.now()
            expert.last_message_from_expert = False
        
        await session.commit()