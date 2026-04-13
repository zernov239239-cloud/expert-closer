from celery import Task
from app.workers.celery_app import celery_app
from app.core.database import async_session_factory
from app.models.expert import Expert, ScheduledCall
from app.models.account import InstagramAccount
from sqlalchemy import select
from datetime import datetime, timedelta
import asyncio
import logging

logger = logging.getLogger(__name__)

class DatabaseTask(Task):
    _db = None
    
    @property
    def db(self):
        if self._db is None:
            self._db = async_session_factory()
        return self._db
    
    def after_return(self, *args, **kwargs):
        if self._db is not None:
            asyncio.run(self._db.close())
            self._db = None

@celery_app.task(base=DatabaseTask, bind=True)
async def send_outreach_messages_task(self, limit: int = 10):
    """Отправка офферов экспертам"""
    
    logger.info(f"Sending outreach messages, limit={limit}")
    
    # Получаем экспертов, готовых к рассылке
    experts = await self.db.execute(
        select(Expert).where(
            Expert.funnel_status == 'ready_for_outreach',
            Expert.generated_offer.isnot(None)
        ).order_by(
            Expert.overall_priority_score.desc().nullslast()
        ).limit(limit)
    )
    experts = experts.scalars().all()
    
    if not experts:
        logger.info("No experts ready for outreach")
        return {"status": "no_experts"}
    
    sent = 0
    for expert in experts:
        try:
            # Получаем свободный аккаунт для отправки
            account = await self.db.scalar(
                select(InstagramAccount).where(
                    InstagramAccount.is_active == True,
                    InstagramAccount.current_status == 'ready',
                    InstagramAccount.daily_actions_count < InstagramAccount.max_daily_actions
                ).limit(1)
            )
            
            if not account:
                logger.warning("No available accounts for outreach")
                break
            
            account.current_status = 'messaging'
            await self.db.commit()
            
            try:
                from app.services.outreach.message_sender import MessageSender
                sender = MessageSender(account)
                
                success = await sender.send_offer(expert)
                
                if success:
                    expert.funnel_status = 'offer_sent'
                    expert.outreach_sent_at = datetime.now()
                    expert.outreach_account_used = account.id
                    
                    account.daily_actions_count += 1
                    
                    sent += 1
                    
                    # Синхронизируем с Google Sheets
                    from app.services.sheets.sync import sync_expert_to_sheets
                    await sync_expert_to_sheets(expert)
                
                await self.db.commit()
                
            finally:
                account.current_status = 'ready'
                await self.db.commit()
                
        except Exception as e:
            logger.error(f"Error sending to {expert.instagram_username}: {e}")
    
    logger.info(f"Sent {sent} outreach messages")
    return {"status": "success", "sent": sent}

@celery_app.task(name="app.workers.tasks_outreach.send_call_reminders")
async def send_call_reminders():
    """Отправка напоминаний о созвонах"""
    
    logger.info("Sending call reminders")
    
    async with async_session_factory() as session:
        # Созвоны через час
        in_one_hour = datetime.now() + timedelta(hours=1)
        
        upcoming_calls = await session.execute(
            select(ScheduledCall, Expert).join(
                Expert, ScheduledCall.expert_id == Expert.id
            ).where(
                ScheduledCall.status == 'scheduled',
                ScheduledCall.slot_start <= in_one_hour,
                ScheduledCall.slot_start > datetime.now(),
                ScheduledCall.reminder_sent == False
            )
        )
        
        calls = upcoming_calls.all()
        
        sent = 0
        for call, expert in calls:
            # Отправляем напоминание админу
            from app.telegram_bot.bot import bot
            from app.settings import settings
            
            time_str = call.slot_start.strftime('%H:%M')
            
            await bot.send_message(
                chat_id=settings.TELEGRAM_ADMIN_ID,
                text=f"🔔 <b>НАПОМИНАНИЕ О СОЗВОНЕ</b>\n\n"
                     f"Через час в {time_str}\n"
                     f"Эксперт: @{expert.instagram_username}\n"
                     f"Telegram: {expert.telegram_channel_username or 'нет'}"
            )
            
            call.reminder_sent = True
            sent += 1
        
        await session.commit()
    
    logger.info(f"Sent {sent} reminders")
    return {"status": "success", "sent": sent}

@celery_app.task(name="app.workers.tasks_outreach.check_stuck_dialogs")
async def check_stuck_dialogs():
    """Проверка зависших диалогов"""
    
    logger.info("Checking stuck dialogs")
    
    async with async_session_factory() as session:
        # Диалоги без ответа более 3 дней
        three_days_ago = datetime.now() - timedelta(days=3)
        
        stuck = await session.execute(
            select(Expert).where(
                Expert.funnel_status == 'in_dialog',
                Expert.last_message_at < three_days_ago,
                Expert.last_message_from_expert == False
            )
        )
        
        stuck_experts = stuck.scalars().all()
        
        # Отправляем follow-up
        sent = 0
        for expert in stuck_experts:
            from app.services.outreach.message_sender import send_followup
            success = await send_followup(expert)
            
            if success:
                expert.last_message_at = datetime.now()
                sent += 1
        
        await session.commit()
    
    logger.info(f"Sent {sent} follow-ups")
    return {"status": "success", "followups_sent": sent}

@celery_app.task(base=DatabaseTask, bind=True)
async def generate_offers_for_ready_experts(self, limit: int = 20):
    """Генерация офферов для экспертов, готовых к рассылке"""
    
    logger.info(f"Generating offers, limit={limit}")
    
    experts = await self.db.execute(
        select(Expert).where(
            Expert.funnel_status == 'analyzed',
            Expert.generated_offer.is_(None),
            Expert.instagram_bio.isnot(None)
        ).limit(limit)
    )
    experts = experts.scalars().all()
    
    if not experts:
        return {"status": "no_experts"}
    
    from app.services.llm.deepseek_client import deepseek_client
    
    generated = 0
    for expert in experts:
        try:
            # Определяем боли на основе контент-гэпов
            pain_points = []
            if expert.instagram_content_gaps:
                pain_points = [g.get('description', '') for g in expert.instagram_content_gaps[:3]]
            
            if not pain_points:
                pain_points = ["мало охватов", "нет продаж", "сложно масштабироваться"]
            
            # Генерируем оффер
            offer = await deepseek_client.generate_offer(
                expert_name=expert.full_name or expert.instagram_username,
                niche=expert.niche.name if expert.niche else "бизнес",
                followers=expert.instagram_followers or 0,
                pain_points=pain_points,
                psychotype=expert.psychotype or "rational",
                telegram_subscribers=expert.telegram_subscribers
            )
            
            expert.generated_offer = offer
            expert.funnel_status = 'ready_for_outreach'
            
            generated += 1
            
        except Exception as e:
            logger.error(f"Error generating offer for {expert.instagram_username}: {e}")
    
    await self.db.commit()
    
    logger.info(f"Generated {generated} offers")
    return {"status": "success", "generated": generated}