from celery import Task
from app.workers.celery_app import celery_app
from app.core.database import async_session_factory
from app.models.expert import Expert
from app.models.account import InstagramAccount, InstagramAccountStats
from app.models.niche import Niche, ParseSource
from sqlalchemy import select, update
from datetime import datetime, date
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

@celery_app.task(base=DatabaseTask, bind=True, max_retries=3)
async def start_parsing_task(
    self,
    niche_id: int,
    source_type: str,
    source_value: str,
    max_experts: int = 100
):
    """Основная задача парсинга экспертов"""
    
    logger.info(f"Starting parsing: niche={niche_id}, source={source_value}, max={max_experts}")
    
    try:
        # Получаем свободный аккаунт
        account = await self.db.scalar(
            select(InstagramAccount).where(
                InstagramAccount.is_active == True,
                InstagramAccount.current_status == 'ready',
                InstagramAccount.daily_actions_count < InstagramAccount.max_daily_actions
            ).limit(1)
        )
        
        if not account:
            logger.warning("No available Instagram accounts")
            self.retry(countdown=60)
            return
        
        # Блокируем аккаунт
        account.current_status = 'parsing'
        account.last_used_at = datetime.now()
        await self.db.commit()
        
        try:
            # Запускаем парсинг
            from app.services.instagram.collector import InstagramCollector
            collector = InstagramCollector(account)
            
            experts_found = await collector.parse_experts(
                source_type=source_type,
                source_value=source_value,
                max_experts=max_experts,
                niche_id=niche_id
            )
            
            # Обновляем статистику
            await update_account_stats(account.id, profiles_viewed=experts_found)
            
            # Обновляем источник
            source = await self.db.scalar(
                select(ParseSource).where(
                    ParseSource.niche_id == niche_id,
                    ParseSource.source_value == source_value
                )
            )
            if source:
                source.last_parsed_at = datetime.now().isoformat()
                source.experts_found += experts_found
                await self.db.commit()
            
            logger.info(f"Parsing completed: found {experts_found} experts")
            
            # Запускаем анализ найденных экспертов
            from app.workers.tasks_analytics import analyze_new_experts_task
            analyze_new_experts_task.delay(niche_id)
            
            return {"status": "success", "experts_found": experts_found}
            
        finally:
            # Разблокируем аккаунт
            account.current_status = 'ready'
            await self.db.commit()
            
    except Exception as e:
        logger.error(f"Parsing error: {e}")
        self.retry(countdown=300, exc=e)

@celery_app.task(base=DatabaseTask, bind=True)
async def parse_influencer_followers_task(
    self,
    username: str,
    max_followers: int = 100
):
    """Парсинг подписчиков инфлюенсера"""
    
    logger.info(f"Parsing followers of {username}, max={max_followers}")
    
    account = await self.db.scalar(
        select(InstagramAccount).where(
            InstagramAccount.is_active == True,
            InstagramAccount.current_status == 'ready'
        ).limit(1)
    )
    
    if not account:
        logger.warning("No available Instagram accounts")
        return {"status": "error", "reason": "no_accounts"}
    
    account.current_status = 'parsing'
    await self.db.commit()
    
    try:
        from app.services.instagram.collector import InstagramCollector
        collector = InstagramCollector(account)
        
        followers = await collector.get_followers(username, max_followers)
        
        # Сохраняем подписчиков как потенциальных экспертов
        saved = 0
        for follower in followers:
            existing = await self.db.scalar(
                select(Expert).where(Expert.instagram_username == follower['username'])
            )
            
            if not existing:
                expert = Expert(
                    instagram_username=follower['username'],
                    instagram_user_id=follower.get('pk'),
                    full_name=follower.get('full_name'),
                    discovered_by_source=f"followers_of_{username}"
                )
                self.db.add(expert)
                saved += 1
        
        await self.db.commit()
        
        await update_account_stats(account.id, followers_parsed=len(followers))
        
        return {"status": "success", "followers_found": len(followers), "saved": saved}
        
    except Exception as e:
        logger.error(f"Followers parsing error: {e}")
        return {"status": "error", "reason": str(e)}
    finally:
        account.current_status = 'ready'
        await self.db.commit()

@celery_app.task(name="app.workers.tasks_parsing.reset_daily_account_stats")
async def reset_daily_account_stats():
    """Сброс дневной статистики аккаунтов"""
    
    logger.info("Resetting daily account stats")
    
    async with async_session_factory() as session:
        # Сбрасываем счетчики
        await session.execute(
            update(InstagramAccount).values(daily_actions_count=0)
        )
        await session.commit()
    
    return {"status": "success"}

async def update_account_stats(account_id: int, **kwargs):
    """Обновление статистики аккаунта"""
    
    async with async_session_factory() as session:
        today = date.today()
        
        stats = await session.scalar(
            select(InstagramAccountStats).where(
                InstagramAccountStats.account_id == account_id,
                InstagramAccountStats.date == today
            )
        )
        
        if not stats:
            stats = InstagramAccountStats(
                account_id=account_id,
                date=today
            )
            session.add(stats)
        
        for key, value in kwargs.items():
            if hasattr(stats, key):
                current = getattr(stats, key) or 0
                setattr(stats, key, current + value)
        
        # Обновляем total_actions
        stats.total_actions = sum([
            stats.profiles_viewed or 0,
            stats.followers_parsed or 0,
            stats.posts_analyzed or 0,
            stats.messages_sent or 0
        ])
        
        await session.commit()