from fastapi import Request
from typing import List, Dict
from app_cache import Meta

from fastapi import APIRouter

from stcp.utils import load_stcp_gtfs

meta = Meta()

router = APIRouter(
    prefix="/stcp",
    tags=["stcp"],
    responses={404: {"description": "Not found"}},
)


@router.get("/stops", summary="Get all STCP stops (static)")
async def get_stcp_stops(request: Request) -> List[Dict]:
    if await meta.get_stcp_stops() is None:
        await load_stcp_gtfs()
    return await meta.get_stcp_stops()


@router.get("/routes", summary="Get all STCP routes (static)")
async def get_stcp_routes(request: Request) -> List[Dict]:
    if await meta.get_stcp_routes() is None:
        await load_stcp_gtfs()
    return await meta.get_stcp_routes()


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
