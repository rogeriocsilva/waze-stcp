"""
Enhanced Pydantic schemas for Porto Public Transport App features
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime
from enum import Enum

# Enums
class ReportType(str, Enum):
    DELAY = "delay"
    CANCELLATION = "cancellation"
    OVERCROWDING = "overcrowding"
    ACCESSIBILITY = "accessibility"
    SAFETY = "safety"
    OTHER = "other"

class ReportStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    RESOLVED = "resolved"

class AlertType(str, Enum):
    DISRUPTION = "disruption"
    MAINTENANCE = "maintenance"
    STRIKE = "strike"
    WEATHER = "weather"
    SPECIAL_EVENT = "special_event"

class TransportMode(str, Enum):
    BUS = "bus"
    METRO = "metro"
    TRAM = "tram"
    TRAIN = "train"
    WALKING = "walking"

class NotificationType(str, Enum):
    DELAY_ALERT = "delay_alert"
    ROUTE_SUGGESTION = "route_suggestion"
    OVERCROWDING = "overcrowding"
    SERVICE_ALERT = "service_alert"
    GAMIFICATION = "gamification"

# Base response schema
class APIResponse(BaseModel):
    """Enhanced API response format"""
    success: bool = True
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    cached: bool = False
    last_updated: Optional[datetime] = None

# User management schemas
class UserCreateSchema(BaseModel):
    """Create new user"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    preferred_language: Optional[str] = "pt"

class UserSchema(BaseModel):
    """User information"""
    user_id: str
    username: str
    email: str
    reputation_score: int
    total_reports: int
    verified_reports: int
    helpful_votes: int
    total_points: int
    level: int
    badges: List[str] = []
    is_verified: bool
    created_at: datetime
    last_active: Optional[datetime] = None

class UserUpdateSchema(BaseModel):
    """Update user information"""
    username: Optional[str] = None
    preferred_language: Optional[str] = None
    notification_settings: Optional[Dict[str, Any]] = None

# Community reporting schemas
class ReportCreateSchema(BaseModel):
    """Create new user report"""
    report_type: ReportType
    title: str = Field(..., min_length=10, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    route_id: Optional[str] = None
    stop_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    incident_time: Optional[datetime] = None

class ReportSchema(BaseModel):
    """User report information"""
    id: int
    user_id: int
    report_type: ReportType
    title: str
    description: Optional[str] = None
    route_id: Optional[str] = None
    stop_id: Optional[str] = None
    vehicle_id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    reported_time: datetime
    incident_time: Optional[datetime] = None
    status: ReportStatus
    upvotes: int
    downvotes: int
    helpful_count: int
    username: Optional[str] = None  # From relationship

class ReportVoteSchema(BaseModel):
    """Vote on a report"""
    vote_type: str = Field(..., pattern="^(upvote|downvote|helpful)$")

# Favorites schemas
class FavoriteCreateSchema(BaseModel):
    """Create favorite"""
    favorite_type: str = Field(..., pattern="^(route|stop|trip)$")
    reference_id: str = Field(..., min_length=1, max_length=100)
    custom_name: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=500)
    notify_delays: bool = True
    notify_disruptions: bool = True
    notify_alternatives: bool = False

class FavoriteSchema(BaseModel):
    """Favorite information"""
    id: int
    favorite_type: str
    reference_id: str
    custom_name: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    last_used: Optional[datetime] = None
    usage_count: int
    notify_delays: bool
    notify_disruptions: bool
    notify_alternatives: bool

# Route planning schemas
class RoutePlanningRequestSchema(BaseModel):
    """Multimodal route planning request"""
    origin_lat: float = Field(..., ge=-90, le=90)
    origin_lon: float = Field(..., ge=-180, le=180)
    destination_lat: float = Field(..., ge=-90, le=90)
    destination_lon: float = Field(..., ge=-180, le=180)
    departure_time: Optional[datetime] = None
    arrival_time: Optional[datetime] = None
    transport_modes: Optional[List[TransportMode]] = None
    max_walking_distance: Optional[int] = Field(1000, ge=100, le=5000)  # meters
    wheelchair_accessible: Optional[bool] = False
    max_transfers: Optional[int] = Field(3, ge=0, le=10)

class RouteOptionSchema(BaseModel):
    """Single route option"""
    total_duration: int  # minutes
    walking_duration: int  # minutes
    waiting_time: int  # minutes
    transfers: int
    total_distance: float  # km
    reliability_score: float  # 0-1
    estimated_cost: Optional[float] = None
    segments: List[Dict[str, Any]]  # Route segments
    accessibility_friendly: bool

class RoutePlanningResponseSchema(BaseModel):
    """Route planning response"""
    origin: Dict[str, float]  # lat, lon
    destination: Dict[str, float]  # lat, lon
    departure_time: datetime
    routes: List[RouteOptionSchema]
    generated_at: datetime

# Comments and feedback schemas
class CommentCreateSchema(BaseModel):
    """Create comment"""
    route_id: Optional[str] = None
    stop_id: Optional[str] = None
    comment: str = Field(..., min_length=10, max_length=1000)
    rating: Optional[int] = Field(None, ge=1, le=5)
    categories: Optional[List[str]] = []

class CommentSchema(BaseModel):
    """Comment information"""
    id: int
    route_id: Optional[str] = None
    stop_id: Optional[str] = None
    comment: str
    rating: Optional[int] = None
    categories: List[str]
    helpful_votes: int
    total_votes: int
    created_at: datetime
    username: Optional[str] = None

# Notification schemas
class NotificationSchema(BaseModel):
    """Notification information"""
    id: int
    notification_type: NotificationType
    title: str
    message: str
    context_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    scheduled_for: Optional[datetime] = None
    is_read: bool
    priority: int

class NotificationSettingsSchema(BaseModel):
    """User notification settings"""
    delay_alerts: bool = True
    route_suggestions: bool = True
    overcrowding_alerts: bool = True
    service_alerts: bool = True
    gamification_notifications: bool = True
    push_enabled: bool = True
    email_enabled: bool = False

# Gamification schemas
class BadgeSchema(BaseModel):
    """Badge information"""
    badge_id: str
    name: str
    description: str
    icon_url: Optional[str] = None
    points_reward: int
    requirement_type: str
    requirement_value: int
    earned_at: Optional[datetime] = None  # If user has earned it

class LeaderboardEntrySchema(BaseModel):
    """Leaderboard entry"""
    username: str
    total_points: int
    level: int
    reputation_score: int
    total_reports: int
    verified_reports: int
    rank: int
