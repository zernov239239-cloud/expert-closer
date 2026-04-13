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

@celery_app.task(name="app.workers.tasks_sheets.sync_all_experts_to_sheets")
async def sync_all_experts_to_sheets():
    """Синхронизация всех экспертов с Google Sheets"""
    
    logger.info("Syncing all experts to Google Sheets")
    
    async with async_session_factory() as session:
        # Получаем экспертов, которые обновлялись за последние 24 часа
        from datetime import datetime, timedelta
        
        yesterday = datetime.now() - timedelta(days=1)
        
        query = select(Expert).where(
            Expert.updated_at >= yesterday
        ).order_by(Expert.updated_at.desc()).limit(500)
        
        result = await session.execute(query)
        experts = result.scalars().all()
        
        if not experts:
            logger.info("No experts to sync")
            return {"status": "no_experts"}
        
        from app.services.sheets.client import sheets_client
        from app.services.sheets.sync import expert_to_dict
        
        # Конвертируем в словари
        experts_data = [expert_to_dict(e) for e in experts]
        
        # Отправляем батч
        await sheets_client.sync_batch(experts_data)
    
    logger.info(f"Synced {len(experts)} experts to Google Sheets")
    return {"status": "success", "synced": len(experts)}

@celery_app.task(base=DatabaseTask, bind=True)
async def sync_single_expert_to_sheets(self, expert_id: int):
    """Синхронизация одного эксперта"""
    
    expert = await self.db.get(Expert, expert_id)
    
    if not expert:
        return {"status": "error", "reason": "expert_not_found"}
    
    from app.services.sheets.client import sheets_client
    from app.services.sheets.sync import expert_to_dict
    
    await sheets_client.sync_expert(expert_to_dict(expert))
    
    return {"status": "success", "expert_id": expert_id}

@celery_app.task(name="app.workers.tasks_sheets.update_sheets_formulas")
async def update_sheets_formulas():
    """Обновление формул в Google Sheets"""
    
    logger.info("Updating Sheets formulas")
    
    from app.services.sheets.client import sheets_client
    
    if not sheets_client.spreadsheet:
        await sheets_client._init_client()
    
    # Обновляем формулы на листе Analytics
    analytics_ws = sheets_client.spreadsheet.worksheet("Analytics")
    
    # Обновляем формулы для подсчета
    formulas = [
        ('B2', '=COUNTIF(CRM_Experts!K:K, "<>")'),
        ('B3', '=COUNTIF(CRM_Experts!K:K, "in_dialog") + COUNTIF(CRM_Experts!K:K, "objection_handling")'),
        ('B4', '=COUNTIF(CRM_Experts!K:K, "call_scheduled")'),
        ('B5', '=COUNTIF(CRM_Experts!K:K, "closed_won")'),
        ('B6', '=IF(B2>0, B5/B2, 0)'),
        ('B9', '=IF(COUNTIF(CRM_Experts!K:K, "offer_sent")>0, B4/COUNTIF(CRM_Experts!K:K, "offer_sent"), 0)'),
        ('B10', '=IF(B4>0, B5/B4, 0)'),
    ]
    
    for cell, formula in formulas:
        analytics_ws.update(cell, formula, value_input_option='USER_ENTERED')
    
    logger.info("Formulas updated")
    return {"status": "success"}