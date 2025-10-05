"""
Enhanced services for Porto Public Transport App community features
UPDATED: Added missing get_all_routes and get_all_stops methods
"""

from sqlalchemy.orm import Session
from stcp.database.crud import (
    CacheManager, UserManager, ReportManager, AlertManager,
    FavoriteManager, TripManager, GamificationManager
)
from stcp.external.stcp_client import stcp_client
from stcp.models.schemas import APIResponse
from stcp.core.config import settings
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging
import json
import uuid

logger = logging.getLogger(__name__)

class STCPService:
    """Enhanced STCP service with community features"""
    
    def __init__(self, db: Session):
        self.db = db
        self.cache_manager = CacheManager(db)
    
    def build_endpoint_key(self, **kwargs) -> str:
        """Build a unique key for caching"""
        key_parts = []
        for key, value in sorted(kwargs.items()):
            if value is not None:
                key_parts.append(f"{key}:{value}")
        return "|".join(key_parts)
    
    async def _get_data_with_cache(self, endpoint: str, cache_duration: int, 
                                 fetch_function, force_refresh: bool = False, 
                                 **params) -> APIResponse:
        """Generic method to get data with caching logic"""
        try:
            endpoint_key = self.build_endpoint_key(**params)
            
            # Check cache unless force refresh
            if not force_refresh:
                cached_response = self.cache_manager.get_cached_response(
                    endpoint, endpoint_key, cache_duration
                )

                if cached_response:
                    return APIResponse(
                        success=True,
                        data=cached_response["data"],
                        cached=True,
                        last_updated=cached_response["last_updated"]
                    )
            
            # Fetch fresh data
            fresh_data = await fetch_function(**params)
            
            if fresh_data is not None:
                self.cache_manager.store_response(endpoint, endpoint_key, fresh_data)
                return APIResponse(
                    success=True,
                    data=fresh_data,
                    cached=False,
                    last_updated=datetime.now()
                )
            else:
                return APIResponse(
                    success=False,
                    error="Official API unavailable"
                )
                    
        except Exception as e:
            logger.error(f"Error in _get_data_with_cache for {endpoint}: {e}")
            return APIResponse(success=False, error=f"Service error: {str(e)}")
    
    # NEW: System-wide endpoints for complete STCP API coverage
    async def get_all_routes(self, force_refresh: bool = False) -> APIResponse:
        """Get all available routes in the STCP system"""
        async def fetch_all_routes():
            return await stcp_client.get_all_routes()
            
        return await self._get_data_with_cache(
            "all_routes", settings.CACHE_DURATION_ROUTES * 2,  # Cache longer for system-wide data
            fetch_all_routes, force_refresh
        )
        
    async def get_route_details(self, route_id: str, force_refresh: bool = False) -> APIResponse:
        """Get detailed info for a specific route"""
        async def fetch_route_details(route_id: str):
            return await stcp_client.get_route_info(route_id)
        
        return await self._get_data_with_cache(
            "route_details", settings.CACHE_DURATION_ROUTES,
            fetch_route_details, force_refresh,
            route_id=route_id
        )
    
    async def get_all_stops(self, force_refresh: bool = False) -> APIResponse:
        """Get all available stops in the STCP system"""
        async def fetch_all_stops():
            return await stcp_client.get_all_stops()
            
        return await self._get_data_with_cache(
            "all_stops", settings.CACHE_DURATION_STOPS * 2,  # Cache longer for system-wide data
            fetch_all_stops, force_refresh
        )
        
    async def get_stop_details(self, stop_id: str, force_refresh: bool = False) -> APIResponse:
        """Get detailed info for a specific stop"""
        async def fetch_stop_details(stop_id: str):
            return await stcp_client.get_stop_info(stop_id)
        
        return await self._get_data_with_cache(
            "stop_details", settings.CACHE_DURATION_STOPS,
            fetch_stop_details, force_refresh,
            stop_id=stop_id
        )
    
    # Original STCP API methods with caching
    async def get_route_stops_direction(self, route_id: str, direction_id: int, 
                                      force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "route_stops_direction", settings.CACHE_DURATION_ROUTES,
            stcp_client.get_route_stops_direction, force_refresh,
            route_id=route_id, direction_id=direction_id
        )
    
    async def get_route_services(self, route_id: str, date: str, 
                               force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "route_services", settings.CACHE_DURATION_SERVICES,
            stcp_client.get_route_services, force_refresh,
            route_id=route_id, date=date
        )
    
    async def get_route_schedule(self, route_id: str, service_id: str, direction_id: int,
                               force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "route_schedule", settings.CACHE_DURATION_SCHEDULES,
            stcp_client.get_route_schedule, force_refresh,
            route_id=route_id, service_id=service_id, direction_id=direction_id
        )
    
    async def get_route_shape(self, route_id: str, direction_id: int,
                            force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "route_shape", settings.CACHE_DURATION_SHAPES,
            stcp_client.get_route_shape, force_refresh,
            route_id=route_id, direction_id=direction_id
        )
    
    async def get_stop_realtime(self, stop_id: str, force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "stop_realtime", settings.CACHE_DURATION_REALTIME,
            stcp_client.get_stop_realtime, force_refresh,
            stop_id=stop_id
        )
    
    async def get_stop_routes(self, stop_id: str, force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "stop_routes", settings.CACHE_DURATION_STOPS,
            stcp_client.get_stop_routes, force_refresh,
            stop_id=stop_id
        )
    
    async def get_stop_services(self, stop_id: str, date: str,
                              force_refresh: bool = False) -> APIResponse:
        return await self._get_data_with_cache(
            "stop_services", settings.CACHE_DURATION_SERVICES,
            stcp_client.get_stop_services, force_refresh,
            stop_id=stop_id, date=date
        )

