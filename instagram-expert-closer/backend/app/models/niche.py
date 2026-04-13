from sqlalchemy import Column, Integer, String, Boolean, Text, ARRAY, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.core.database import Base, BaseModel

class Niche(BaseModel):
    __tablename__ = "niches"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    keywords = Column(ARRAY(String), default=[])
    description = Column(Text)
    priority = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    parse_sources = relationship("ParseSource", back_populates="niche", cascade="all, delete-orphan")
    experts = relationship("Expert", back_populates="niche")
    
    __table_args__ = (
        Index("idx_niches_active_priority", "is_active", "priority"),
    )

class ParseSource(BaseModel):
    __tablename__ = "parse_sources"
    
    id = Column(Integer, primary_key=True)
    niche_id = Column(Integer, ForeignKey("niches.id", ondelete="CASCADE"), nullable=False)
    source_type = Column(String(20), nullable=False)  # influencer, hashtag, location
    source_value = Column(String(255), nullable=False)
    priority = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    last_parsed_at = Column(String)  # ISO format
    experts_found = Column(Integer, default=0)
    
    # Relationships
    niche = relationship("Niche", back_populates="parse_sources")
    
    __table_args__ = (
        Index("idx_parse_sources_active", "is_active", "priority"),
    )