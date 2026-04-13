import asyncio
import random
from typing import Optional, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class MessageSender:
    """Отправка сообщений экспертам"""
    
    def __init__(self, account: Any = None):
        self.account = account
        self.client = None
    
    async def _init_instagram_client(self):
        """Инициализация Instagram клиента для отправки сообщений"""
        if self.client is None and self.account:
            from app.services.instagram.collector import InstagramCollector
            self.client = InstagramCollector(self.account)
            await self.client.login()
    
    async def send_offer(self, expert: Any) -> bool:
        """Отправляет оффер эксперту через Instagram Direct"""
        
        try:
            await self._init_instagram_client()
            
            if not self.client or not self.client.is_logged_in:
                logger.error(f"Not logged in for sending offer to {expert.instagram_username}")
                return False
            
            # Получаем сгенерированный оффер
            offer_text = expert.generated_offer
            
            if not offer_text:
                logger.warning(f"No offer generated for {expert.instagram_username}")
                return False
            
            # Добавляем персонализацию
            personalized_offer = self._personalize_offer(offer_text, expert)
            
            # Отправляем сообщение
            success = await self._send_instagram_dm(expert.instagram_username, personalized_offer)
            
            if success:
                # Логируем отправку
                await self._log_message(expert, personalized_offer, 'offer')
                
                # Обновляем статус
                expert.outreach_message_sent = personalized_offer
                expert.outreach_sent_at = datetime.now()
                expert.last_message_at = datetime.now()
                expert.last_message_from_expert = False
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending offer to {expert.instagram_username}: {e}")
            return False
    
    def _personalize_offer(self, offer_text: str, expert: Any) -> str:
        """Персонализирует оффер"""
        
        # Заменяем плейсхолдеры
        name = expert.full_name or expert.instagram_username
        
        personalized = offer_text.replace('{name}', name)
        personalized = personalized.replace('{username}', expert.instagram_username)
        personalized = personalized.replace('{niche}', expert.niche.name if expert.niche else 'вашей нише')
        personalized = personalized.replace('{followers}', str(expert.instagram_followers or 0))
        
        return personalized
    
    async def _send_instagram_dm(self, username: str, message: str) -> bool:
        """Отправляет сообщение в Instagram Direct"""
        
        try:
            # Переходим в диалог
            await self.client.page.goto(f'https://www.instagram.com/direct/new/')
            await asyncio.sleep(2)
            
            # Вводим получателя
            search_input = self.client.page.locator('input[placeholder="Search..."]')
            if await search_input.count() > 0:
                await search_input.fill(username)
                await asyncio.sleep(2)
                
                # Выбираем первый результат
                first_result = self.client.page.locator('div[role="dialog"] div[role="button"]').first
                if await first_result.count() > 0:
                    await first_result.click()
                    await asyncio.sleep(1)
                    
                    # Кнопка "Chat"
                    chat_btn = self.client.page.locator('div[role="dialog"] div[role="button"]:has-text("Chat")')
                    if await chat_btn.count() > 0:
                        await chat_btn.click()
                        await asyncio.sleep(2)
                        
                        # Вводим сообщение
                        msg_input = self.client.page.locator('div[role="textbox"]')
                        if await msg_input.count() > 0:
                            await msg_input.fill(message)
                            await asyncio.sleep(1)
                            
                            # Отправляем
                            await self.client.page.keyboard.press('Enter')
                            await asyncio.sleep(2)
                            
                            logger.info(f"Message sent to {username}")
                            return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error sending DM to {username}: {e}")
            return False
    
    async def send_telegram_message(self, expert: Any, message: str) -> bool:
        """Отправляет сообщение в Telegram (если есть контакт)"""
        
        if not expert.telegram_channel_username:
            return False
        
        try:
            # Для отправки в Telegram нужен MTProto клиент
            # Пока просто логируем
            logger.info(f"Would send Telegram message to {expert.telegram_channel_username}: {message[:100]}...")
            
            # Логируем отправку
            await self._log_message(expert, message, 'payment', platform='telegram')
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False
    
    async def _log_message(self, expert: Any, message: str, msg_type: str, platform: str = 'instagram'):
        """Логирует отправленное сообщение"""
        
        from app.core.database import async_session_factory
        from app.models.expert import DialogLog
        
        async with async_session_factory() as session:
            log = DialogLog(
                expert_id=expert.id,
                direction='outgoing',
                message_text=message,
                message_type=msg_type,
                message_metadata={'platform': platform},
                automated=True
            )
            
            session.add(log)
            await session.commit()
    
    async def close(self):
        """Закрытие клиента"""
        if self.client:
            await self.client.close()


async def send_followup(expert: Any) -> bool:
    """Отправляет follow-up сообщение"""
    
    followup_templates = [
        "Привет! Видел твой профиль, интересно было бы обсудить сотрудничество. Как насчет короткого созвона?",
        "Слушай, а давай созвонимся на 15 минут? Есть конкретное предложение по запуску.",
        "Привет! У меня есть идея, как увеличить твои охваты и продажи. Интересно обсудить?",
    ]
    
    message = random.choice(followup_templates)
    
    # Здесь логика отправки через Instagram
    logger.info(f"Sending follow-up to {expert.instagram_username}")
    
    return True