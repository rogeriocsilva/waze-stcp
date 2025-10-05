from typing import Optional, List
from pydantic import BaseModel, Field, validator
from datetime import datetime


# Pydantic Models for API Responses
class StopModel(BaseModel):
    stop_id: str = Field(..., min_length=1)
    stop_code: Optional[str] = None
    stop_name: Optional[str] = None
    stop_lat: Optional[float] = Field(None, ge=-90, le=90)
    stop_lon: Optional[float] = Field(None, ge=-180, le=180)
    zone_id: Optional[str] = None
    stop_url: Optional[str] = None
    stop_desc: Optional[str] = None
    location_type: Optional[str] = None
    parent_station: Optional[str] = None
    wheelchair_boarding: Optional[str] = None
    platform_code: Optional[str] = None
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)

    @validator('stop_lat', 'stop_lon', pre=True)
    def parse_coordinates(cls, v):
        if v is None or v == '':
            return None
        try:
            return float(v)
        except (ValueError, TypeError):
            return None


class RouteModel(BaseModel):
    route_id: str = Field(..., min_length=1)
    route_short_name: Optional[str] = None
    route_long_name: Optional[str] = None
    route_desc: Optional[str] = None
    route_type: Optional[str] = None
    route_url: Optional[str] = None
    route_color: Optional[str] = None
    route_text_color: Optional[str] = None
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)


class DirectionStopModel(BaseModel):
    stop_id: str
    stop_code: Optional[str] = None
    stop_name: Optional[str] = None
    stop_lat: Optional[float] = None
    stop_lon: Optional[float] = None
    stop_sequence: Optional[int] = None
    description: Optional[str] = None
    wheelchair_boarding: Optional[str] = None
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)



class RouteDirectionModel(BaseModel):
    direction_id: int = Field(..., ge=0, le=1)
    direction_url: Optional[str] = None
    has_selected_stops: bool = False
    stops: List[DirectionStopModel] = Field(default_factory=list)
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)


class RouteDetailsModel(BaseModel):
    route_id: str
    route_short_name: Optional[str] = None
    route_long_name: Optional[str] = None
    route_desc: Optional[str] = None
    route_type: Optional[str] = None
    route_url: Optional[str] = None
    route_color: Optional[str] = None
    route_text_color: Optional[str] = None
    directions: List[RouteDirectionModel] = Field(default_factory=list)
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)


class StopRouteModel(BaseModel):
    route_id: str
    route_short_name: Optional[str] = None
    route_long_name: Optional[str] = None
    direction_id: int
    stop_sequence: Optional[int] = None
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)


class StopDetailsModel(BaseModel):
    stop_id: str
    stop_code: Optional[str] = None
    stop_name: Optional[str] = None
    stop_lat: Optional[float] = None
    stop_lon: Optional[float] = None
    zone_id: Optional[str] = None
    stop_url: Optional[str] = None
    stop_desc: Optional[str] = None
    location_type: Optional[str] = None
    parent_station: Optional[str] = None
    wheelchair_boarding: Optional[str] = None
    platform_code: Optional[str] = None
    routes: List[StopRouteModel] = Field(default_factory=list)
    last_updated: Optional[datetime] = Field(default_factory=datetime.utcnow)




# Internal model for data loading (separate from API models)
class InternalDirectionStopModel(BaseModel):
    stop_id: str
    stop_sequence: Optional[int] = None
    description: Optional[str] = None


class InternalRouteDirectionModel(BaseModel):
    direction_id: int = Field(..., ge=0, le=1)
    direction_url: Optional[str] = None
    has_selected_stops: bool = False
    stops: List[InternalDirectionStopModel] = Field(default_factory=list)
