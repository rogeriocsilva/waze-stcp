"""
Core configuration settings for Porto Public Transport API
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings"""

    # API Configuration
    API_TITLE: str = "Porto Public Transport API"
    API_VERSION: str = "2.0.0"
    API_DESCRIPTION: str = "Enhanced API for Porto public transport with community features"

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    # Database Configuration
    DATABASE_URL: str = "sqlite:///./porto_transport.db"

    # STCP API Configuration
    STCP_API_BASE: str = "https://stcp.pt/api"
    REQUEST_TIMEOUT: int = 10

    # Cache Configuration (in minutes)
    CACHE_DURATION_ROUTES: int = 60
    CACHE_DURATION_STOPS: int = 30
    CACHE_DURATION_SCHEDULES: int = 60
    CACHE_DURATION_SERVICES: int = 60
    CACHE_DURATION_REALTIME: int = 1
    CACHE_DURATION_SHAPES: int = 1440

    # Geolocation settings
    NEARBY_SEARCH_RADIUS_KM: float = 2.0
    MAX_NEARBY_RESULTS: int = 20

    # Gamification settings
    POINTS_PER_REPORT: int = 10
    POINTS_PER_HELPFUL_VOTE: int = 5
    POINTS_PER_VERIFIED_REPORT: int = 25

    # Community moderation
    MIN_REPUTATION_TO_VERIFY: int = 100
    AUTO_VERIFY_THRESHOLD: int = 3  # Auto-verify reports with 3+ upvotes

    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()
