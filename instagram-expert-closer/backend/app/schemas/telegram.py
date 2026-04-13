from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TelegramMessage(BaseModel):
    chat_id: int
    text: str
    from_user_id: int
    username: Optional[str] = None
    sent_at: datetime

class PaymentConfirmation(BaseModel):
    expert_id: int
    confirmed: bool
    admin_id: int