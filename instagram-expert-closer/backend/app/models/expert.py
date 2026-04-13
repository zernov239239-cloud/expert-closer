from sqlalchemy import Column, Integer, String, Boolean, Text, JSON, TIMESTAMP, DECIMAL, ARRAY, BigInteger, ForeignKey, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base, BaseModel

class Expert(BaseModel):
    __tablename__ = "experts"
    
    id = Column(Integer, primary_key=True)
    
    # Basic Info
    instagram_username = Column(String(100), unique=True, nullable=False)
    instagram_url = Column(String(255))
    instagram_user_id = Column(BigInteger)
    full_name = Column(String(255))
    
    # Instagram Metrics
    instagram_followers = Column(Integer)
    instagram_following = Column(Integer)
    instagram_posts_count = Column(Integer)
    instagram_bio = Column(Text)
    instagram_category = Column(String(100))
    instagram_is_business = Column(Boolean, default=False)
    instagram_business_email = Column(String(255))
    instagram_business_phone = Column(String(50))
    instagram_website = Column(String(500))
    instagram_profile_pic_url = Column(Text)
    instagram_is_private = Column(Boolean, default=False)
    
    # Telegram Data
    telegram_links_found = Column(JSON)  # [{url, type, confidence}]
    telegram_channel_username = Column(String(100))
    telegram_channel_id = Column(BigInteger)
    telegram_subscribers = Column(Integer)
    telegram_24h_views_avg = Column(Integer)
    telegram_description = Column(Text)
    has_telegram_sales = Column(Boolean, default=False)
    telegram_sales_signals = Column(JSON)  # [{type, text, confidence}]
    
    # Content Analytics
    instagram_stories_24h_estimate = Column(Integer)
    instagram_top_posts = Column(JSON)  # [{url, likes, comments, views, engagement_rate, hook_text}]
    instagram_content_gaps = Column(JSON)  # [{type, description, impact_score}]
    instagram_virality_score = Column(DECIMAL(5,2))
    instagram_consistency_score = Column(DECIMAL(5,2))
    
    # Scoring
    sales_intent_score = Column(DECIMAL(5,2))
    overall_priority_score = Column(DECIMAL(5,2))
    psychotype = Column(String(20))
    
    # Niche Classification
    niche_id = Column(Integer, ForeignKey("niches.id", ondelete="SET NULL"))
    niche_confidence = Column(DECIMAL(3,2))
    sub_niches = Column(ARRAY(String))
    
    # Generated Content
    generated_hooks = Column(JSON)  # [{hook, structure, why_viral} x 20]
    generated_offer = Column(Text)
    offer_template_used = Column(String(50))
    
    # Funnel Status
    funnel_status = Column(String(30), default='discovered')
    
    # Communication
    outreach_message_sent = Column(Text)
    outreach_sent_at = Column(TIMESTAMP)
    outreach_account_used = Column(Integer, ForeignKey("instagram_accounts.id", ondelete="SET NULL"))
    last_message_at = Column(TIMESTAMP)
    last_message_from_expert = Column(Boolean, default=False)
    dialog_summary = Column(Text)
    
    # Calls
    call_scheduled_at = Column(TIMESTAMP)
    call_timezone = Column(String(50))
    call_duration_minutes = Column(Integer)
    call_notes = Column(Text)
    call_outcome = Column(String(10))
    
    # Payment
    payment_expected_amount = Column(DECIMAL(10,2), default=15000)
    payment_currency = Column(String(3), default='RUB')
    payment_status = Column(String(20), default='not_requested')
    payment_claimed_at = Column(TIMESTAMP)
    payment_confirmed_at = Column(TIMESTAMP)
    payment_confirmed_by = Column(String(10))
    
    # Metadata
    discovered_at = Column(TIMESTAMP, server_default=func.now())
    discovered_by_source = Column(String(255))
    discovered_by_account_id = Column(Integer, ForeignKey("instagram_accounts.id", ondelete="SET NULL"))
    closed_at = Column(TIMESTAMP)
    closed_by = Column(String(10))
    
    # Additional
    other_contacts = Column(JSON)  # [{type, value}]
    notes = Column(Text)
    tags = Column(ARRAY(String))
    
    # Relationships
    niche = relationship("Niche", back_populates="experts")
    discovered_by_account = relationship("InstagramAccount", foreign_keys=[discovered_by_account_id])
    outreach_account = relationship("InstagramAccount", foreign_keys=[outreach_account_used])
    dialog_logs = relationship("DialogLog", back_populates="expert", cascade="all, delete-orphan")
    scheduled_calls = relationship("ScheduledCall", back_populates="expert", cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint(
            "funnel_status IN ("
            "'discovered', 'analyzed', 'ready_for_outreach', 'offer_sent', "
            "'in_dialog', 'objection_handling', 'call_scheduled', "
            "'call_completed_yes', 'call_completed_no', 'payment_pending', "
            "'payment_received', 'closed_won', 'closed_lost', 'blacklist'"
            ")",
            name="check_funnel_status"
        ),
        CheckConstraint(
            "payment_status IN ("
            "'not_requested', 'requested', 'expert_claims_paid', "
            "'confirmed_by_admin', 'rejected_by_admin'"
            ")",
            name="check_payment_status"
        ),
        Index("idx_experts_funnel_status", "funnel_status"),
        Index("idx_experts_priority", "overall_priority_score"),
        Index("idx_experts_niche", "niche_id"),
        Index("idx_experts_discovered", "discovered_at"),
    )

