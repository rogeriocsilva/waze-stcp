from fastapi import  APIRouter, Depends,HTTPException
from typing import List
import logging

from stcp.models import RouteDetailsModel, RouteModel, StopDetailsModel, StopModel
from stcp.service import STCPDataService, get_stcp_service

router = APIRouter(
    prefix="/stcp",
    tags=["stcp"],
    responses={404: {"description": "Not found"}},
)

# Global service instance
stcp_service = get_stcp_service()

# API Routes
@router.get("/routes", response_model=List[RouteModel])
async def get_all_routes(service: STCPDataService = Depends(get_stcp_service)):
    """Get all available routes."""
    try:
        return await service.get_all_routes()
    except Exception as e:
        logging.error(f"Error getting all routes: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/routes/{route_id}", response_model=RouteDetailsModel)
async def get_route_details(route_id: str, service: STCPDataService = Depends(get_stcp_service)):
    """Get route details including all directions with stops in order."""
    try:
        route = await service.get_route_details(route_id)
        if not route:
            raise HTTPException(status_code=404, detail=f"Route {route_id} not found")
        return route
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting route details for {route_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops", response_model=List[StopModel])
async def get_all_stops(service: STCPDataService = Depends(get_stcp_service)):
    """Get all available stops."""
    try:
        return await service.get_all_stops()
    except Exception as e:
        logging.error(f"Error getting all stops: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/stops/{stop_id}", response_model=StopDetailsModel)
async def get_stop_details(stop_id: str, service: STCPDataService = Depends(get_stcp_service)):
    """Get stop details including all routes that serve this stop."""
    try:
        stop = await service.get_stop_details(stop_id)
        if not stop:
            raise HTTPException(status_code=404, detail=f"Stop {stop_id} not found")
        return stop
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting stop details for {stop_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
