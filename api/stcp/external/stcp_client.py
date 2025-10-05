"""
External client for STCP official API with GTFS data integration
Fixed: Uses Porto Digital GTFS data for routes and stops instead of non-existent API endpoints
"""

import aiohttp
import asyncio
from typing import List, Optional, Dict, Any
from stcp.core.config import settings
from stcp.services.gtfs_service import gtfs_service
import logging

logger = logging.getLogger(__name__)

class STCPClient:
    """Client for interacting with official STCP API and GTFS data"""

    def __init__(self):
        self.base_url = settings.STCP_API_BASE
        self.timeout = settings.REQUEST_TIMEOUT

    async def _make_request(self, endpoint: str) -> Optional[Dict[Any, Any]]:
        """Make HTTP request to STCP API (for endpoints that actually exist)"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = {
            'User-Agent': 'Porto-Transport-API/2.0',
            'Accept': 'application/json'
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                logger.info(f"Requesting STCP API: {url}")
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"✅ Successfully fetched data from {endpoint}")
                        return data
                    else:
                        logger.warning(f"⚠️  HTTP {response.status} for {url}")
                        return None

        except asyncio.TimeoutError:
            logger.error(f"⏱️  Timeout fetching {url}")
            return None
        except aiohttp.ClientError as e:
            logger.error(f"🌐 Client error fetching {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error fetching {url}: {e}")
            return None

    # System-wide endpoints - USE GTFS DATA (these API endpoints don't exist)
    async def get_all_routes(self) -> Optional[List[Any]]:
        """Get all available routes from official Porto Digital GTFS data"""
        logger.info("📊 Fetching all routes from Porto Digital GTFS data")

        try:
            routes_data = await gtfs_service.get_all_routes()

            if routes_data:
                return routes_data
            else:
                logger.warning("⚠️  No routes data available from GTFS")
                return None

        except Exception as e:
            logger.error(f"❌ Error getting routes from GTFS: {e}")
            return None
        
    async def get_route_info(self, route_id: str) -> Optional[Dict[Any, Any]]:
        """Get route information from official Porto Digital GTFS data"""
        logger.info(f"🚌 Fetching info for route {route_id} from Porto Digital GTFS data")

        try:
            routes_data = await gtfs_service.get_all_routes()
            if routes_data:
                for route in routes_data:
                    if route.get("route_id") == route_id:
                        return route
                logger.warning(f"⚠️  Route ID {route_id} not found in GTFS data")
                return None
            else:
                logger.warning("⚠️  No routes data available from GTFS")
                return None

        except Exception as e:
            logger.error(f"❌ Error getting route info from GTFS: {e}")
            return None

    async def get_all_stops(self) -> Optional[List[Any]]:
        """Get all available stops from official Porto Digital GTFS data"""
        logger.info("🚏 Fetching all stops from Porto Digital GTFS data")

        try:
            stops_data = await gtfs_service.get_all_stops()
            if stops_data:
                return stops_data
            else:
                logger.warning("⚠️  No stops data available from GTFS")
                return None

        except Exception as e:
            logger.error(f"❌ Error getting stops from GTFS: {e}")
            return None
        
    async def get_stop_info(self, stop_id: str) -> Optional[Dict[Any, Any]]:
        """Get stop information from official Porto Digital GTFS data"""
        logger.info(f"🚏 Fetching info for stop {stop_id} from Porto Digital GTFS data")

        try:
            stops_data = await gtfs_service.get_all_stops()
            if stops_data:
                for stop in stops_data:
                    if stop.get("stop_id") == stop_id:
                        return stop
                logger.warning(f"⚠️  Stop ID {stop_id} not found in GTFS data")
                return None
            else:
                logger.warning("⚠️  No stops data available from GTFS")
                return None

        except Exception as e:
            logger.error(f"❌ Error getting stop info from GTFS: {e}")
            return None

    # Route endpoints - USE REAL STCP API (these endpoints actually exist)
    async def get_route_stops_direction(self, route_id: str, direction_id: int) -> Optional[Dict[Any, Any]]:
        """Get stops for a route and direction from real STCP API"""
        endpoint = f"route/{route_id}/stops/direction?direction_id={direction_id}"
        return await self._make_request(endpoint)

    async def get_route_services(self, route_id: str, date: str) -> Optional[Dict[Any, Any]]:
        """Get services for a route and date from real STCP API"""
        endpoint = f"route/{route_id}/services?date={date}"
        return await self._make_request(endpoint)

    async def get_route_schedule(self, route_id: str, service_id: str, direction_id: int) -> Optional[Dict[Any, Any]]:
        """Get schedule for a route, service, and direction from real STCP API"""
        endpoint = f"route/{route_id}/schedule?service_id={service_id}&direction_id={direction_id}"
        return await self._make_request(endpoint)

    async def get_route_shape(self, route_id: str, direction_id: int) -> Optional[Dict[Any, Any]]:
        """Get shape for a route and direction from real STCP API"""
        endpoint = f"route/{route_id}/shape?direction_id={direction_id}"
        return await self._make_request(endpoint)

    # Stop endpoints - USE REAL STCP API (these endpoints actually exist)
    async def get_stop_info(self, stop_id: str) -> Optional[Dict[Any, Any]]:
        """Get stop information from real STCP API"""
        endpoint = f"stops/{stop_id}"
        return await self._make_request(endpoint)

    async def get_stop_realtime(self, stop_id: str) -> Optional[Dict[Any, Any]]:
        """Get real-time information for a stop from real STCP API"""
        endpoint = f"stops/{stop_id}/realtime"
        return await self._make_request(endpoint)

    async def get_stop_routes(self, stop_id: str) -> Optional[Dict[Any, Any]]:
        """Get routes serving a stop from real STCP API"""
        endpoint = f"stops/{stop_id}/routes"
        return await self._make_request(endpoint)

    async def get_stop_services(self, stop_id: str, date: str) -> Optional[Dict[Any, Any]]:
        """Get services for a stop and date from real STCP API"""
        endpoint = f"stops/{stop_id}/services?date={date}"
        return await self._make_request(endpoint)

# Global client instance
stcp_client = STCPClient()
