import asyncio
import logging
from typing import Optional, List, Dict, Any
from fastapi import HTTPException

from stcp.config import Config
from stcp.database_manager import DatabaseManager
from stcp.models import RouteDetailsModel, RouteModel, StopDetailsModel, StopModel
from stcp.stcp_external_client import STCPExternalClient


# Main Service Class
class STCPDataService:
    def __init__(self):
        self.db = DatabaseManager()

    async def initialize(self):
        """Initialize the service."""
        await self.db.init_db()

    async def load_gtfs_data(self, force_refresh: bool = False):
        """Load STCP GTFS data with smart caching and better logging."""
        logging.info("Loading STCP GTFS data...")
        
        if force_refresh:
            await self.db.clear_all_data()

        async with STCPExternalClient() as client:
            # Download and parse GTFS
            raw_routes, raw_stops = await client.fetch_gtfs_data()
            
            # Convert to Pydantic models for validation
            routes = []
            stops = []
            
            for route_data in raw_routes:
                try:
                    routes.append(RouteModel(**route_data))
                except Exception as e:
                    logging.warning(f"Skipping invalid route data: {e}")
            
            for stop_data in raw_stops:
                try:
                    stops.append(StopModel(**stop_data))
                except Exception as e:
                    logging.warning(f"Skipping invalid stop data: {e}")

            logging.info(f"Successfully parsed {len(routes)} routes and {len(stops)} stops")

            # Bulk insert base data
            await self.db.bulk_insert_routes(routes)
            await self.db.bulk_insert_stops(stops)

            # Fetch missing route directions
            await self._fetch_missing_directions(client)
            
            # Update stale stop details (limit to avoid overwhelming API)
            await self._update_stale_stops(client)

            # Log final statistics
            stats = await self.db.get_route_direction_stats()
            logging.info(f"Data loading completed. Direction stats: {stats}")

    async def _fetch_missing_directions(self, client: STCPExternalClient):
        """Fetch missing or stale route directions with better error handling."""
        missing = await self.db.get_missing_route_directions()
        if not missing:
            logging.info("All route directions are up to date")
            return

        logging.info(f"Fetching {len(missing)} missing route directions")
        
        # Group by route_id for better logging
        routes_to_update = {}
        for route_id, direction_id in missing:
            if route_id not in routes_to_update:
                routes_to_update[route_id] = []
            routes_to_update[route_id].append(direction_id)
        
        logging.info(f"Updating directions for {len(routes_to_update)} routes")
        
        semaphore = asyncio.Semaphore(Config.CONCURRENT_REQUESTS)
        successful_fetches = 0
        failed_fetches = 0
        
        async def fetch_direction(route_id: str, direction_id: int):
            nonlocal successful_fetches, failed_fetches
            async with semaphore:
                try:
                    direction = await client.fetch_route_direction_with_retry(route_id, direction_id)
                    if direction:
                        await self.db.save_route_direction(route_id, direction)
                        successful_fetches += 1
                        logging.debug(f"✓ Fetched direction {direction_id} for route {route_id}")
                    else:
                        failed_fetches += 1
                        logging.debug(f"✗ No data for direction {direction_id} of route {route_id}")
                except Exception as e:
                    failed_fetches += 1
                    logging.error(f"Error fetching direction {direction_id} for route {route_id}: {e}")

        tasks = [fetch_direction(route_id, direction_id) for route_id, direction_id in missing]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logging.info(f"Direction fetch completed: {successful_fetches} successful, {failed_fetches} failed")

    async def _update_stale_stops(self, client: STCPExternalClient):
        """Update stops with stale API data and fetch placeholder stops."""
        # Get both stale stops and placeholder stops
        stale_stops = await self.db.get_stale_stops()
        placeholder_stops = await self.db.get_placeholder_stops()
        
        # Combine and deduplicate
        all_stops_to_update = list(set(stale_stops) | set(placeholder_stops))
        
        if not all_stops_to_update:
            logging.info("All stop details are up to date")
            return

        # Limit the number of stop updates per run to avoid overwhelming the API
        # Prioritize placeholder stops (they have no real data)
        placeholder_stops_list = [s for s in all_stops_to_update if s in placeholder_stops]
        stale_stops_list = [s for s in all_stops_to_update if s in stale_stops and s not in placeholder_stops]
        
        # Take up to 50 placeholders and fill remainder with stale stops
        stops_to_update = placeholder_stops_list[:50] + stale_stops_list[:max(0, 100 - len(placeholder_stops_list[:50]))]
        
        if placeholder_stops_list:
            logging.info(f"Updating {len(placeholder_stops_list)} placeholder stops and {len(stale_stops_list)} stale stops (processing {len(stops_to_update)} total)")
        else:
            logging.info(f"Updating {len(stops_to_update)} stale stops")
        
        semaphore = asyncio.Semaphore(Config.CONCURRENT_REQUESTS)
        successful_updates = 0
        failed_updates = 0
        
        async def update_stop(stop_id: str):
            nonlocal successful_updates, failed_updates
            async with semaphore:
                try:
                    stop = await client.fetch_stop_details_with_retry(stop_id)
                    if stop:
                        await self.db.update_stop_details(stop)
                        successful_updates += 1
                        logging.debug(f"✓ Updated stop {stop_id}")
                    else:
                        failed_updates += 1
                        logging.debug(f"✗ No API data for stop {stop_id}")
                except Exception as e:
                    failed_updates += 1
                    logging.error(f"Error updating stop {stop_id}: {e}")

        tasks = [update_stop(stop_id) for stop_id in stops_to_update]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logging.info(f"Stop updates completed: {successful_updates} successful, {failed_updates} failed")

    async def refresh_data(self):
        """Force refresh all STCP data."""
        logging.info("Force refreshing STCP data...")
        await self.load_gtfs_data(force_refresh=True)

    # API endpoint methods
    async def get_all_routes(self) -> List[RouteModel]:
        """Get all routes."""
        return await self.db.get_all_routes()

    async def get_route_details(self, route_id: str) -> Optional[RouteDetailsModel]:
        """Get route details with directions and ordered stops."""
        return await self.db.get_route_details(route_id)

    async def get_all_stops(self) -> List[StopModel]:
        """Get all stops."""
        return await self.db.get_all_stops()

    async def get_stop_details(self, stop_id: str) -> Optional[StopDetailsModel]:
        """Get stop details with routes that serve this stop."""
        return await self.db.get_stop_details(stop_id)

    async def get_route_direction_stats(self) -> Dict[str, Any]:
        """Get statistics about route directions for debugging."""
        return await self.db.get_route_direction_stats()

    async def cleanup_placeholder_stops(self):
        """Remove placeholder stops that have no route associations."""
        return await self.db.cleanup_placeholder_stops()
# Global service instance
stcp_service = STCPDataService()


# Dependency to get service
async def get_stcp_service() -> STCPDataService:
    """Dependency to get STCP service instance."""
    return stcp_service

async def initialize_stcp_service():
    """Load STCP GTFS data on startup."""
    await stcp_service.initialize()
    await stcp_service.load_gtfs_data()
    
    try:
        deleted_count = await stcp_service.cleanup_placeholder_stops()
        return {"message": f"Cleaned up {deleted_count} placeholder stops"}
    except Exception as e:
        logging.error(f"Error cleaning up placeholders: {e}")
        raise HTTPException(status_code=500, detail="Failed to cleanup placeholders")

    
