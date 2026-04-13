from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List

from app.core.database import get_db
from app.models.expert import Expert
from app.schemas.expert import ExpertResponse, ExpertUpdate, ExpertListResponse
from app.services.sheets.sync import sync_expert_to_sheets

router = APIRouter()

@router.get("/", response_model=ExpertListResponse)
async def list_experts(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=500),
    status: Optional[str] = None,
    niche_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Получить список экспертов с фильтрацией"""
    
    query = select(Expert)
    
    if status:
        query = query.where(Expert.funnel_status == status)
    
    if niche_id:
        query = query.where(Expert.niche_id == niche_id)
    
    # Считаем общее количество
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Пагинация
    offset = (page - 1) * size
    query = query.order_by(Expert.overall_priority_score.desc().nullslast())
    query = query.offset(offset).limit(size)
    
    result = await db.execute(query)
    experts = result.scalars().all()
    
    return ExpertListResponse(
        total=total,
        items=[ExpertResponse.model_validate(e) for e in experts],
        page=page,
        size=size
    )

@router.get("/{expert_id}", response_model=ExpertResponse)
async def get_expert(expert_id: int, db: AsyncSession = Depends(get_db)):
    """Получить эксперта по ID"""
    
    expert = await db.get(Expert, expert_id)
    
    if not expert:
        raise HTTPException(status_code=404, detail="Expert not found")
    
    return ExpertResponse.model_validate(expert)

@router.get("/username/{username}", response_model=ExpertResponse)
async def get_expert_by_username(username: str, db: AsyncSession = Depends(get_db)):
    """Получить эксперта по Instagram username"""
    
    query = select(Expert).where(Expert.instagram_username == username)
    result = await db.execute(query)
    expert = result.scalar_one_or_none()
    
    if not expert:
        raise HTTPException(status_code=404, detail="Expert not found")
    
    return ExpertResponse.model_validate(expert)

@router.patch("/{expert_id}", response_model=ExpertResponse)
async def update_expert(
    expert_id: int,
    data: ExpertUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Обновить данные эксперта"""
    
    expert = await db.get(Expert, expert_id)
    
    if not expert:
        raise HTTPException(status_code=404, detail="Expert not found")
    
    # Обновляем поля
    for field, value in data.dict(exclude_unset=True).items():
        setattr(expert, field, value)
    
    await db.commit()
    await db.refresh(expert)
    
    # Синхронизируем с Google Sheets
    await sync_expert_to_sheets(expert)
    
    return ExpertResponse.model_validate(expert)

@router.post("/{expert_id}/sync-sheets")
async def sync_expert_to_sheets_endpoint(expert_id: int, db: AsyncSession = Depends(get_db)):
    """Принудительно синхронизировать эксперта с Google Sheets"""
    
    expert = await db.get(Expert, expert_id)
    
    if not expert:
        raise HTTPException(status_code=404, detail="Expert not found")
    
    await sync_expert_to_sheets(expert)
    
    return {"status": "success", "expert_id": expert_id}

@router.get("/ready-for-outreach/", response_model=List[ExpertResponse])
async def get_ready_for_outreach(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)
):
    """Получить экспертов, готовых к рассылке офферов"""
    
    query = select(Expert).where(
        Expert.funnel_status == 'ready_for_outreach'
    ).order_by(
        Expert.overall_priority_score.desc().nullslast()
    ).limit(limit)
    
    result = await db.execute(query)
    experts = result.scalars().all()
    
    return [ExpertResponse.model_validate(e) for e in experts]