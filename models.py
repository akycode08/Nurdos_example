"""
TrendScout AI - Data Models
CTO & Lead Architect: SQLAlchemy + Pydantic models with pgvector support

This module defines the database schema and Pydantic models for the TrendScout AI platform.
Includes support for pgvector embeddings and comprehensive data validation.
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timezone
from enum import Enum
import json
import uuid
from dataclasses import dataclass

# SQLAlchemy imports
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, 
    JSON, ARRAY, BigInteger, Index, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

# pgvector support
from pgvector.sqlalchemy import Vector

# Pydantic imports
from pydantic import (
    BaseModel, Field, validator, HttpUrl, conint, confloat,
    root_validator, constr
)

# Database connection
from config import settings
import logging

logger = logging.getLogger(__name__)

# =============================================================================
# SQLALCHEMY BASE AND CONFIGURATION
# =============================================================================

Base = declarative_base()

# Vector dimensions from configuration
VECTOR_DIM = settings.CLIP_EMBEDDING_DIM  # 512 for CLIP ViT-B/32


# =============================================================================
# ENUMERATIONS
# =============================================================================

class TrendStatus(str, Enum):
    """Trend lifecycle status"""
    EMERGING = "emerging"
    GROWING = "growing"
    PEAK = "peak"
    DECLINING = "declining"
    EXPIRED = "expired"

class ContentCategory(str, Enum):
    """Content categorization"""
    DANCE = "dance"
    COMEDY = "comedy"
    CHALLENGE = "challenge"
    EDUCATIONAL = "educational"
    LIFESTYLE = "lifestyle"
    FOOD = "food"
    FASHION = "fashion"
    MUSIC = "music"
    ART = "art"
    TECHNOLOGY = "technology"
    GAMING = "gaming"
    FITNESS = "fitness"
    BEAUTY = "beauty"
    TRAVEL = "travel"
    OTHER = "other"

class Platform(str, Enum):
    """Social media platforms"""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    TWITTER = "twitter"

class EngagementType(str, Enum):
    """Types of engagement"""
    LIKE = "like"
    SHARE = "share"
    COMMENT = "comment"
    VIEW = "view"
    FOLLOW = "follow"


# =============================================================================
# SQLALCHEMY DATABASE MODELS
# =============================================================================

class Creator(Base):
    """
    TikTok creator/user information
    """
    __tablename__ = "creators"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=True)
    bio = Column(Text, nullable=True)
    profile_picture_url = Column(String(500), nullable=True)
    
    # Follower metrics (cached, updated periodically)
    followers_count = Column(BigInteger, default=0)
    following_count = Column(BigInteger, default=0)
    videos_count = Column(BigInteger, default=0)
    likes_count = Column(BigInteger, default=0)
    
    # Verification status
    is_verified = Column(Boolean, default=False)
    is_private = Column(Boolean, default=False)
    
    # Profile embeddings for similarity search
    profile_embedding = Column(Vector(VECTOR_DIM), nullable=True)
    
    # Location info
    country = Column(String(2), nullable=True)  # ISO 3166-1 alpha-2
    region = Column(String(100), nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_scraped_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    videos = relationship("Video", back_populates="creator")
    
    # Indexes
    __table_args__ = (
        Index("idx_creator_followers", followers_count.desc()),
        Index("idx_creator_country", country),
    )


class Video(Base):
    """
    TikTok video content with embeddings
    """
    __tablename__ = "videos"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tiktok_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Foreign key to creator
    creator_id = Column(UUID(as_uuid=True), ForeignKey("creators.id"), nullable=False)
    
    # Video metadata
    caption = Column(Text, nullable=True)
    video_url = Column(String(500), nullable=False)
    thumbnail_url = Column(String(500), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Engagement metrics
    views_count = Column(BigInteger, default=0)
    likes_count = Column(BigInteger, default=0)
    shares_count = Column(BigInteger, default=0)
    comments_count = Column(BigInteger, default=0)
    
    # Engagement rate (calculated)
    engagement_rate = Column(Float, nullable=True)
    
    # Content classification
    category = Column(String(50), nullable=True)
    language = Column(String(10), nullable=True)  # ISO 639-1
    
    # Trend analysis scores
    normalized_reach = Column(Float, nullable=True)
    similarity_score = Column(Float, nullable=True)
    uplift_score = Column(Float, nullable=True)
    uts_score = Column(Float, nullable=True)  # Universal Trending Score
    
    # Embeddings for AI analysis
    visual_embedding = Column(Vector(VECTOR_DIM), nullable=True)  # CLIP visual features
    text_embedding = Column(Vector(VECTOR_DIM), nullable=True)    # CLIP text features
    
    # Temporal data
    posted_at = Column(DateTime(timezone=True), nullable=False, index=True)
    scraped_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Hashtags (many-to-many relationship handled via association table)
    hashtags = relationship("Hashtag", secondary="video_hashtags", back_populates="videos")
    
    # Sound/Music
    sound_id = Column(UUID(as_uuid=True), ForeignKey("sounds.id"), nullable=True)
    sound = relationship("Sound", back_populates="videos")
    
    # Location
    location_id = Column(UUID(as_uuid=True), ForeignKey("locations.id"), nullable=True)
    location = relationship("Location", back_populates="videos")
    
    # Relationship to creator
    creator = relationship("Creator", back_populates="videos")
    
    # Trend associations
    trends = relationship("Trend", secondary="trend_videos", back_populates="videos")
    
    # Indexes for performance
    __table_args__ = (
        Index("idx_video_uts", uts_score.desc()),
        Index("idx_video_engagement", engagement_rate.desc()),
        Index("idx_video_posted", posted_at.desc()),
        Index("idx_video_category", category),
        Index("idx_video_creator", creator_id),
    )


class Sound(Base):
    """
    TikTok sounds/music tracks
    """
    __tablename__ = "sounds"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tiktok_sound_id = Column(String(100), unique=True, nullable=False, index=True)
    
    title = Column(String(500), nullable=True)
    author = Column(String(200), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Sound metadata
    is_original = Column(Boolean, default=False)
    is_licensed = Column(Boolean, default=True)
    
    # Usage statistics
    use_count = Column(BigInteger, default=0)
    
    # Audio embedding for similarity
    audio_embedding = Column(Vector(VECTOR_DIM), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    videos = relationship("Video", back_populates="sound")
    
    __table_args__ = (
        Index("idx_sound_usage", use_count.desc()),
    )


class Hashtag(Base):
    """
    TikTok hashtags
    """
    __tablename__ = "hashtags"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tag = Column(String(100), unique=True, nullable=False, index=True)
    
    # Usage statistics
    use_count = Column(BigInteger, default=0)
    views_count = Column(BigInteger, default=0)
    
    # Embedding for semantic analysis
    embedding = Column(Vector(VECTOR_DIM), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    videos = relationship("Video", secondary="video_hashtags", back_populates="hashtags")
    trends = relationship("Trend", back_populates="primary_hashtag")
    
    __table_args__ = (
        Index("idx_hashtag_usage", use_count.desc()),
        Index("idx_hashtag_views", views_count.desc()),
    )


class Location(Base):
    """
    Geographic locations
    """
    __tablename__ = "locations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Location data
    name = Column(String(200), nullable=False)
    country = Column(String(2), nullable=True)  # ISO 3166-1 alpha-2
    region = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    
    # Coordinates
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    # Venue info (if applicable)
    venue_id = Column(String(100), nullable=True)
    venue_name = Column(String(200), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    videos = relationship("Video", back_populates="location")
    
    __table_args__ = (
        Index("idx_location_country", country),
        Index("idx_location_coords", latitude, longitude),
    )


class Trend(Base):
    """
    Trending topics and patterns
    """
    __tablename__ = "trends"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Trend identification
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Status and lifecycle
    status = Column(String(20), default=TrendStatus.EMERGING.value)
    
    # Primary hashtag
    primary_hashtag_id = Column(UUID(as_uuid=True), ForeignKey("hashtags.id"), nullable=True)
    primary_hashtag = relationship("Hashtag", back_populates="trends")
    
    # Trend metrics
    uts_score = Column(Float, nullable=False, index=True)  # Universal Trending Score
    velocity = Column(Float, nullable=True)  # Rate of growth
    acceleration = Column(Float, nullable=True)  # Rate of velocity change
    
    # Volume metrics
    video_count = Column(BigInteger, default=0)
    total_views = Column(BigInteger, default=0)
    total_engagement = Column(BigInteger, default=0)
    
    # Time windows
    start_time = Column(DateTime(timezone=True), nullable=False)
    peak_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    
    # Embeddings
    trend_embedding = Column(Vector(VECTOR_DIM), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    videos = relationship("Video", secondary="trend_videos", back_populates="trends")
    
    __table_args__ = (
        Index("idx_trend_uts", uts_score.desc()),
        Index("idx_trend_status", status),
        Index("idx_trend_time", start_time.desc()),
        Index("idx_trend_velocity", velocity.desc()),
    )


# Association tables for many-to-many relationships

class VideoHashtag(Base):
    """Association table for video-hashtag many-to-many relationship"""
    __tablename__ = "video_hashtags"
    
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), primary_key=True)
    hashtag_id = Column(UUID(as_uuid=True), ForeignKey("hashtags.id"), primary_key=True)
    
    # Additional metadata
    position = Column(Integer, nullable=True)  # Position in caption
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class TrendVideo(Base):
    """Association table for trend-video many-to-many relationship"""
    __tablename__ = "trend_videos"
    
    trend_id = Column(UUID(as_uuid=True), ForeignKey("trends.id"), primary_key=True)
    video_id = Column(UUID(as_uuid=True), ForeignKey("videos.id"), primary_key=True)
    
    # Contribution metrics
    influence_score = Column(Float, nullable=True)  # How much this video contributed to trend
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# PYDANTIC MODELS (REQUEST/RESPONSE SCHEMAS)
# =============================================================================

class CreatorBase(BaseModel):
    """Base Pydantic model for Creator"""
    username: str = Field(..., min_length=1, max_length=100, description="TikTok username")
    display_name: Optional[str] = Field(None, max_length=200)
    bio: Optional[str] = None
    profile_picture_url: Optional[HttpUrl] = None
    
    followers_count: int = Field(default=0, ge=0)
    following_count: int = Field(default=0, ge=0)
    videos_count: int = Field(default=0, ge=0)
    likes_count: int = Field(default=0, ge=0)
    
    is_verified: bool = False
    is_private: bool = False
    
    country: Optional[str] = Field(None, max_length=2, pattern=r'^[A-Z]{2}$')
    region: Optional[str] = Field(None, max_length=100)
    
    @validator('username')
    def validate_username(cls, v):
        if not v or len(v) < 1:
            raise ValueError('Username cannot be empty')
        return v.lower()


class CreatorCreate(CreatorBase):
    """Model for creating a new creator"""
    pass


class CreatorUpdate(BaseModel):
    """Model for updating creator information"""
    display_name: Optional[str] = Field(None, max_length=200)
    bio: Optional[str] = None
    profile_picture_url: Optional[HttpUrl] = None
    followers_count: Optional[int] = Field(None, ge=0)
    following_count: Optional[int] = Field(None, ge=0)
    videos_count: Optional[int] = Field(None, ge=0)
    likes_count: Optional[int] = Field(None, ge=0)
    is_verified: Optional[bool] = None
    is_private: Optional[bool] = None
    country: Optional[str] = Field(None, max_length=2, pattern=r'^[A-Z]{2}$')
    region: Optional[str] = Field(None, max_length=100)


class CreatorResponse(CreatorBase):
    """Response model for creator data"""
    id: uuid.UUID
    created_at: datetime
    updated_at: Optional[datetime]
    last_scraped_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class VideoBase(BaseModel):
    """Base Pydantic model for Video"""
    tiktok_id: str = Field(..., min_length=1, max_length=100, description="TikTok video ID")
    caption: Optional[str] = None
    video_url: HttpUrl
    thumbnail_url: Optional[HttpUrl] = None
    duration_seconds: Optional[int] = Field(None, ge=0)
    
    views_count: int = Field(default=0, ge=0)
    likes_count: int = Field(default=0, ge=0)
    shares_count: int = Field(default=0, ge=0)
    comments_count: int = Field(default=0, ge=0)
    
    category: Optional[str] = Field(None, max_length=50)
    language: Optional[str] = Field(None, max_length=10)
    
    posted_at: datetime
    
    @validator('tiktok_id')
    def validate_tiktok_id(cls, v):
        if not v or len(v) < 1:
            raise ValueError('TikTok ID cannot be empty')
        return v


class VideoCreate(VideoBase):
    """Model for creating a new video"""
    creator_username: str = Field(..., min_length=1, max_length=100)
    hashtags: List[str] = Field(default_factory=list)


class VideoUpdate(BaseModel):
    """Model for updating video information"""
    caption: Optional[str] = None
    views_count: Optional[int] = Field(None, ge=0)
    likes_count: Optional[int] = Field(None, ge=0)
    shares_count: Optional[int] = Field(None, ge=0)
    comments_count: Optional[int] = Field(None, ge=0)
    category: Optional[str] = Field(None, max_length=50)


class VideoResponse(VideoBase):
    """Response model for video data"""
    id: uuid.UUID
    creator_id: uuid.UUID
    engagement_rate: Optional[float]
    normalized_reach: Optional[float]
    similarity_score: Optional[float]
    uplift_score: Optional[float]
    uts_score: Optional[float]
    scraped_at: datetime
    
    class Config:
        from_attributes = True


class TrendBase(BaseModel):
    """Base Pydantic model for Trend"""
    name: str = Field(..., min_length=1, max_length=200, description="Trend name")
    description: Optional[str] = None
    status: TrendStatus = TrendStatus.EMERGING
    
    uts_score: float = Field(..., description="Universal Trending Score")
    velocity: Optional[float] = None
    acceleration: Optional[float] = None
    
    video_count: int = Field(default=0, ge=0)
    total_views: int = Field(default=0, ge=0)
    total_engagement: int = Field(default=0, ge=0)
    
    start_time: datetime
    peak_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class TrendCreate(TrendBase):
    """Model for creating a new trend"""
    primary_hashtag: Optional[str] = None


class TrendResponse(TrendBase):
    """Response model for trend data"""
    id: uuid.UUID
    primary_hashtag_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class UTSRequest(BaseModel):
    """Request model for UTS calculation"""
    views: int = Field(..., ge=0, description="Video view count")
    followers: int = Field(..., ge=0, description="Creator follower count")
    template_reaches: List[float] = Field(..., min_items=1, description="Template video reach metrics")
    baseline_reaches: List[float] = Field(..., min_items=1, description="Baseline video reach metrics")
    vec_a: List[float] = Field(..., min_items=2, description="First vector for similarity")
    vec_b: List[float] = Field(..., min_items=2, description="Second vector for similarity")
    
    @root_validator(skip_on_failure=True)
    def validate_vectors(cls, values):
        vec_a = values.get('vec_a')
        vec_b = values.get('vec_b')
        if vec_a and vec_b and len(vec_a) != len(vec_b):
            raise ValueError('Vectors must have the same dimension')
        return values


class UTSResponse(BaseModel):
    """Response model for UTS calculation"""
    normalized_reach: float
    similarity: float
    uplift: float
    universal_trending_score: float
    
    class Config:
        schema_extra = {
            "example": {
                "normalized_reach": 1.5,
                "similarity": 0.8,
                "uplift": 1000.0,
                "universal_trending_score": 401.32
            }
        }


# =============================================================================
# DATABASE SESSION MANAGEMENT
# =============================================================================

class DatabaseManager:
    """
    Manages database connections and sessions
    """
    
    def __init__(self):
        from sqlalchemy import create_engine
        
        # Create engine with pgvector support
        self.engine = create_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,
            pool_size=20,
            max_overflow=0,
            pool_pre_ping=True,
            pool_recycle=300
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        logger.info("🗄️  DatabaseManager initialized")
    
    def get_session(self) -> Session:
        """Get a database session"""
        return self.SessionLocal()
    
    def create_tables(self):
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("🗄️  Database tables created")
    
    def drop_tables(self):
        """Drop all database tables (use with caution)"""
        Base.metadata.drop_all(bind=self.engine)
        logger.info("🗄️  Database tables dropped")


# Global database manager instance
db_manager = DatabaseManager()

# Dependency for FastAPI
def get_db():
    """Database dependency for FastAPI"""
    db = db_manager.get_session()
    try:
        yield db
    finally:
        db.close()


# =============================================================================
# MODEL UTILITIES
# =============================================================================

def validate_embeddings(embeddings: List[float], expected_dim: int = VECTOR_DIM) -> bool:
    """Validate embedding vector dimensions"""
    if len(embeddings) != expected_dim:
        logger.warning(f"Embedding dimension mismatch: expected {expected_dim}, got {len(embeddings)}")
        return False
    
    # Check for NaN or infinity values
    for val in embeddings:
        if not isinstance(val, (int, float)) or any([
            val != val,  # NaN check
            val == float('inf'),
            val == float('-inf')
        ]):
            return False
    
    return True


print("🗄️  TrendScout AI Database Models initialized")
print(f"📊 Vector dimension: {VECTOR_DIM}")
print(f"🔗 Database URL: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else 'localhost'}")