from celery import Task
from app.workers.celery_app import celery_app
from app.core.database import async_session_factory
from app.models.expert import Expert
from sqlalchemy import select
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
async def analyze_new_experts_task(self, niche_id: int = None):
    """Анализ новых экспертов"""
    
    logger.info(f"Analyzing new experts, niche_id={niche_id}")
    
    query = select(Expert).where(Expert.funnel_status == 'discovered')
    if niche_id:
        query = query.where(Expert.niche_id == niche_id)
    
    query = query.limit(50)  # Анализируем по 50 за раз
    
    result = await self.db.execute(query)
    experts = result.scalars().all()
    
    if not experts:
        logger.info("No experts to analyze")
        return {"status": "no_experts"}
    
    analyzed = 0
    for expert in experts:
        try:
            # Анализ эксперта
            await analyze_single_expert(expert, self.db)
            analyzed += 1
        except Exception as e:
            logger.error(f"Error analyzing expert {expert.instagram_username}: {e}")
    
    await self.db.commit()
    
    logger.info(f"Analyzed {analyzed} experts")
    
    # Если есть еще эксперты, запускаем следующую партию
    if len(experts) == 50:
        analyze_new_experts_task.delay(niche_id)
    
    return {"status": "success", "analyzed": analyzed}

async def analyze_single_expert(expert: Expert, db):
    """Анализ одного эксперта"""
    
    from app.services.instagram.parser import InstagramParser
    from app.services.telegram_finder.finder import TelegramFinder
    from app.services.analytics.scoring import ExpertScorer
    from app.services.llm.deepseek_client import deepseek_client
    
    # Парсим детальную информацию из Instagram
    parser = InstagramParser()
    profile_data = await parser.get_profile_info(expert.instagram_username)
    
    if profile_data:
        expert.instagram_followers = profile_data.get('follower_count')
        expert.instagram_following = profile_data.get('following_count')
        expert.instagram_posts_count = profile_data.get('media_count')
        expert.instagram_bio = profile_data.get('biography')
        expert.instagram_category = profile_data.get('category')
        expert.instagram_is_business = profile_data.get('is_business', False)
        expert.instagram_business_email = profile_data.get('business_email')
        expert.instagram_business_phone = profile_data.get('business_phone')
        expert.instagram_website = profile_data.get('external_url')
        expert.full_name = profile_data.get('full_name')
        expert.instagram_profile_pic_url = profile_data.get('profile_pic_url')
        expert.instagram_is_private = profile_data.get('is_private', False)
    
    # Ищем Telegram
    finder = TelegramFinder()
    telegram_links = await finder.find_in_profile(expert)
    
    if telegram_links:
        expert.telegram_links_found = telegram_links
        
        # Проверяем основной канал
        for link in telegram_links:
            if link.get('type') == 'channel' and link.get('confidence', 0) > 0.7:
                channel_info = await finder.get_channel_info(link['username'])
                if channel_info:
                    expert.telegram_channel_username = channel_info.get('username')
                    expert.telegram_channel_id = channel_info.get('id')
                    expert.telegram_subscribers = channel_info.get('subscribers')
                    expert.telegram_description = channel_info.get('description')
                    expert.has_telegram_sales = channel_info.get('has_sales', False)
                    expert.telegram_sales_signals = channel_info.get('sales_signals', [])
                    
                    # Оценка охватов
                    expert.telegram_24h_views_avg = channel_info.get('daily_views_avg')
                    break
    
    # Анализ контента
    if profile_data and not expert.instagram_is_private:
        posts = await parser.get_recent_posts(expert.instagram_username, limit=12)
        expert.instagram_top_posts = posts[:10]
        
        # Оценка охвата сторис
        if expert.instagram_followers:
            expert.instagram_stories_24h_estimate = int(expert.instagram_followers * 0.05)
    
    # Скоринг
    scorer = ExpertScorer()
    expert.instagram_virality_score = scorer.calculate_virality_score(expert)
    expert.sales_intent_score = scorer.calculate_sales_score(expert)
    expert.overall_priority_score = (expert.sales_intent_score * 0.6 + 
                                      expert.instagram_virality_score * 0.4)
    
    # Определение психотипа через LLM
    if expert.instagram_bio:
        posts_text = ""
        if expert.instagram_top_posts:
            posts_text = " ".join([p.get('caption', '')[:200] for p in expert.instagram_top_posts[:3]])
        
        expert.psychotype = await deepseek_client.detect_psychotype(
            expert.instagram_bio,
            posts_text
        )
    
    # Анализ ошибок контента
    if expert.instagram_top_posts:
        gaps = await deepseek_client.analyze_content_gaps(
            expert.instagram_bio or "",
            expert.instagram_top_posts[:5],
            expert.instagram_followers or 0
        )
        expert.instagram_content_gaps = gaps
    
    # Генерация хуков
    if expert.instagram_top_posts and expert.instagram_content_gaps:
        hooks = await deepseek_client.generate_hooks(
            expert.instagram_username,
            expert.niche.name if expert.niche else "бизнес",
            expert.instagram_top_posts,
            [g.get('description', '') for g in expert.instagram_content_gaps[:5]]
        )
        expert.generated_hooks = hooks
    
    # Обновляем статус
    expert.funnel_status = 'analyzed'
    
    return expert

@celery_app.task(name="app.workers.tasks_analytics.update_all_scores")
async def update_all_scores():
    """Обновление скоринга для всех экспертов"""
    
    logger.info("Updating all expert scores")
    
    async with async_session_factory() as session:
        experts = await session.execute(
            select(Expert).where(Expert.funnel_status != 'blacklist')
        )
        experts = experts.scalars().all()
        
        scorer = ExpertScorer()
        updated = 0
        
        for expert in experts:
            expert.instagram_virality_score = scorer.calculate_virality_score(expert)
            expert.sales_intent_score = scorer.calculate_sales_score(expert)
            expert.overall_priority_score = (expert.sales_intent_score * 0.6 + 
                                              expert.instagram_virality_score * 0.4)
            updated += 1
        
        await session.commit()
    
    logger.info(f"Updated scores for {updated} experts")
    return {"status": "success", "updated": updated}