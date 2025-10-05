from fastapi import Request, APIRouter,HTTPException
from typing import List, Dict

from stcp.utils import db_get_all_stops, db_get_all_routes, db_get_stop, db_get_route, db_get_stops_for_route_and_direction

router = APIRouter(
    prefix="/stcp",
    tags=["stcp"],
    responses={404: {"description": "Not found"}},
)


@router.get("/stops", summary="Get all STCP stops (static)")
async def get_stcp_stops(request: Request) -> List[Dict]:
    return await db_get_all_stops()

@router.get("/stops/{stop_id}", summary="Get STCP stop details by stop ID")
async def get_stcp_stop(stop_id: str) -> Dict:
    stop = await db_get_stop(stop_id)
    if not stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    return stop


@router.get("/routes", summary="Get all STCP routes (static)")
async def get_stcp_routes(request: Request) -> List[Dict]:
    return await db_get_all_routes()

@router.get("/routes/{route_id}", summary="Get STCP route details by route ID")
async def get_stcp_route(route_id: str) -> Dict:
    route = await db_get_route(route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route

@router.get("/routes/{route_id}/stops", summary="Get stops for a specific route")
async def get_stcp_route_stops(route_id: str, direction_id: int = 0) -> List[Dict]:
    # Fetch stops for the given route_id from the database
    stops = await db_get_stops_for_route_and_direction(route_id, direction_id)
    if not stops:
        raise HTTPException(status_code=404, detail="No stops found for this route")
    return stops


@router.get("/routes/{route_id}/directions/{direction_id}", summary="Get stops for a specific route and direction")
async def get_stcp_route_direction_stops(route_id: str, direction_id: int) -> List[Dict]:
    # Fetch stops for the given route_id and direction_id from the database
    stops = await db_get_stops_for_route_and_direction(route_id, direction_id)
    if not stops:
        raise HTTPException(status_code=404, detail="No stops found for this route and direction")
    return stops



# @router.get("/vehicles", summary="Get real-time STCP vehicle positions")
# async def get_stcp_vehicles():
#     # Example: fetch real-time JSON data; adapt to actual format
#     async with aiohttp.ClientSession() as session:
#         resp = await session.get(REALTIME_VEHICLES_STCP)
#         if resp.status != 200:
#             raise HTTPException(
#                 status_code=502, detail="Failed to fetch real-time data"
#             )
#         data = await resp.json()
#     return data
