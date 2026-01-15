"""
TrendScout AI - Configuration Module
CTO & Lead Architect: Production-ready configuration management
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field
import torch


class Settings(BaseSettings):
    """
    Application settings with environment variable validation.
    Uses Pydantic BaseSettings for automatic environment variable loading.
    """
    
    # =============================================================================
    # CORE APPLICATION SETTINGS
    # =============================================================================
    APP_NAME: str = "TrendScout AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    DEBUG: bool = Field(default=False, env="DEBUG")
    
    # =============================================================================
    # APIFY CONFIGURATION (REQUIRED FOR TIKTOK SCRAPING)
    # =============================================================================
    APIFY_TOKEN: str = Field(..., env="APIFY_TOKEN")  # Required for Apify authentication
    APIFY_TIKTOK_SCRAPER_ACTOR: str = "clockworks/tiktok-scraper"  # Specific actor as specified
    
    # =============================================================================
    # DATABASE CONFIGURATION
    # =============================================================================
    # PostgreSQL with pgvector for embeddings
    POSTGRES_HOST: str = Field(default="localhost", env="POSTGRES_HOST")
    POSTGRES_PORT: int = Field(default=5432, env="POSTGRES_PORT")
    POSTGRES_DB: str = Field(default="trendscout_db", env="POSTGRES_DB")
    POSTGRES_USER: str = Field(default="trendscout", env="POSTGRES_USER")
    POSTGRES_PASSWORD: str = Field(..., env="POSTGRES_PASSWORD")
    
    # Neo4j for Knowledge Graph
    NEO4J_URI: str = Field(..., env="NEO4J_URI")  # e.g., "bolt://localhost:7687"
    NEO4J_USER: str = Field(default="neo4j", env="NEO4J_USER")
    NEO4J_PASSWORD: str = Field(..., env="NEO4J_PASSWORD")
    
    # =============================================================================
    # AI/ML CONFIGURATION
    # =============================================================================
    # OpenAI Configuration for CLIP
    OPENAI_API_KEY: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    
    # CLIP Model Configuration
    CLIP_MODEL_NAME: str = "ViT-B/32"  # Exact model as specified
    CLIP_EMBEDDING_DIM: int = 512  # 512-dimensional vectors as specified
    
    # PyTorch Configuration
    TORCH_DEVICE: str = Field(default="auto", env="TORCH_DEVICE")  # auto, cuda, cpu
    
    # =============================================================================
    # UNIVERSAL TRENDING SCORE (UTS) WEIGHTS
    # These weights are formally verified and MUST NOT be modified
    # UTS = 0.4 * Similarity + 0.4 * Uplift + 0.2 * NormalizedReach
    # =============================================================================
    UTS_WEIGHT_SIMILARITY: float = 0.4  # Weight for similarity component
    UTS_WEIGHT_UPLIFT: float = 0.4      # Weight for uplift component
    UTS_WEIGHT_REACH: float = 0.2       # Weight for normalized reach component
    
    # =============================================================================
    # VALIDATION CONSTANTS
    # =============================================================================
    MIN_VIEWS_FOR_TRENDING: int = 1000  # Minimum views to be considered for trending
    MIN_FOLLOWERS_FOR_CREATOR: int = 100  # Minimum followers for creator validation
    MAX_EMBEDDING_BATCH_SIZE: int = 32  # Batch size for CLIP embedding generation
    
    # =============================================================================
    # RATE LIMITING & PERFORMANCE
    # =============================================================================
    APIFY_RATE_LIMIT_RPM: int = 100  # Requests per minute for Apify
    MAX_CONCURRENT_SCRAPERS: int = 5  # Maximum concurrent scraping jobs
    EMBEDDING_CACHE_TTL_SECONDS: int = 3600  # 1 hour cache for embeddings
    
    # =============================================================================
    # DERIVED PROPERTIES
    # =============================================================================
    @property
    def DATABASE_URL(self) -> str:
        """PostgreSQL connection URL with pgvector support"""
        return f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    @property
    def TORCH_DEVICE_ACTUAL(self) -> str:
        """Actual PyTorch device to use"""
        if self.TORCH_DEVICE == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"
        return self.TORCH_DEVICE
    
    @property
    def UTS_WEIGHTS(self) -> dict:
        """UTS weights as a dictionary for easy access"""
        return {
            "similarity": self.UTS_WEIGHT_SIMILARITY,
            "uplift": self.UTS_WEIGHT_UPLIFT,
            "reach": self.UTS_WEIGHT_REACH
        }
    
    # =============================================================================
    # VALIDATION
    # =============================================================================
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def validate_utsc_weights(self) -> bool:
        """Validate that UTS weights sum to 1.0"""
        total = sum([
            self.UTS_WEIGHT_SIMILARITY,
            self.UTS_WEIGHT_UPLIFT,
            self.UTS_WEIGHT_REACH
        ])
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"UTS weights must sum to 1.0, current sum: {total}")
        return True


# Global settings instance
settings = Settings()

# Validate UTS weights on import
settings.validate_utsc_weights()

# =============================================================================
# ADDITIONAL CONFIGURATION CONSTANTS
# =============================================================================

# Trend Categories for Classification
TREND_CATEGORIES = [
    "dance",
    "comedy", 
    "challenge",
    "educational",
    "lifestyle",
    "food",
    "fashion",
    "music",
    "art",
    "technology",
    "gaming",
    "fitness",
    "beauty",
    "travel",
    "other"
]

# TikTok Content Types
CONTENT_TYPES = [
    "video",
    "live",
    "story"
]

# Neo4j Relationship Types
NEO4J_RELATIONSHIPS = {
    "CREATED": "CREATED",
    "USES_SOUND": "USES_SOUND", 
    "HAS_HASHTAG": "HAS_HASHTAG",
    "LOCATED_AT": "LOCATED_AT",
    "FOLLOWS": "FOLLOWS",
    "SIMILAR_TO": "SIMILAR_TO",
    "TRENDING_IN": "TRENDING_IN"
}

# Embedding Vector Dimensions (must match CLIP output)
EMBEDDING_DIMENSIONS = {
    "visual": 512,  # CLIP ViT-B/32 visual embeddings
    "text": 512     # CLIP text embeddings
}

# Time windows for trend analysis (in hours)
TREND_WINDOWS = {
    "immediate": 1,
    "short": 24,
    "medium": 168,  # 1 week
    "long": 720     # 30 days
}

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_version() -> str:
    """Get application version"""
    return settings.APP_VERSION

def is_production() -> bool:
    """Check if running in production environment"""
    return settings.ENVIRONMENT.lower() == "production"

def get_torch_device() -> str:
    """Get the actual PyTorch device to use"""
    return settings.TORCH_DEVICE_ACTUAL

print(f"✅ TrendScout AI Configuration Loaded")
print(f"📊 UTS Weights: Similarity={settings.UTS_WEIGHT_SIMILARITY}, Uplift={settings.UTS_WEIGHT_UPLIFT}, Reach={settings.UTS_WEIGHT_REACH}")
print(f"🚀 Torch Device: {get_torch_device()}")
print(f"🗄️  Database: {settings.POSTGRES_DB} @ {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")