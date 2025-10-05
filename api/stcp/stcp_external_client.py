import aiohttp
import asyncio
import zipfile
import io
import csv
import logging
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException

from stcp.models import InternalDirectionStopModel, InternalRouteDirectionModel, StopModel
from stcp.config import Config

# API Client Manager
class STCPExternalClient:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(limit=Config.CONCURRENT_REQUESTS)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def fetch_json(self, url: str) -> Optional[Dict[str, Any]]:
        """Fetch JSON with proper error handling."""
        if not self.session:
            raise RuntimeError("Session not initialized")
            
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 404:
                    logging.debug(f"Resource not found: {url}")
                    return None
                else:
                    logging.warning(f"HTTP {response.status} for {url}")
                    return None
        except asyncio.TimeoutError:
            logging.warning(f"Timeout fetching {url}")
            return None
        except Exception as e:
            logging.error(f"Error fetching {url}: {e}")
            return None

    async def fetch_gtfs_data(self) -> Tuple[List[Dict], List[Dict]]:
        """Download and parse GTFS ZIP file."""
        if not self.session:
            raise RuntimeError("Session not initialized")
            
        async with self.session.get(Config.GTFS_STCP_URL) as response:
            if response.status != 200:
                raise HTTPException(
                    status_code=500, 
                    detail=f"Failed to fetch GTFS data (status {response.status})"
                )
            content = await response.read()

        routes, stops = [], []
        with zipfile.ZipFile(io.BytesIO(content)) as zip_file:
            # Parse routes
            with zip_file.open("routes.txt") as f:
                routes = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")))
            
            # Parse stops
            with zip_file.open("stops.txt") as f:
                stops = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")))

        logging.info(f"Parsed {len(routes)} routes and {len(stops)} stops from GTFS")
        return routes, stops

    async def fetch_route_direction_with_retry(self, route_id: str, direction_id: int, max_retries: int = 3) -> Optional[InternalRouteDirectionModel]:
        """Fetch route direction with validation and retry logic."""
        url = Config.ROUTE_DETAILS_URL.format(route_id=route_id, direction_id=direction_id)
        
        for attempt in range(max_retries):
            try:
                data = await self.fetch_json(url)
                
                if not data:
                    if attempt < max_retries - 1:
                        logging.debug(f"Attempt {attempt + 1} failed for {url}, retrying...")
                        await asyncio.sleep(1 * (attempt + 1))  # Progressive backoff
                        continue
                    else:
                        logging.debug(f"No data available for route {route_id} direction {direction_id} after {max_retries} attempts")
                        return None
                        
                # Parse stops with better error handling
                stops = []
                if "stops" in data and isinstance(data["stops"], list):
                    for i, stop_data in enumerate(data["stops"]):
                        try:
                            stop_id = stop_data.get("stop_id")
                            if not stop_id:
                                logging.warning(f"Stop at position {i} missing stop_id for route {route_id} direction {direction_id}")
                                continue
                                
                            stops.append(InternalDirectionStopModel(
                                stop_id=stop_id,
                                stop_sequence=stop_data.get("stop_sequence", i + 1),  # Fallback to position + 1
                                description=stop_data.get("description")
                            ))
                        except Exception as e:
                            logging.warning(f"Error parsing stop at position {i} for route {route_id}: {e}")
                            continue
                
                direction_model = InternalRouteDirectionModel(
                    direction_id=direction_id,
                    direction_url=data.get("direction_url"),
                    has_selected_stops=bool(data.get("has_selected_stops", False)),
                    stops=stops
                )
                
                logging.debug(f"Successfully parsed direction {direction_id} for route {route_id} with {len(stops)} stops")
                return direction_model
                
            except Exception as e:
                if attempt < max_retries - 1:
                    logging.warning(f"Attempt {attempt + 1} failed for route {route_id} direction {direction_id}: {e}, retrying...")
                    await asyncio.sleep(1 * (attempt + 1))  # Progressive backoff
                    continue
                else:
                    logging.error(f"Error parsing direction data for route {route_id} direction {direction_id} after {max_retries} attempts: {e}")
                    return None
        
        return None

    async def fetch_stop_details_with_retry(self, stop_id: str) -> Optional[StopModel]:
        """Fetch stop details with validation."""
        url = Config.STOP_DETAILS_URL.format(stop_id=stop_id)
        data = await self.fetch_json(url)
        
        if not data:
            return None
            
        try:
            return StopModel(**data)
        except Exception as e:
            logging.error(f"Error parsing stop data for {stop_id}: {e}")
            return None

