from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy import select
from app.models.expert import CallSlot, ScheduledCall
from app.core.database import async_session_factory

async def get_available_slots(date: datetime, duration_minutes: int = 45) -> List[datetime]:
    """Получает доступные слоты для созвона на указанную дату"""
    
    day_of_week = date.weekday()
    
    async with async_session_factory() as session:
        # Получаем шаблоны слотов для этого дня недели
        slots = await session.execute(
            select(CallSlot).where(
                CallSlot.day_of_week == day_of_week,
                CallSlot.is_active == True
            )
        )
        slots = slots.scalars().all()
        
        # Получаем уже занятые слоты
        booked = await session.execute(
            select(ScheduledCall).where(
                ScheduledCall.slot_start >= date.replace(hour=0, minute=0),
                ScheduledCall.slot_start < date.replace(hour=23, minute=59),
                ScheduledCall.status == 'scheduled'
            )
        )
        booked = booked.scalars().all()
        
        booked_times = [b.slot_start for b in booked]
        
        available = []
        for slot in slots:
            start_time = datetime.strptime(slot.start_time, '%H:%M').time()
            slot_start = datetime.combine(date.date(), start_time)
            
            if slot_start > datetime.now() and slot_start not in booked_times:
                available.append(slot_start)
        
        return sorted(available)

def format_slot_time(slot: datetime) -> str:
    """Форматирует время слота для отображения"""
    return slot.strftime('%d.%m.%Y %H:%M')

async def is_slot_available(slot_time: datetime) -> bool:
    """Проверяет, свободен ли слот"""
    
    async with async_session_factory() as session:
        existing = await session.scalar(
            select(ScheduledCall).where(
                ScheduledCall.slot_start == slot_time,
                ScheduledCall.status == 'scheduled'
            )
        )
        
        return existing is None