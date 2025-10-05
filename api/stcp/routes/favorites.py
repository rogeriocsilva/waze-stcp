"""
User favorites and smart notifications endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from stcp.database.connection import get_db
from stcp.services.enhanced_services import FavoriteService
from stcp.models.schemas import (
    APIResponse, FavoriteCreateSchema, NotificationSettingsSchema
)
from stcp.database.crud import UserManager, AlertManager
from typing import Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/user", tags=["favorites"])

@router.post("/favorites", response_model=APIResponse)
async def add_favorite(
    favorite_data: FavoriteCreateSchema,
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Add a route, stop, or trip to user favorites."""
    try:
        favorite_service = FavoriteService(db)
        result = await favorite_service.add_favorite(user_id, favorite_data.dict())

        if not result.success:
            if "not found" in result.error.lower():
                raise HTTPException(status_code=404, detail="User not found")
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding favorite: {e}")
        raise HTTPException(status_code=500, detail="Failed to add favorite")

@router.get("/favorites", response_model=APIResponse)
async def get_user_favorites(
    user_id: str = Query(..., description="User ID"),
    favorite_type: Optional[str] = Query(None, description="Filter by type"),
    db: Session = Depends(get_db)
):
    """Get user's favorite routes, stops, and trips."""
    try:
        from stcp.database.crud import FavoriteManager, UserManager

        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        favorite_manager = FavoriteManager(db)
        favorites = favorite_manager.get_user_favorites(user.id, favorite_type)

        favorites_data = [{
            "id": fav.id,
            "favorite_type": fav.favorite_type,
            "reference_id": fav.reference_id,
            "custom_name": fav.custom_name,
            "notes": fav.notes,
            "created_at": fav.created_at,
            "last_used": fav.last_used,
            "usage_count": fav.usage_count,
            "notify_delays": fav.notify_delays,
            "notify_disruptions": fav.notify_disruptions,
            "notify_alternatives": fav.notify_alternatives
        } for fav in favorites]

        return APIResponse(success=True, data=favorites_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting favorites: {e}")
        raise HTTPException(status_code=500, detail="Failed to get favorites")

@router.delete("/favorites/{favorite_id}", response_model=APIResponse)
async def remove_favorite(
    favorite_id: int = Path(..., description="Favorite ID"),
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Remove a favorite from user's list."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        from stcp.models.database import UserFavorite
        favorite = db.query(UserFavorite).filter(
            UserFavorite.id == favorite_id,
            UserFavorite.user_id == user.id
        ).first()

        if not favorite:
            raise HTTPException(status_code=404, detail="Favorite not found")

        db.delete(favorite)
        db.commit()

        return APIResponse(
            success=True,
            data={"favorite_id": favorite_id, "removed": True}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing favorite: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove favorite")

@router.get("/notifications", response_model=APIResponse)
async def get_user_notifications(
    user_id: str = Query(..., description="User ID"),
    unread_only: bool = Query(False, description="Get only unread notifications"),
    limit: int = Query(50, ge=1, le=100, description="Number of notifications"),
    db: Session = Depends(get_db)
):
    """Get user's smart notifications."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Mock notifications for demonstration
        notifications_data = [
            {
                "id": 1,
                "notification_type": "delay_alert",
                "title": "Route 704 Delayed",
                "message": "Bus 704 is running 10 minutes late due to traffic",
                "created_at": "2025-10-05T08:30:00",
                "is_read": False,
                "priority": 2
            },
            {
                "id": 2,
                "notification_type": "route_suggestion",
                "title": "Alternative Route Available",
                "message": "Route 200 is faster to your destination today",
                "created_at": "2025-10-05T08:15:00",
                "is_read": True,
                "priority": 1
            }
        ]

        if unread_only:
            notifications_data = [n for n in notifications_data if not n["is_read"]]

        return APIResponse(success=True, data=notifications_data[:limit])

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        raise HTTPException(status_code=500, detail="Failed to get notifications")

@router.get("/notification-settings", response_model=APIResponse)
async def get_notification_settings(
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Get user's notification preferences."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        import json
        notification_settings = json.loads(user.notification_settings) if user.notification_settings else {}

        # Default settings if not set
        default_settings = {
            "delay_alerts": True,
            "route_suggestions": True,
            "overcrowding_alerts": True,
            "service_alerts": True,
            "gamification_notifications": True,
            "push_enabled": True,
            "email_enabled": False
        }

        # Merge with user settings
        settings = {**default_settings, **notification_settings}

        return APIResponse(success=True, data=settings)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting notification settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to get notification settings")

@router.patch("/notification-settings", response_model=APIResponse)
async def update_notification_settings(
    settings: NotificationSettingsSchema,
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Update user's notification preferences."""
    try:
        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        import json
        user.notification_settings = json.dumps(settings.dict())
        db.commit()

        return APIResponse(
            success=True,
            data={"settings_updated": True}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating notification settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to update notification settings")

@router.get("/alerts", response_model=APIResponse)
async def get_service_alerts(
    user_id: Optional[str] = Query(None, description="User ID for personalized alerts"),
    route_id: Optional[str] = Query(None, description="Filter by route"),
    stop_id: Optional[str] = Query(None, description="Filter by stop"),
    severity: Optional[str] = Query(None, description="Minimum severity"),
    active_only: bool = Query(True, description="Get only active alerts"),
    limit: int = Query(50, ge=1, le=100, description="Number of alerts"),
    db: Session = Depends(get_db)
):
    """Get service alerts and disruptions."""
    try:
        alert_manager = AlertManager(db)

        if active_only:
            alerts = alert_manager.get_active_alerts(route_id, stop_id)
        else:
            from stcp.models.database import ServiceAlert
            query = db.query(ServiceAlert)

            if route_id:
                query = query.filter(ServiceAlert.affected_routes.like(f'%"{route_id}"%'))
            if stop_id:
                query = query.filter(ServiceAlert.affected_stops.like(f'%"{stop_id}"%'))

            alerts = query.limit(limit).all()

        alerts_data = []
        for alert in alerts:
            import json
            affected_routes = json.loads(alert.affected_routes) if alert.affected_routes else []
            affected_stops = json.loads(alert.affected_stops) if alert.affected_stops else []

            alerts_data.append({
                "alert_id": alert.alert_id,
                "alert_type": alert.alert_type,
                "title": alert.title,
                "description": alert.description,
                "affected_routes": affected_routes,
                "affected_stops": affected_stops,
                "is_active": alert.is_active,
                "severity": alert.severity,
                "created_at": alert.created_at
            })

        return APIResponse(success=True, data=alerts_data)

    except Exception as e:
        logger.error(f"Error getting service alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get service alerts")
