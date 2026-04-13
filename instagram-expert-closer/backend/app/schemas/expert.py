from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal

class ExpertBase(BaseModel):
    instagram_username: str
    instagram_url: Optional[str] = None
    full_name: Optional[str] = None
    
    instagram_followers: Optional[int] = None
    instagram_bio: Optional[str] = None
    instagram_category: Optional[str] = None
    
    niche_id: Optional[int] = None
    funnel_status: str = 'discovered'

class ExpertCreate(ExpertBase):
    instagram_user_id: Optional[int] = None

class ExpertUpdate(BaseModel):
    full_name: Optional[str] = None
    instagram_followers: Optional[int] = None
    instagram_bio: Optional[str] = None
    telegram_channel_username: Optional[str] = None
    funnel_status: Optional[str] = None
    payment_status: Optional[str] = None
    call_outcome: Optional[str] = None
    notes: Optional[str] = None

class ExpertResponse(ExpertBase):
    id: int
    
    telegram_channel_username: Optional[str] = None
    telegram_subscribers: Optional[int] = None
    has_telegram_sales: bool = False
    
    instagram_virality_score: Optional[Decimal] = None
    sales_intent_score: Optional[Decimal] = None
    overall_priority_score: Optional[Decimal] = None
    
    generated_offer: Optional[str] = None
    generated_hooks: Optional[List[Dict]] = None
    
    payment_status: str = 'not_requested'
    call_scheduled_at: Optional[datetime] = None
    call_outcome: Optional[str] = None
    
    discovered_at: datetime
    closed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class ExpertListResponse(BaseModel):
    total: int
    items: List[ExpertResponse]
    page: int
    size: int

class DialogLogCreate(BaseModel):
    expert_id: int
    direction: str
    message_text: str
    message_type: str = 'other'
    automated: bool = True

class DialogLogResponse(DialogLogCreate):
    id: int
    sent_at: datetime
    
    class Config:
        from_attributes = True

class CallSlotCreate(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6)
    start_time: str  # "14:00"
    end_time: str  # "15:00"
    buffer_minutes: int = 15

class CallSlotResponse(CallSlotCreate):
    id: int
    is_active: bool
    
    class Config:
        from_attributes = True

class ScheduledCallCreate(BaseModel):
    expert_id: int
    slot_start: datetime
    slot_end: datetime

class ScheduledCallResponse(ScheduledCallCreate):
    id: int
    status: str
    reminder_sent: bool
    
    class Config:
        from_attributes = True