class CommunityService:
    """Service for community features"""
    
    def __init__(self, db: Session):
        self.db = db
        self.user_manager = UserManager(db)
        self.report_manager = ReportManager(db)
        self.gamification_manager = GamificationManager(db)
    
    def create_user(self, user_data: Dict[str, Any]) -> APIResponse:
        """Create new user account"""
        try:
            user_data['user_id'] = str(uuid.uuid4())
            user = self.user_manager.create_user(user_data)
            
            return APIResponse(
                success=True,
                data={
                    "user_id": user.user_id,
                    "username": user.username,
                    "created_at": user.created_at
                }
            )
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return APIResponse(success=False, error=str(e))
    
    def get_user_profile(self, user_id: str) -> APIResponse:
        """Get user profile"""
        try:
            user = self.user_manager.get_user_by_id(user_id)
            if not user:
                return APIResponse(success=False, error="User not found")
            
            badges = json.loads(user.badges) if user.badges else []
            
            return APIResponse(
                success=True,
                data={
                    "user_id": user.user_id,
                    "username": user.username,
                    "reputation_score": user.reputation_score,
                    "total_points": user.total_points,
                    "level": user.level,
                    "badges": badges
                }
            )
        except Exception as e:
            return APIResponse(success=False, error=str(e))
    
    async def create_report(self, user_id: str, report_data: Dict[str, Any]) -> APIResponse:
        """Create user report"""
        try:
            user = self.user_manager.get_user_by_id(user_id)
            if not user:
                return APIResponse(success=False, error="User not found")
            
            report = self.report_manager.create_report(user.id, report_data)
            self.user_manager.update_user_points(user_id, settings.POINTS_PER_REPORT)
            
            return APIResponse(success=True, data={"report_id": report.id})
        except Exception as e:
            return APIResponse(success=False, error=str(e))

class LocationService:
    """Service for geolocation features"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def find_nearby_stops(self, latitude: float, longitude: float, 
                         radius_km: float = None, limit: int = None) -> APIResponse:
        """Find nearby stops and stations"""
        try:
            if radius_km is None:
                radius_km = settings.NEARBY_SEARCH_RADIUS_KM
            if limit is None:
                limit = settings.MAX_NEARBY_RESULTS
            
            # Mock nearby search - in real implementation, use spatial database queries
            nearby_data = [
                {
                    "stop_id": "CMS5",
                    "stop_name": "Campanhã",
                    "distance_km": 0.3,
                    "latitude": latitude + 0.002,
                    "longitude": longitude + 0.001
                },
                {
                    "stop_id": "BOA1", 
                    "stop_name": "Boa Vista",
                    "distance_km": 0.8,
                    "latitude": latitude + 0.005,
                    "longitude": longitude - 0.003
                }
            ]
            
            return APIResponse(success=True, data=nearby_data)
        except Exception as e:
            return APIResponse(success=False, error=str(e))

class FavoriteService:
    """Service for user favorites"""
    
    def __init__(self, db: Session):
        self.db = db
        self.favorite_manager = FavoriteManager(db)
        self.user_manager = UserManager(db)
    
    async def add_favorite(self, user_id: str, favorite_data: Dict[str, Any]) -> APIResponse:
        """Add favorite for user"""
        try:
            user = self.user_manager.get_user_by_id(user_id)
            if not user:
                return APIResponse(success=False, error="User not found")
            
            favorite = self.favorite_manager.add_favorite(user.id, favorite_data)
            
            return APIResponse(
                success=True,
                data={"favorite_id": favorite.id}
            )
        except Exception as e:
            return APIResponse(success=False, error=str(e))

class RouteplanningService:
    """Service for multimodal route planning"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def plan_route(self, request_data: Dict[str, Any]) -> APIResponse:
        """Plan multimodal route (simplified implementation)"""
        try:
            # Mock route planning response
            route_options = [{
                "total_duration": 35,
                "walking_duration": 8,
                "transfers": 1,
                "segments": [
                    {"type": "walking", "duration": 5, "description": "Walk to Metro Station"},
                    {"type": "metro", "duration": 15, "route": "Metro Line A"}, 
                    {"type": "bus", "duration": 15, "route": "Bus 704"}
                ],
                "accessibility_friendly": True,
                "reliability_score": 0.85
            }]
            
            return APIResponse(
                success=True,
                data={
                    "routes": route_options,
                    "generated_at": datetime.now()
                }
            )
        except Exception as e:
            return APIResponse(success=False, error=str(e))