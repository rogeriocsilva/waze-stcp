"""
Original STCP API endpoints with enhanced caching and error handling
UPDATED: Added missing get_all_routes and get_all_stops endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from stcp.database.connection import get_db
from stcp.services.enhanced_services import STCPService
from stcp.models.schemas import APIResponse
from stcp.utils.helpers import (
    validate_route_id, validate_stop_id, validate_direction_id, format_date_for_api
)
from datetime import date
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["stcp"])

# NEW: System-wide endpoints for complete STCP API coverage
@router.get("/routes")
async def get_all_routes(
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get all available routes in the STCP system.
    
    This endpoint returns a complete list of all public transport routes
    available in Porto, typically obtained from GTFS data or similar.
    """
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_all_routes(force_refresh)
        
        if not result.success and "unavailable" not in (result.error or ""):
            raise HTTPException(status_code=503, detail=result.error)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting all routes: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/routes/{route_id}")
async def get_route_info(
    route_id: str = Path(..., description="Route ID (e.g., 704, 200, M300)"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific route."""
    
    if not validate_route_id(route_id):
        raise HTTPException(status_code=400, detail="Invalid route ID format")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_route_details(route_id, force_refresh)
        
        if not result.success and "not found" in (result.error or "").lower():
            raise HTTPException(status_code=404, detail=f"Route {route_id} not found")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting route info: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops")
async def get_all_stops(
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get all available stops in the STCP system.
    
    This endpoint returns a complete list of all public transport stops
    available in Porto, typically obtained from GTFS data or similar.
    """
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_all_stops(force_refresh)
        
        if not result.success and "unavailable" not in (result.error or ""):
            raise HTTPException(status_code=503, detail=result.error)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting all stops: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Original STCP API endpoints
@router.get("/routes/{route_id}/direction")
async def get_route_stops_direction(
    route_id: str = Path(..., description="Route ID (e.g., 704, 200, M300)"),
    direction_id: int = Query(0, description="Direction ID (0 or 1)"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get stops for a specific route and direction from STCP official API."""
    
    if not validate_route_id(route_id):
        raise HTTPException(status_code=400, detail="Invalid route ID format")
    
    if not validate_direction_id(direction_id):
        raise HTTPException(status_code=400, detail="Direction ID must be 0 or 1")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_route_stops_direction(
            route_id, direction_id, force_refresh
        )
        
        if not result.success and "unavailable" not in (result.error or ""):
            raise HTTPException(status_code=503, detail=result.error)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting route stops direction: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/routes/{route_id}/services")
async def get_route_services(
    route_id: str = Path(..., description="Route ID"),
    date: str = Query(None, description="Date in YYYY-MM-DD format (defaults to today)"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get available services for a specific route and date."""
    
    if not validate_route_id(route_id):
        raise HTTPException(status_code=400, detail="Invalid route ID format")
    
    formatted_date = format_date_for_api(date)
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_route_services(
            route_id, formatted_date, force_refresh
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting route services: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/routes/{route_id}/schedule")
async def get_route_schedule(
    route_id: str = Path(..., description="Route ID"),
    service_id: str = Query(..., description="Service ID"),
    direction_id: int = Query(0, description="Direction ID (0 or 1)"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get schedule/timetable for a specific route, service, and direction."""
    
    if not validate_route_id(route_id):
        raise HTTPException(status_code=400, detail="Invalid route ID format")
    
    if not validate_direction_id(direction_id):
        raise HTTPException(status_code=400, detail="Direction ID must be 0 or 1")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_route_schedule(
            route_id, service_id, direction_id, force_refresh
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting route schedule: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/routes/{route_id}/shape")
async def get_route_shape(
    route_id: str = Path(..., description="Route ID"),
    direction_id: int = Query(0, description="Direction ID (0 or 1)"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get geographic shape (path) for a specific route and direction."""
    
    if not validate_route_id(route_id):
        raise HTTPException(status_code=400, detail="Invalid route ID format")
    
    if not validate_direction_id(direction_id):
        raise HTTPException(status_code=400, detail="Direction ID must be 0 or 1")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_route_shape(
            route_id, direction_id, force_refresh
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting route shape: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops/{stop_id}")
async def get_stop_info(
    stop_id: str = Path(..., description="Stop ID"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific stop."""
    
    if not validate_stop_id(stop_id):
        raise HTTPException(status_code=400, detail="Invalid stop ID format")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_stop_details(stop_id, force_refresh)
        
        if not result.success and "not found" in (result.error or "").lower():
            raise HTTPException(status_code=404, detail=f"Stop {stop_id} not found")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting stop info: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops/{stop_id}/realtime")
async def get_stop_realtime(
    stop_id: str = Path(..., description="Stop ID"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get real-time information for a specific stop."""
    
    if not validate_stop_id(stop_id):
        raise HTTPException(status_code=400, detail="Invalid stop ID format")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_stop_realtime(stop_id, force_refresh)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting stop realtime: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops/{stop_id}/routes")
async def get_stop_routes(
    stop_id: str = Path(..., description="Stop ID"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get all routes that serve a specific stop."""
    
    if not validate_stop_id(stop_id):
        raise HTTPException(status_code=400, detail="Invalid stop ID format")
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_stop_routes(stop_id, force_refresh)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting stop routes: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops/{stop_id}/services")
async def get_stop_services(
    stop_id: str = Path(..., description="Stop ID"),
    date: str = Query(None, description="Date in YYYY-MM-DD format"),
    force_refresh: bool = Query(False, description="Force refresh from official API"),
    db: Session = Depends(get_db)
):
    """Get service information for a specific stop and date."""
    
    if not validate_stop_id(stop_id):
        raise HTTPException(status_code=400, detail="Invalid stop ID format")
    
    formatted_date = format_date_for_api(date)
    
    try:
        stcp_service = STCPService(db)
        result = await stcp_service.get_stop_services(
            stop_id, formatted_date, force_refresh
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting stop services: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")