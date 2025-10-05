"""
Location services and routing endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from stcp.database.connection import get_db
from stcp.services.enhanced_services import LocationService, RouteplanningService
from stcp.models.schemas import (
    APIResponse, RoutePlanningRequestSchema
)
from stcp.database.crud import TripManager, UserManager
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/location", tags=["location"])

@router.get("/nearby", response_model=APIResponse)
async def find_nearby_stops(
    latitude: float = Query(..., ge=-90, le=90, description="Latitude coordinate"),
    longitude: float = Query(..., ge=-180, le=180, description="Longitude coordinate"),
    radius_km: Optional[float] = Query(2.0, ge=0.1, le=10.0, description="Search radius in kilometers"),
    limit: Optional[int] = Query(20, ge=1, le=100, description="Maximum number of results"),
    db: Session = Depends(get_db)
):
    """Find nearby stops and stations using geolocation."""
    try:
        location_service = LocationService(db)
        result = location_service.find_nearby_stops(
            latitude, longitude, radius_km, limit
        )

        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding nearby stops: {e}")
        raise HTTPException(status_code=500, detail="Failed to find nearby stops")

@router.post("/route-planning", response_model=APIResponse)
async def plan_multimodal_route(
    route_request: RoutePlanningRequestSchema,
    db: Session = Depends(get_db)
):
    """Plan multimodal routes combining Metro, STCP buses, and walking."""
    try:
        routing_service = RouteplanningService(db)
        result = routing_service.plan_route(route_request.dict())

        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error planning route: {e}")
        raise HTTPException(status_code=500, detail="Failed to plan route")

@router.get("/alternative-routes", response_model=APIResponse)
async def get_alternative_routes(
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),  
    dest_lon: float = Query(..., ge=-180, le=180),
    avoid_route: Optional[str] = Query(None, description="Route ID to avoid"),
    max_walking: Optional[int] = Query(1000, description="Max walking distance in meters"),
    db: Session = Depends(get_db)
):
    """Get alternative routes avoiding specific routes or stops."""
    try:
        routing_service = RouteplanningService(db)

        request_data = {
            "origin_lat": origin_lat,
            "origin_lon": origin_lon,
            "destination_lat": dest_lat,
            "destination_lon": dest_lon,
            "max_walking_distance": max_walking,
            "avoid_routes": [avoid_route] if avoid_route else []
        }

        result = routing_service.plan_route(request_data)

        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alternative routes: {e}")
        raise HTTPException(status_code=500, detail="Failed to get alternative routes")

@router.post("/trips/start", response_model=APIResponse)
async def start_trip_tracking(
    user_id: str = Query(..., description="User ID"),
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),
    dest_lon: float = Query(..., ge=-180, le=180),
    planned_duration: int = Query(..., ge=1, description="Planned duration in minutes"),
    trip_purpose: Optional[str] = Query("other", description="Trip purpose"),
    db: Session = Depends(get_db)
):
    """Start tracking a new trip for analytics and personalization."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        trip_manager = TripManager(db)

        from datetime import datetime, timedelta
        trip_data = {
            "origin_lat": origin_lat,
            "origin_lon": origin_lon,
            "destination_lat": dest_lat,
            "destination_lon": dest_lon,
            "routes_used": [],
            "transport_modes": ["bus", "metro"],
            "planned_start": datetime.now(),
            "planned_end": datetime.now() + timedelta(minutes=planned_duration),
            "planned_duration": planned_duration,
            "trip_purpose": trip_purpose
        }

        trip = trip_manager.create_trip(user.id, trip_data)

        return APIResponse(
            success=True,
            data={
                "trip_id": trip.id,
                "started_at": trip.created_at
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting trip tracking: {e}")
        raise HTTPException(status_code=500, detail="Failed to start trip tracking")

@router.get("/trips/history", response_model=APIResponse)
async def get_trip_history(
    user_id: str = Query(..., description="User ID"),
    limit: int = Query(50, ge=1, le=100, description="Number of trips to return"),
    db: Session = Depends(get_db)
):
    """Get user's trip history for analytics and insights."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        trip_manager = TripManager(db)
        trips = trip_manager.get_user_trips(user.id, limit)

        trips_data = []
        for trip in trips:
            import json
            routes_used = json.loads(trip.routes_used) if trip.routes_used else []
            transport_modes = json.loads(trip.transport_modes) if trip.transport_modes else []

            trips_data.append({
                "id": trip.id,
                "origin_lat": trip.origin_lat,
                "origin_lon": trip.origin_lon,
                "destination_lat": trip.destination_lat,
                "destination_lon": trip.destination_lon,
                "routes_used": routes_used,
                "transport_modes": transport_modes,
                "planned_duration": trip.planned_duration,
                "actual_duration": trip.actual_duration,
                "user_rating": trip.user_rating,
                "delay_minutes": trip.delay_minutes,
                "created_at": trip.created_at
            })

        return APIResponse(success=True, data=trips_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting trip history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get trip history")

@router.get("/distance", response_model=APIResponse)
async def calculate_distance(
    from_lat: float = Query(..., ge=-90, le=90),
    from_lon: float = Query(..., ge=-180, le=180),
    to_lat: float = Query(..., ge=-90, le=90),
    to_lon: float = Query(..., ge=-180, le=180),
    mode: str = Query("walking", description="Travel mode")
):
    """Calculate distance and estimated travel time between two points."""
    try:
        from stcp.utils.helpers import calculate_distance

        distance_km = calculate_distance(from_lat, from_lon, to_lat, to_lon)

        # Estimate travel time based on mode
        if mode == "walking":
            time_minutes = (distance_km / 5) * 60  # 5 km/h walking speed
        elif mode == "driving":
            time_minutes = (distance_km / 25) * 60  # 25 km/h urban driving
        else:  # transit
            time_minutes = (distance_km / 15) * 60  # 15 km/h with waiting

        return APIResponse(
            success=True,
            data={
                "from": {"lat": from_lat, "lon": from_lon},
                "to": {"lat": to_lat, "lon": to_lon},
                "straight_line_distance_km": round(distance_km, 3),
                "estimated_time_minutes": round(time_minutes, 1),
                "travel_mode": mode
            }
        )

    except Exception as e:
        logger.error(f"Error calculating distance: {e}")
        raise HTTPException(status_code=500, detail="Failed to calculate distance")
