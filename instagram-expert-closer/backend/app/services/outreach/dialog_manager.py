from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DialogManager:
    """Управление диалогами с экспертами"""
    
    def __init__(self):
        self.objection_handlers = {
            'price': self._handle_price_objection,
            'time': self._handle_time_objection,
            'trust': self._handle_trust_objection,
            'experience': self._handle_experience_objection,
            'competition': self._handle_competition_objection,
            'unknown': self._handle_unknown_objection,
        }
    
    async def process_incoming_message(self, expert: Any, message: str) -> Optional[str]:
        """Обрабатывает входящее сообщение и возвращает ответ"""
        
        # Определяем тип сообщения
        msg_type = self._classify_message(message)
        
        # Логируем
        await self._log_incoming(expert, message, msg_type)
        
        # Обновляем статус эксперта
        expert.last_message_at = datetime.now()
        expert.last_message_from_expert = True
        
        # Генерируем ответ в зависимости от статуса и типа сообщения
        response = None
        
        if expert.funnel_status == 'offer_sent':
            # Первый ответ на оффер
            response = await self._handle_first_response(expert, message, msg_type)
            expert.funnel_status = 'in_dialog'
            
        elif expert.funnel_status == 'in_dialog':
            # Продолжение диалога
            response = await self._handle_dialog(expert, message, msg_type)
            
        elif expert.funnel_status == 'objection_handling':
            # Работа с возражениями
            response = await self._handle_objection(expert, message)
            
        elif expert.funnel_status == 'call_scheduled':
            # Подтверждение созвона
            response = self._handle_call_confirmation(expert, message)
        
        # Логируем ответ
        if response:
            await self._log_outgoing(expert, response, 'response')
        
        return response
    
    def _classify_message(self, message: str) -> str:
        """Классифицирует тип сообщения"""
        
        message_lower = message.lower()
        
        # Интерес/согласие
        interest_keywords = ['интересно', 'расскажи', 'подробнее', 'давай', 'готов', 'слушаю']
        if any(kw in message_lower for kw in interest_keywords):
            return 'interest'
        
        # Возражения по цене
        price_keywords = ['дорого', 'цена', 'стоимость', 'бюджет', 'деньги', 'платить', '15000']
        if any(kw in message_lower for kw in price_keywords):
            return 'price_objection'
        
        # Возражения по времени
        time_keywords = ['времени нет', 'занят', 'некогда', 'позже', 'потом']
        if any(kw in message_lower for kw in time_keywords):
            return 'time_objection'
        
        # Недоверие
        trust_keywords = ['обман', 'развод', 'мошенник', 'гарантии', 'доказательства']
        if any(kw in message_lower for kw in trust_keywords):
            return 'trust_objection'
        
        # Вопрос про опыт
        experience_keywords = ['опыт', 'кейсы', 'результаты', 'клиенты', 'работал']
        if any(kw in message_lower for kw in experience_keywords):
            return 'experience_question'
        
        # Отказ
        no_keywords = ['нет', 'не надо', 'не интересно', 'отстань', 'спам']
        if any(kw in message_lower for kw in no_keywords):
            return 'rejection'
        
        return 'unknown'
    
    async def _handle_first_response(self, expert: Any, message: str, msg_type: str) -> str:
        """Обрабатывает первый ответ на оффер"""
        
        if msg_type == 'interest':
            return (
                f"Отлично! Смотри, я проанализировал твой аккаунт. "
                f"У тебя {expert.instagram_followers} подписчиков, но охваты можно увеличить в 2-3 раза. "
                f"Я делаю запуски инфопродуктов и беру 50% с продаж + 15к фикс перед стартом. "
                f"Давай созвонимся на 15 минут, расскажу детали?"
            )
        
        elif msg_type == 'price_objection':
            expert.funnel_status = 'objection_handling'
            return (
                f"Понимаю, 15к звучит как риск. Но давай посчитаем: "
                f"с твоей аудиторией в {expert.instagram_followers} человек, "
                f"даже при конверсии 1% в продукт за 5000₽ — это уже {expert.instagram_followers * 0.01 * 5000:,.0f}₽. "
                f"Моя комиссия окупается с первых продаж. Созвон на 15 минут?"
            )
        
        elif msg_type == 'time_objection':
            return (
                f"Понимаю, времени мало. Поэтому я беру ВСЮ операционку на себя. "
                f"Тебе нужно только 15 минут на созвон и потом согласовывать контент. "
                f"Когда удобно?"
            )
        
        elif msg_type == 'rejection':
            expert.funnel_status = 'closed_lost'
            expert.closed_at = datetime.now()
            expert.closed_by = '-'
            return "Ок, удачи в развитии! Если передумаешь — пиши."
        
        else:
            return (
                f"Смотри, я делаю запуски для экспертов. "
                f"Проанализировал твой аккаунт — есть потенциал роста в 2-3 раза. "
                f"Давай созвонимся на 15 минут, расскажу как?"
            )
    
    async def _handle_dialog(self, expert: Any, message: str, msg_type: str) -> str:
        """Продолжение диалога"""
        
        if msg_type == 'interest':
            return (
                f"Супер! Давай выберем время для созвона. "
                f"У меня есть окна завтра в 14:00 и 16:00. Когда удобно?"
            )
        
        elif 'objection' in msg_type:
            expert.funnel_status = 'objection_handling'
            return await self._handle_objection(expert, message)
        
        elif msg_type == 'experience_question':
            return (
                f"За последний год сделал 20+ запусков в разных нишах. "
                f"Средний ROI 300-500%. Конкретные цифры могу показать на созвоне. "
                f"Когда удобно?"
            )
        
        else:
            return (
                f"Давай созвонимся, за 15 минут все расскажу и покажу кейсы. "
                f"Когда удобно?"
            )
    
    async def _handle_objection(self, expert: Any, message: str) -> str:
        """Обрабатывает возражения"""
        
        msg_lower = message.lower()
        
        # Определяем тип возражения
        objection_type = 'unknown'
        for key in self.objection_handlers.keys():
            if key in msg_lower or self._check_objection_keywords(msg_lower, key):
                objection_type = key
                break
        
        handler = self.objection_handlers.get(objection_type, self._handle_unknown_objection)
        return await handler(expert, message)
    
    def _check_objection_keywords(self, text: str, obj_type: str) -> bool:
        """Проверяет ключевые слова для типа возражения"""
        
        keywords = {
            'price': ['дорого', 'цена', 'стоимость', 'бюджет', 'деньги'],
            'time': ['времени', 'занят', 'некогда', 'позже'],
            'trust': ['обман', 'развод', 'гарантии', 'доверие'],
            'experience': ['опыт', 'кейсы', 'результаты'],
        }
        
        return any(kw in text for kw in keywords.get(obj_type, []))
    
    async def _handle_price_objection(self, expert: Any, message: str) -> str:
        """Обработка возражения по цене"""
        
        followers = expert.instagram_followers or 5000
        potential = int(followers * 0.01 * 5000)
        
        return (
            f"Давай посчитаем вместе. Твоя аудитория — {followers} человек. "
            f"Продашь продукт за 5000₽ всего 1% аудитории — это уже {potential:,}₽. "
            f"Мои 15к — это меньше 1% от потенциальной выручки. Плюс я беру на себя "
            f"всю техническую работу. Риск минимальный, а потенциал огромный. Созвон?"
        )
    
    async def _handle_time_objection(self, expert: Any, message: str) -> str:
        """Обработка возражения по времени"""
        
        return (
            f"Я на это и нужен — чтобы ты не тратил время. "
            f"С тебя только 15 минут на созвон и финальное согласование. "
            f"Всё остальное делаю я. Давай попробуем?"
        )
    
    async def _handle_trust_objection(self, expert: Any, message: str) -> str:
        """Обработка возражения по доверию"""
        
        return (
            f"Понимаю сомнения. Давай на созвоне покажу реальные кейсы с цифрами, "
            f"скрины выплат, отзывы. Работаю по договору, все прозрачно. "
            f"15 минут твоего времени — и ты поймешь, стоит ли работать. Когда удобно?"
        )
    
    async def _handle_competition_objection(self, expert: Any, message: str) -> str:
        """Обработка возражения про конкуренцию"""
        
        return (
            f"Конкуренция — это хорошо, значит ниша живая. "
            f"Но у тебя свой уникальный стиль и экспертиза. "
            f"Я помогу это упаковать так, что ты будешь выделяться. Созвон?"
        )
    
    async def _handle_unknown_objection(self, expert: Any, message: str) -> str:
        """Обработка неизвестного возражения"""
        
        return (
            f"Давай созвонимся и обсудим детально. "
            f"За 15 минут я отвечу на все вопросы и покажу, как это работает. "
            f"Когда удобно?"
        )
    
    def _handle_call_confirmation(self, expert: Any, message: str) -> str:
        """Обработка подтверждения созвона"""
        
        msg_lower = message.lower()
        
        if any(word in msg_lower for word in ['да', 'ок', 'хорошо', 'договорились', 'жду']):
            return (
                f"Отлично! Жду на созвоне. Если будут вопросы — пиши. "
                f"До связи!"
            )
        
        elif any(word in msg_lower for word in ['нет', 'отмена', 'перенести']):
            return (
                f"Ок, давай перенесем. Какое время удобно?"
            )
        
        else:
            return f"Жду на созвоне!"
    
    async def _log_incoming(self, expert: Any, message: str, msg_type: str):
        """Логирует входящее сообщение"""
        
        from app.core.database import async_session_factory
        from app.models.expert import DialogLog
        
        async with async_session_factory() as session:
            log = DialogLog(
                expert_id=expert.id,
                direction='incoming',
                message_text=message,
                message_type=msg_type,
                automated=False
            )
            
            session.add(log)
            await session.commit()
    
    async def _log_outgoing(self, expert: Any, message: str, msg_type: str):
        """Логирует исходящее сообщение"""
        
        from app.core.database import async_session_factory
        from app.models.expert import DialogLog
        
        async with async_session_factory() as session:
            log = DialogLog(
                expert_id=expert.id,
                direction='outgoing',
                message_text=message,
                message_type=msg_type,
                automated=True
            )
            
            session.add(log)
            await session.commit()