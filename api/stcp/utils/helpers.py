"""
Utility functions for Porto Public Transport API
"""

import re
from datetime import datetime, date
from typing import Optional, Dict, Any
import logging
import math

logger = logging.getLogger(__name__)

def validate_route_id(route_id: str) -> bool:
    """Validate STCP route ID format"""
    if not route_id or len(route_id) > 20:
        return False

    # Basic validation - route IDs can be numeric or alphanumeric
    # Examples: "704", "200", "M200", "ZF"
    pattern = r'^[A-Za-z0-9]+$'
    return bool(re.match(pattern, route_id))

def validate_stop_id(stop_id: str) -> bool:
    """Validate STCP stop ID format"""
    if not stop_id or len(stop_id) > 20:
        return False

    # Stop IDs are typically alphanumeric with possible underscores or hyphens
    # Examples: "CMS5", "BOA1", "STOP_123"
    pattern = r'^[A-Za-z0-9_-]+$'
    return bool(re.match(pattern, stop_id))

def validate_direction_id(direction_id: int) -> bool:
    """Validate direction ID (should be 0 or 1)"""
    return direction_id in [0, 1]

def validate_date_format(date_str: str) -> bool:
    """Validate date format (YYYY-MM-DD)"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False

def format_date_for_api(date_input: Optional[str] = None) -> str:
    """Format date for API usage, defaulting to today if None"""
    if date_input:
        if validate_date_format(date_input):
            return date_input
        else:
            logger.warning(f"Invalid date format: {date_input}, using today")

    return date.today().strftime('%Y-%m-%d')

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two coordinates using Haversine formula"""
    R = 6371  # Earth radius in kilometers

    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = (math.sin(dlat/2)**2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    return R * c

def format_distance(distance_km: float) -> str:
    """Format distance for display"""
    if distance_km < 1:
        return f"{int(distance_km * 1000)}m"
    else:
        return f"{distance_km:.1f}km"

def format_duration(duration_minutes: int) -> str:
    """Format duration for display"""
    if duration_minutes < 60:
        return f"{duration_minutes}min"
    else:
        hours = duration_minutes // 60
        minutes = duration_minutes % 60
        if minutes == 0:
            return f"{hours}h"
        else:
            return f"{hours}h {minutes}min"

def is_peak_hour(time_obj: datetime) -> bool:
    """Check if given time is during peak hours"""
    hour = time_obj.hour
    weekday = time_obj.weekday()  # 0 = Monday, 6 = Sunday

    # Peak hours: 7-9 AM and 5-7 PM on weekdays
    if weekday < 5:  # Monday to Friday
        morning_peak = 7 <= hour <= 9
        evening_peak = 17 <= hour <= 19
        return morning_peak or evening_peak

    return False

def get_current_timestamp() -> str:
    """Get current timestamp in ISO format"""
    return datetime.now().isoformat()

def clean_response_data(data: Any) -> Any:
    """Clean and normalize response data"""
    if isinstance(data, dict):
        # Remove null values and normalize
        cleaned = {}
        for key, value in data.items():
            if value is not None:
                cleaned[key] = clean_response_data(value)
        return cleaned
    elif isinstance(data, list):
        return [clean_response_data(item) for item in data]
    else:
        return data
