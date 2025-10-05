"""
GTFS (General Transit Feed Specification) data service
Downloads and parses Porto transport data from ZIP files
"""

import aiohttp
import asyncio
import zipfile
import csv
import json
from io import StringIO, BytesIO
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import logging
import os

logger = logging.getLogger(__name__)

class GTFSService:
    """Service for downloading and parsing GTFS data"""

    def __init__(self):
        # Common GTFS data URLs for Porto (you may need to find the correct one)
        self.gtfs_urls = [
            "https://opendata.porto.digital/dataset/5275c986-592c-43f5-8f87-aabbd4e4f3a4/resource/415bf8d5-4c18-40b3-9516-9d9187185ef9/download/gtfs_stcp.zip",  # Example
        ]
        self.data_cache = {}
        self.cache_expiry = {}
        self.cache_duration = 86400  # 24 hours

    async def _download_gtfs_zip(self, url: str) -> Optional[bytes]:
        """Download GTFS ZIP file from URL"""
        try:
            timeout = aiohttp.ClientTimeout(total=60)  # 60 seconds for ZIP download

            async with aiohttp.ClientSession(timeout=timeout) as session:
                logger.info(f"Downloading GTFS data from: {url}")

                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.read()
                        logger.info(f"Successfully downloaded GTFS ZIP ({len(data)} bytes)")
                        return data
                    else:
                        logger.warning(f"HTTP {response.status} downloading GTFS from {url}")
                        return None

        except Exception as e:
            logger.error(f"Error downloading GTFS from {url}: {e}")
            return None

    def _parse_csv_from_zip(self, zip_data: bytes, filename: str) -> Optional[List[Dict]]:
        """Parse a CSV file from the GTFS ZIP"""
        try:
            with zipfile.ZipFile(BytesIO(zip_data), 'r') as zip_file:
                if filename in zip_file.namelist():
                    with zip_file.open(filename) as csv_file:
                        # Read as text
                        csv_content = csv_file.read().decode('utf-8')

                        # Parse CSV
                        reader = csv.DictReader(StringIO(csv_content))
                        data = []

                        for row in reader:
                            data.append(dict(row))

                        logger.info(f"Parsed {len(data)} records from {filename}")
                        return data
                else:
                    logger.warning(f"{filename} not found in GTFS ZIP")
                    return None

        except Exception as e:
            logger.error(f"Error parsing {filename} from GTFS ZIP: {e}")
            return None

    async def _get_cached_or_fetch_gtfs_data(self, data_type: str) -> Optional[List[Dict]]:
        """Get data from cache or fetch fresh GTFS data"""

        # Check cache
        if (data_type in self.data_cache and 
            data_type in self.cache_expiry and
            datetime.now() < self.cache_expiry[data_type]):
            logger.info(f"Using cached {data_type} data")
            return self.data_cache[data_type]

        # Download fresh data
        for url in self.gtfs_urls:
            zip_data = await self._download_gtfs_zip(url)
            if zip_data:
                break
        else:
            logger.error("Could not download GTFS data from any URL")
            # Return cached data even if expired, if available
            return self.data_cache.get(data_type, None)

        # Parse the specific file based on data type
        filename_map = {
            "routes": "routes.txt",
            "stops": "stops.txt", 
            "shapes": "shapes.txt",
            "stop_times": "stop_times.txt"
        }

        filename = filename_map.get(data_type)
        if not filename:
            logger.error(f"Unknown data type: {data_type}")
            return None

        parsed_data = self._parse_csv_from_zip(zip_data, filename)

        if parsed_data:
            # Cache the data
            self.data_cache[data_type] = parsed_data
            self.cache_expiry[data_type] = datetime.now() + timedelta(seconds=self.cache_duration)
            logger.info(f"Cached {len(parsed_data)} {data_type} records")

        return parsed_data

    async def get_all_routes(self) -> Optional[List[Dict]]:
        """Get all routes from GTFS data"""
        routes_data = await self._get_cached_or_fetch_gtfs_data("routes")

        if routes_data:
            # Transform GTFS routes to our API format
            formatted_routes = []
            for route in routes_data:
                formatted_routes.append({
                    "route_id": route.get("route_id", ""),
                    "route_short_name": route.get("route_short_name", ""),
                    "route_long_name": route.get("route_long_name", ""),
                    "route_desc": route.get("route_desc", ""),
                    "route_type": route.get("route_type", ""),
                    "route_color": route.get("route_color", ""),
                    "route_text_color": route.get("route_text_color", ""),
                    "agency_id": route.get("agency_id", "")
                })

            return formatted_routes

        return None

    async def get_all_stops(self) -> Optional[List[Dict]]:
        """Get all stops from GTFS data"""
        stops_data = await self._get_cached_or_fetch_gtfs_data("stops")

        if stops_data:
            # Transform GTFS stops to our API format
            formatted_stops = []
            for stop in stops_data:
                formatted_stops.append({
                    "stop_id": stop.get("stop_id", ""),
                    "stop_code": stop.get("stop_code", ""),
                    "stop_name": stop.get("stop_name", ""),
                    "stop_desc": stop.get("stop_desc", ""),
                    "stop_lat": float(stop.get("stop_lat", 0)) if stop.get("stop_lat") else None,
                    "stop_lon": float(stop.get("stop_lon", 0)) if stop.get("stop_lon") else None,
                    "zone_id": stop.get("zone_id", ""),
                    "stop_url": stop.get("stop_url", ""),
                    "location_type": stop.get("location_type", ""),
                    "parent_station": stop.get("parent_station", ""),
                    "wheelchair_boarding": stop.get("wheelchair_boarding", "")
                })

            return formatted_stops

        return None

# Global GTFS service instance  
gtfs_service = GTFSService()
