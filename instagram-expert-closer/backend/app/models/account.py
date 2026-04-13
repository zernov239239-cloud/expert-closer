from sqlalchemy import Column, Integer, String, Boolean, Text, JSON, TIMESTAMP, Date, CheckConstraint, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base, BaseModel

class InstagramAccount(BaseModel):
    __tablename__ = "instagram_accounts"
    
    id = Column(Integer, primary_key=True)
    username = Column(String(100), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    email = Column(String(255))
    phone = Column(String(50))
    proxy = Column(String(255))
    user_agent = Column(Text)
    cookies = Column(JSON)
    session_data = Column(JSON)
    
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_warmed_up = Column(Boolean, default=False)
    
    last_used_at = Column(TIMESTAMP)
    daily_actions_count = Column(Integer, default=0)
    max_daily_actions = Column(Integer, default=200)
    
    current_status = Column(String(20), default='ready')
    
    __table_args__ = (
        CheckConstraint(
            "current_status IN ('ready', 'parsing', 'messaging', 'blocked', 'warming', 'error')",
            name="check_account_status"
        ),
    )
    
    # Relationships
    stats = relationship("InstagramAccountStats", back_populates="account", cascade="all, delete-orphan")
    experts_found = relationship("Expert", back_populates="discovered_by_account", foreign_keys="Expert.discovered_by_account_id")
    messages_sent = relationship("Expert", back_populates="outreach_account", foreign_keys="Expert.outreach_account_used")

class InstagramAccountStats(BaseModel):
    __tablename__ = "instagram_account_stats"
    
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("instagram_accounts.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, default=func.current_date())
    
    profiles_viewed = Column(Integer, default=0)
    followers_parsed = Column(Integer, default=0)
    posts_analyzed = Column(Integer, default=0)
    messages_sent = Column(Integer, default=0)
    messages_received = Column(Integer, default=0)
    
    actions_blocked = Column(Integer, default=0)
    captchas_encountered = Column(Integer, default=0)
    total_actions = Column(Integer, default=0)
    success_rate = Column(Integer)
    
    # Relationships
    account = relationship("InstagramAccount", back_populates="stats")