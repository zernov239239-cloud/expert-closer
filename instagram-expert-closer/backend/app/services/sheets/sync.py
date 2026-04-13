from typing import Dict, Any, List
from datetime import datetime
import json
from app.models.expert import Expert
from app.services.sheets.client import sheets_client

def expert_to_dict(expert: Expert) -> Dict[str, Any]:
    """Конвертирует модель Expert в словарь для Google Sheets"""
    
    return {
        'id': expert.id,
        'discovered_at': expert.discovered_at,
        'niche_name': expert.niche.name if expert.niche else '',
        'instagram_username': expert.instagram_username,
        'instagram_followers': expert.instagram_followers or 0,
        'telegram_channel_username': expert.telegram_channel_username or '',
        'telegram_subscribers': expert.telegram_subscribers or 0,
        'instagram_virality_score': float(expert.instagram_virality_score or 0),
        'sales_intent_score': float(expert.sales_intent_score or 0),
        'funnel_status': expert.funnel_status,
        'outreach_sent_at': expert.outreach_sent_at.isoformat() if expert.outreach_sent_at else '',
        'call_scheduled_at': expert.call_scheduled_at.isoformat() if expert.call_scheduled_at else '',
        'call_outcome': expert.call_outcome or '',
        'payment_status': expert.payment_status,
        'payment_confirmed_at': expert.payment_confirmed_at.isoformat() if expert.payment_confirmed_at else '',
        'closed_at': expert.closed_at.isoformat() if expert.closed_at else '',
        'generated_hooks': expert.generated_hooks or [],
        'instagram_content_gaps': expert.instagram_content_gaps or [],
        'notes': expert.notes or ''
    }

async def sync_expert_to_sheets(expert: Expert):
    """Синхронизирует одного эксперта с Google Sheets"""
    await sheets_client.sync_expert(expert_to_dict(expert))

async def sync_all_experts_to_sheets(experts: List[Expert]):
    """Пакетная синхронизация экспертов"""
    experts_data = [expert_to_dict(e) for e in experts]
    await sheets_client.sync_batch(experts_data)

async def update_expert_status(expert: Expert, status: str):
    """Обновляет статус эксперта и синхронизирует с таблицей"""
    expert.funnel_status = status
    expert.updated_at = datetime.now()
    await sync_expert_to_sheets(expert)

async def update_payment_status(expert: Expert, status: str, confirmed_by: str = None):
    """Обновляет статус оплаты и синхронизирует"""
    expert.payment_status = status
    if confirmed_by:
        expert.payment_confirmed_by = confirmed_by
        expert.payment_confirmed_at = datetime.now()
    expert.updated_at = datetime.now()
    await sync_expert_to_sheets(expert)