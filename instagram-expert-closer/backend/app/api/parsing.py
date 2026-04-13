from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from pydantic import BaseModel

from app.core.database import get_db
from app.models.niche import Niche, ParseSource
from app.models.account import InstagramAccount
from app.workers.tasks_parsing import start_parsing_task, parse_influencer_followers_task
from app.schemas.expert import ExpertResponse

router = APIRouter()

class StartParsingRequest(BaseModel):
    niche_id: int
    source_type: str  # influencer, hashtag, location
    source_value: str
    max_experts: int = 100

class AddNicheRequest(BaseModel):
    name: str
    keywords: List[str]
    description: Optional[str] = None
    priority: int = 1

class AddParseSourceRequest(BaseModel):
    niche_id: int
    source_type: str
    source_value: str
    priority: int = 1

@router.get("/niches/")
async def list_niches(db: AsyncSession = Depends(get_db)):
    """Получить список всех ниш"""
    query = select(Niche).where(Niche.is_active == True).order_by(Niche.priority.desc())
    result = await db.execute(query)
    niches = result.scalars().all()
    return niches

@router.post("/niches/")
async def add_niche(data: AddNicheRequest, db: AsyncSession = Depends(get_db)):
    """Добавить новую нишу"""
    
    existing = await db.scalar(
        select(Niche).where(Niche.name == data.name)
    )
    
    if existing:
        raise HTTPException(status_code=400, detail="Niche already exists")
    
    niche = Niche(
        name=data.name,
        keywords=data.keywords,
        description=data.description,
        priority=data.priority
    )
    
    db.add(niche)
    await db.commit()
    await db.refresh(niche)
    
    return niche

@router.get("/sources/")
async def list_parse_sources(
    niche_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Получить источники для парсинга"""
    query = select(ParseSource).where(ParseSource.is_active == True)
    
    if niche_id:
        query = query.where(ParseSource.niche_id == niche_id)
    
    result = await db.execute(query)
    sources = result.scalars().all()
    return sources

@router.post("/sources/")
async def add_parse_source(data: AddParseSourceRequest, db: AsyncSession = Depends(get_db)):
    """Добавить источник для парсинга"""
    
    source = ParseSource(
        niche_id=data.niche_id,
        source_type=data.source_type,
        source_value=data.source_value,
        priority=data.priority
    )
    
    db.add(source)
    await db.commit()
    await db.refresh(source)
    
    return source

@router.post("/start/")
async def start_parsing(
    request: StartParsingRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Запустить парсинг экспертов"""
    
    # Проверяем, существует ли ниша
    niche = await db.get(Niche, request.niche_id)
    if not niche:
        raise HTTPException(status_code=404, detail="Niche not found")
    
    # Проверяем, есть ли активные аккаунты
    accounts = await db.scalar(
        select(InstagramAccount).where(
            InstagramAccount.is_active == True,
            InstagramAccount.current_status == 'ready'
        )
    )
    
    if not accounts:
        raise HTTPException(status_code=400, detail="No active Instagram accounts available")
    
    # Запускаем задачу в фоне
    task = start_parsing_task.delay(
        niche_id=request.niche_id,
        source_type=request.source_type,
        source_value=request.source_value,
        max_experts=request.max_experts
    )
    
    return {
        "status": "started",
        "task_id": task.id,
        "niche": niche.name,
        "source": request.source_value
    }

@router.post("/parse-followers/{username}")
async def parse_followers(
    username: str,
    max_followers: int = 100,
    background_tasks: BackgroundTasks = None
):
    """Запарсить подписчиков инфлюенсера"""
    
    task = parse_influencer_followers_task.delay(
        username=username,
        max_followers=max_followers
    )
    
    return {
        "status": "started",
        "task_id": task.id,
        "username": username,
        "max_followers": max_followers
    }

@router.get("/accounts/")
async def list_accounts(db: AsyncSession = Depends(get_db)):
    """Получить статус Instagram аккаунтов"""
    
    query = select(InstagramAccount).order_by(InstagramAccount.id)
    result = await db.execute(query)
    accounts = result.scalars().all()
    
    return [
        {
            "id": a.id,
            "username": a.username,
            "is_active": a.is_active,
            "current_status": a.current_status,
            "daily_actions_count": a.daily_actions_count,
            "max_daily_actions": a.max_daily_actions,
            "last_used_at": a.last_used_at.isoformat() if a.last_used_at else None
        }
        for a in accounts
    ]

@router.post("/accounts/{account_id}/reset")
async def reset_account_daily(account_id: int, db: AsyncSession = Depends(get_db)):
    """Сбросить дневной счетчик действий аккаунта"""
    
    account = await db.get(InstagramAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    account.daily_actions_count = 0
    await db.commit()
    
    return {"status": "reset", "account_id": account_id}