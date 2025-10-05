"""
Porto Public Transport API - Enhanced with Community Features

A comprehensive API for Porto public transport system with:
- Original STCP API endpoints with intelligent caching
- Community features (Waze-style reporting)
- Multimodal route planning
- Geolocation services
- User favorites and trip history
- Gamification and reputation system
- Smart notifications
"""

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.sql import text
from contextlib import asynccontextmanager

from stcp.core.config import settings
from stcp.database.connection import get_db, create_tables
from stcp.routes.stcp_routes import router as stcp_router
from stcp.routes.community import router as community_router
from stcp.routes.location import router as location_router
from stcp.routes.favorites import router as favorites_router
from stcp.models.schemas import APIResponse

import logging
import uvicorn
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("🚀 Starting Porto Public Transport API...")
    try:
        create_tables()
        logger.info("✅ Database initialized successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize: {e}")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Porto Public Transport API...")

# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(stcp_router)           # Original STCP API endpoints
app.include_router(community_router)     # Community features  
app.include_router(location_router)      # Location and routing
app.include_router(favorites_router)     # Favorites and notifications

@app.get("/", response_model=APIResponse)
async def root():
    """Root endpoint with service information and feature overview"""
    return APIResponse(
        success=True,
        data={
            "service": settings.API_TITLE,
            "version": settings.API_VERSION,
            "description": settings.API_DESCRIPTION,
            "documentation": "/docs",
            "health": "/health",
            
            "core_features": {
                "stcp_api": {
                    "description": "Complete STCP official API with caching",
                    "endpoints": [
                        "GET /api/route/{id}/stops/direction",
                        "GET /api/route/{id}/services", 
                        "GET /api/route/{id}/schedule",
                        "GET /api/route/{id}/shape",
                        "GET /api/stops/{id}",
                        "GET /api/stops/{id}/realtime",
                        "GET /api/stops/{id}/routes",
                        "GET /api/stops/{id}/services"
                    ]
                },
                
                "community_features": {
                    "description": "Waze-style community reporting",
                    "endpoints": [
                        "POST /api/community/users",
                        "GET /api/community/users/{id}",
                        "POST /api/community/reports",
                        "GET /api/community/reports",
                        "POST /api/community/reports/{id}/vote",
                        "GET /api/community/leaderboard"
                    ]
                },
                
                "location_services": {
                    "description": "Geolocation and route planning",
                    "endpoints": [
                        "GET /api/location/nearby",
                        "POST /api/location/route-planning",
                        "GET /api/location/alternative-routes",
                        "POST /api/location/trips/start",
                        "GET /api/location/trips/history"
                    ]
                },
                
                "personalization": {
                    "description": "User favorites and notifications",
                    "endpoints": [
                        "POST /api/user/favorites",
                        "GET /api/user/favorites", 
                        "GET /api/user/notifications",
                        "GET /api/user/alerts"
                    ]
                }
            },
            
            "key_capabilities": [
                "🚌 Complete STCP API coverage with intelligent caching",
                "👥 Community reporting (delays, overcrowding, issues)",
                "🗺️ Multimodal route planning (Metro + STCP + walking)",
                "📍 Geolocation-based nearby stop search", 
                "⭐ User favorites and trip history",
                "🎯 Smart notifications and service alerts",
                "🏆 Gamification with badges and leaderboards",
                "📱 Mobile-friendly API design"
            ]
        }
    )

@app.get("/health", response_model=APIResponse)
async def health_check(db: Session = Depends(get_db)):
    """Enhanced health check with system status"""
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        
        # Get basic statistics
        from stcp.models.database import User, UserReport, APICache
        
        user_count = db.query(User).count()
        report_count = db.query(UserReport).count()
        cache_count = db.query(APICache).count()
        
        return APIResponse(
            success=True,
            data={
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "version": settings.API_VERSION,
                "database": "connected",
                "statistics": {
                    "registered_users": user_count,
                    "community_reports": report_count,
                    "cached_responses": cache_count
                },
                "features_enabled": [
                    "stcp_api_caching",
                    "community_reporting", 
                    "geolocation_search",
                    "route_planning",
                    "user_favorites",
                    "gamification",
                    "smart_notifications"
                ]
            }
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return APIResponse(
            success=False,
            error=f"Health check failed: {str(e)}",
            data={
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat()
            }
        )

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )