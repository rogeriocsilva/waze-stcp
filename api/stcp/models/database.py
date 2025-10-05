"""
Enhanced database models for Porto Public Transport App features
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Float, Boolean, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()

# Existing STCP models
class APICache(Base):
    """Generic table for caching API responses"""
    __tablename__ = "api_cache"

    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(String(255), index=True, nullable=False)
    endpoint_key = Column(String(255), index=True, nullable=False)
    response_data = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Route(Base):
    """Routes information"""
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(String(50), unique=True, index=True, nullable=False)
    route_short_name = Column(String(50))
    route_long_name = Column(String(255))
    agency_id = Column(String(50))
    route_type = Column(Integer)
    route_color = Column(String(10))
    route_text_color = Column(String(10))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Stop(Base):
    """Stops information"""
    __tablename__ = "stops"

    id = Column(Integer, primary_key=True, index=True)
    stop_id = Column(String(50), unique=True, index=True, nullable=False)
    stop_code = Column(String(50))
    stop_name = Column(String(255))
    stop_desc = Column(String(500))
    stop_lat = Column(Float)
    stop_lon = Column(Float)
    zone_id = Column(String(50))
    location_type = Column(Integer, default=0)
    parent_station = Column(String(50))
    wheelchair_boarding = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# Enums for new features
class ReportType(enum.Enum):
    DELAY = "delay"
    CANCELLATION = "cancellation"
    OVERCROWDING = "overcrowding"
    ACCESSIBILITY = "accessibility"
    SAFETY = "safety"
    OTHER = "other"

class ReportStatus(enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    RESOLVED = "resolved"

class AlertType(enum.Enum):
    DISRUPTION = "disruption"
    MAINTENANCE = "maintenance"
    STRIKE = "strike"
    WEATHER = "weather"
    SPECIAL_EVENT = "special_event"

class TransportMode(enum.Enum):
    BUS = "bus"
    METRO = "metro"
    TRAM = "tram"
    TRAIN = "train"
    WALKING = "walking"

class NotificationType(enum.Enum):
    DELAY_ALERT = "delay_alert"
    ROUTE_SUGGESTION = "route_suggestion"
    OVERCROWDING = "overcrowding"
    SERVICE_ALERT = "service_alert"
    GAMIFICATION = "gamification"

# Enhanced models for community features
class User(Base):
    """User accounts for community features"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(255), unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_active = Column(DateTime(timezone=True), onupdate=func.now())

    # Reputation system
    reputation_score = Column(Integer, default=0)
    total_reports = Column(Integer, default=0)
    verified_reports = Column(Integer, default=0)
    helpful_votes = Column(Integer, default=0)

    # Gamification
    total_points = Column(Integer, default=0)
    level = Column(Integer, default=1)
    badges = Column(Text)  # JSON array of earned badges

    # Preferences
    preferred_language = Column(String(5), default="pt")
    notification_settings = Column(Text)  # JSON preferences

    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)

class UserReport(Base):
    """User-generated reports (Waze-style)"""
    __tablename__ = "user_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Report details
    report_type = Column(Enum(ReportType), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)

    # Location context
    route_id = Column(String(50))
    stop_id = Column(String(50))
    vehicle_id = Column(String(50))
    latitude = Column(Float)
    longitude = Column(Float)

    # Timing
    reported_time = Column(DateTime(timezone=True), server_default=func.now())
    incident_time = Column(DateTime(timezone=True))

    # Status and verification
    status = Column(Enum(ReportStatus), default=ReportStatus.PENDING)
    verified_by = Column(Integer, ForeignKey("users.id"))
    verified_at = Column(DateTime(timezone=True))

    # Community interaction
    upvotes = Column(Integer, default=0)
    downvotes = Column(Integer, default=0)
    helpful_count = Column(Integer, default=0)

    # Resolution
    resolved_at = Column(DateTime(timezone=True))
    resolution_notes = Column(Text)

class ServiceAlert(Base):
    """Official service alerts and disruptions"""
    __tablename__ = "service_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(100), unique=True, index=True, nullable=False)

    # Alert details
    alert_type = Column(Enum(AlertType), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)

    # Affected services
    affected_routes = Column(Text)  # JSON array
    affected_stops = Column(Text)   # JSON array
    transport_modes = Column(Text)  # JSON array

    # Timing
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    start_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True))

    # Status
    is_active = Column(Boolean, default=True)
    severity = Column(String(20), default="medium")
    source = Column(String(100))

class UserFavorite(Base):
    """User's favorite routes, stops, and trips"""
    __tablename__ = "user_favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Favorite details
    favorite_type = Column(String(20), nullable=False)  # route, stop, trip
    reference_id = Column(String(100), nullable=False)
    custom_name = Column(String(100))
    notes = Column(Text)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used = Column(DateTime(timezone=True))
    usage_count = Column(Integer, default=0)

    # Notification preferences
    notify_delays = Column(Boolean, default=True)
    notify_disruptions = Column(Boolean, default=True)
    notify_alternatives = Column(Boolean, default=False)

class TripHistory(Base):
    """User's trip history for analytics"""
    __tablename__ = "trip_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Trip details
    origin_stop_id = Column(String(50))
    destination_stop_id = Column(String(50))
    origin_lat = Column(Float)
    origin_lon = Column(Float)
    destination_lat = Column(Float)
    destination_lon = Column(Float)

    # Route taken
    routes_used = Column(Text)  # JSON array
    transport_modes = Column(Text)  # JSON array

    # Timing
    planned_start = Column(DateTime(timezone=True))
    actual_start = Column(DateTime(timezone=True))
    planned_end = Column(DateTime(timezone=True))
    actual_end = Column(DateTime(timezone=True))
    planned_duration = Column(Integer)
    actual_duration = Column(Integer)

    # Experience
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    trip_purpose = Column(String(50))
    user_rating = Column(Integer)  # 1-5 stars
    delay_minutes = Column(Integer, default=0)
    overcrowding_level = Column(Integer)  # 1-5 scale

class GameBadge(Base):
    """Gamification badges"""
    __tablename__ = "game_badges"

    id = Column(Integer, primary_key=True, index=True)

    # Badge details
    badge_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    icon_url = Column(String(255))

    # Requirements
    requirement_type = Column(String(50))
    requirement_value = Column(Integer)

    # Rewards
    points_reward = Column(Integer, default=0)

    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