class DialogLog(BaseModel):
    __tablename__ = "dialog_logs"
    
    id = Column(Integer, primary_key=True)
    expert_id = Column(Integer, ForeignKey("experts.id", ondelete="CASCADE"), nullable=False)
    
    direction = Column(String(10), nullable=False)  # incoming, outgoing
    message_text = Column(Text)
    message_type = Column(String(20))  # offer, objection, scheduling, payment, other
    message_metadata = Column(JSON)
    
    sent_at = Column(TIMESTAMP, server_default=func.now())
    response_time_seconds = Column(Integer)
    automated = Column(Boolean, default=True)
    
    # Relationships
    expert = relationship("Expert", back_populates="dialog_logs")
    
    __table_args__ = (
        CheckConstraint(
            "direction IN ('incoming', 'outgoing')",
            name="check_direction"
        ),
        CheckConstraint(
            "message_type IN ('offer', 'objection', 'scheduling', 'payment', 'other')",
            name="check_message_type"
        ),
        Index("idx_dialog_logs_expert", "expert_id", "sent_at"),
    )

class CallSlot(BaseModel):
    __tablename__ = "call_slots"
    
    id = Column(Integer, primary_key=True)
    day_of_week = Column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = Column(String, nullable=False)  # "14:00"
    end_time = Column(String, nullable=False)  # "15:00"
    is_active = Column(Boolean, default=True)
    buffer_minutes = Column(Integer, default=15)
    
    __table_args__ = (
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="check_day_of_week"),
    )

class ScheduledCall(BaseModel):
    __tablename__ = "scheduled_calls"
    
    id = Column(Integer, primary_key=True)
    expert_id = Column(Integer, ForeignKey("experts.id", ondelete="CASCADE"), nullable=False)
    
    slot_start = Column(TIMESTAMP, nullable=False)
    slot_end = Column(TIMESTAMP, nullable=False)
    status = Column(String(20), default='scheduled')
    calendar_event_id = Column(String(255))
    reminder_sent = Column(Boolean, default=False)
    
    # Relationships
    expert = relationship("Expert", back_populates="scheduled_calls")
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'completed', 'cancelled', 'no_show')",
            name="check_call_status"
        ),
        Index("idx_scheduled_calls_upcoming", "slot_start", "status"),
    )