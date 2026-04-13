from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from typing import Dict, Any

from app.core.database import get_db
from app.models.expert import Expert, ScheduledCall
from app.models.account import InstagramAccountStats

router = APIRouter()

@router.get("/dashboard")
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Получить статистику для дашборда"""
    
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    
    # Всего экспертов
    total_experts = await db.scalar(select(func.count()).select_from(Expert))
    
    # По статусам воронки
    status_counts = {}
    statuses = ['discovered', 'analyzed', 'ready_for_outreach', 'offer_sent', 
               'in_dialog', 'call_scheduled', 'closed_won', 'closed_lost']
    
    for status in statuses:
        count = await db.scalar(
            select(func.count()).select_from(Expert).where(Expert.funnel_status == status)
        )
        status_counts[status] = count
    
    # За сегодня
    discovered_today = await db.scalar(
        select(func.count()).select_from(Expert).where(
            func.date(Expert.discovered_at) == today
        )
    )
    
    closed_today = await db.scalar(
        select(func.count()).select_from(Expert).where(
            Expert.funnel_status == 'closed_won',
            func.date(Expert.closed_at) == today
        )
    )
    
    # Созвоны
    calls_today = await db.scalar(
        select(func.count()).select_from(ScheduledCall).where(
            func.date(ScheduledCall.slot_start) == today,
            ScheduledCall.status == 'scheduled'
        )
    )
    
    calls_this_week = await db.scalar(
        select(func.count()).select_from(ScheduledCall).where(
            func.date(ScheduledCall.slot_start) >= week_ago,
            ScheduledCall.status.in_(['scheduled', 'completed'])
        )
    )
    
    # Ожидают оплату
    pending_payments = await db.scalar(
        select(func.count()).select_from(Expert).where(
            Expert.payment_status == 'expert_claims_paid'
        )
    )
    
    # Конверсии
    offer_sent = status_counts['offer_sent']
    closed_won = status_counts['closed_won']
    
    conversion_to_call = (status_counts['call_scheduled'] / offer_sent * 100) if offer_sent > 0 else 0
    conversion_to_close = (closed_won / offer_sent * 100) if offer_sent > 0 else 0
    
    # Выручка
    expected_revenue = closed_won * 15000
    
    # Статистика по дням (последние 7 дней)
    daily_stats = []
    for i in range(7):
        date = today - timedelta(days=i)
        
        discovered = await db.scalar(
            select(func.count()).select_from(Expert).where(
                func.date(Expert.discovered_at) == date
            )
        )
        
        closed = await db.scalar(
            select(func.count()).select_from(Expert).where(
                Expert.funnel_status == 'closed_won',
                func.date(Expert.closed_at) == date
            )
        )
        
        daily_stats.append({
            "date": date.isoformat(),
            "discovered": discovered,
            "closed": closed
        })
    
    # Топ ниши по конверсии
    top_niches_query = """
        SELECT 
            n.name,
            COUNT(e.id) as total,
            COUNT(CASE WHEN e.funnel_status = 'closed_won' THEN 1 END) as closed,
            CASE 
                WHEN COUNT(e.id) > 0 
                THEN ROUND(COUNT(CASE WHEN e.funnel_status = 'closed_won' THEN 1 END)::numeric / COUNT(e.id)::numeric * 100, 1)
                ELSE 0 
            END as conversion
        FROM experts e
        LEFT JOIN niches n ON e.niche_id = n.id
        WHERE e.offer_sent_at IS NOT NULL
        GROUP BY n.name
        ORDER BY conversion DESC
        LIMIT 10
    """
    
    result = await db.execute(top_niches_query)
    top_niches = [
        {"name": row[0], "total": row[1], "closed": row[2], "conversion": float(row[3])}
        for row in result.fetchall()
    ]
    
    return {
        "total_experts": total_experts,
        "funnel": status_counts,
        "today": {
            "discovered": discovered_today,
            "closed": closed_today,
            "calls": calls_today
        },
        "this_week": {
            "calls": calls_this_week
        },
        "pending_payments": pending_payments,
        "conversion": {
            "to_call": round(conversion_to_call, 1),
            "to_close": round(conversion_to_close, 1)
        },
        "revenue": {
            "expected": expected_revenue
        },
        "daily_stats": daily_stats,
        "top_niches": top_niches
    }

@router.get("/accounts")
async def get_account_stats(db: AsyncSession = Depends(get_db)):
    """Получить статистику по Instagram аккаунтам"""
    
    today = datetime.now().date()
    
    query = select(InstagramAccountStats).where(
        InstagramAccountStats.date == today
    )
    
    result = await db.execute(query)
    stats = result.scalars().all()
    
    return [
        {
            "account_id": s.account_id,
            "date": s.date.isoformat(),
            "profiles_viewed": s.profiles_viewed,
            "messages_sent": s.messages_sent,
            "actions_blocked": s.actions_blocked,
            "total_actions": s.total_actions,
            "success_rate": s.success_rate
        }
        for s in stats
    ]

@router.get("/funnel")
async def get_funnel_stats(db: AsyncSession = Depends(get_db)):
    """Получить детальную статистику по воронке"""
    
    # Общее
    total_entered = await db.scalar(
        select(func.count()).select_from(Expert).where(
            Expert.funnel_status != 'discovered'
        )
    )
    
    # По этапам с конверсией
    stages = [
        ('discovered', 'Найден'),
        ('analyzed', 'Проанализирован'),
        ('ready_for_outreach', 'Готов к контакту'),
        ('offer_sent', 'Оффер отправлен'),
        ('in_dialog', 'В диалоге'),
        ('call_scheduled', 'Назначен созвон'),
        ('call_completed_yes', 'Созвон проведен (+)'),
        ('payment_received', 'Оплата получена'),
        ('closed_won', 'Сделка закрыта')
    ]
    
    funnel_data = []
    prev_count = None
    
    for status, name in stages:
        count = await db.scalar(
            select(func.count()).select_from(Expert).where(Expert.funnel_status == status)
        )
        
        conversion = None
        if prev_count and prev_count > 0:
            conversion = round((count / prev_count) * 100, 1)
        
        funnel_data.append({
            "stage": status,
            "name": name,
            "count": count,
            "conversion": conversion
        })
        
        prev_count = count
    
    return {
        "total_entered": total_entered,
        "stages": funnel_data
    }