"""
Community reporting and user-generated content endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from stcp.database.connection import get_db
from stcp.services.enhanced_services import CommunityService
from stcp.models.schemas import (
    APIResponse, UserCreateSchema, ReportCreateSchema, ReportVoteSchema, CommentCreateSchema
)
from typing import Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/community", tags=["community"])

@router.post("/users", response_model=APIResponse)
async def create_user_account(
    user_data: UserCreateSchema,
    db: Session = Depends(get_db)
):
    """Create a new user account for community features."""
    try:
        community_service = CommunityService(db)
        result = community_service.create_user(user_data.dict())

        if not result.success:
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user account: {e}")
        raise HTTPException(status_code=500, detail="Failed to create user account")

@router.get("/users/{user_id}", response_model=APIResponse)
async def get_user_profile(
    user_id: str = Path(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Get user profile information including reputation, points, and badges."""
    try:
        community_service = CommunityService(db)
        result = community_service.get_user_profile(user_id)

        if not result.success:
            if "not found" in result.error.lower():
                raise HTTPException(status_code=404, detail="User not found")
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user profile")

@router.post("/reports", response_model=APIResponse)
async def create_user_report(
    report_data: ReportCreateSchema,
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Create a new community report (Waze-style)."""
    try:
        community_service = CommunityService(db)
        result = await community_service.create_report(user_id, report_data.dict())

        if not result.success:
            if "not found" in result.error.lower():
                raise HTTPException(status_code=404, detail="User not found")
            raise HTTPException(status_code=400, detail=result.error)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating report: {e}")
        raise HTTPException(status_code=500, detail="Failed to create report")

@router.get("/reports", response_model=APIResponse)
async def get_community_reports(
    report_type: Optional[str] = Query(None, description="Filter by report type"),
    route_id: Optional[str] = Query(None, description="Filter by route"),
    stop_id: Optional[str] = Query(None, description="Filter by stop"),
    status: Optional[str] = Query(None, description="Filter by status"),
    hours_ago: Optional[int] = Query(24, description="Get reports from last N hours"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of reports"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: Session = Depends(get_db)
):
    """Get community reports with optional filters."""
    try:
        from datetime import datetime, timedelta
        from stcp.database.crud import ReportManager

        filters = {}
        if report_type:
            filters['report_type'] = report_type
        if route_id:
            filters['route_id'] = route_id
        if stop_id:
            filters['stop_id'] = stop_id
        if status:
            filters['status'] = status
        if hours_ago:
            filters['since'] = datetime.now() - timedelta(hours=hours_ago)

        report_manager = ReportManager(db)
        reports = report_manager.get_reports(filters, limit, offset)

        reports_data = []
        for report in reports:
            reports_data.append({
                "id": report.id,
                "report_type": report.report_type,
                "title": report.title,
                "description": report.description,
                "route_id": report.route_id,
                "stop_id": report.stop_id,
                "reported_time": report.reported_time,
                "status": report.status,
                "upvotes": report.upvotes,
                "downvotes": report.downvotes,
                "helpful_count": report.helpful_count
            })

        return APIResponse(success=True, data=reports_data)

    except Exception as e:
        logger.error(f"Error getting community reports: {e}")
        raise HTTPException(status_code=500, detail="Failed to get reports")

@router.post("/reports/{report_id}/vote", response_model=APIResponse)
async def vote_on_report(
    vote_data: ReportVoteSchema,
    report_id: int = Path(..., description="Report ID"),
    user_id: str = Query(..., description="User ID"),
    db: Session = Depends(get_db)
):
    """Vote on a community report."""
    try:
        from stcp.database.crud import ReportManager, UserManager

        user_manager = UserManager(db)
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        report_manager = ReportManager(db)
        success = report_manager.vote_on_report(report_id, vote_data.vote_type, user.id)

        if not success:
            raise HTTPException(status_code=404, detail="Report not found")

        return APIResponse(success=True, data={"voted": True})

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error voting on report: {e}")
        raise HTTPException(status_code=500, detail="Failed to vote on report")

@router.get("/leaderboard", response_model=APIResponse)
async def get_leaderboard(
    limit: int = Query(50, ge=1, le=100, description="Number of top users"),
    db: Session = Depends(get_db)
):
    """Get user leaderboard based on points and reputation."""
    try:
        from stcp.database.crud import GamificationManager
        import json

        gamification_manager = GamificationManager(db)
        leaderboard = gamification_manager.get_leaderboard(limit)

        leaderboard_data = []
        for user, rank in leaderboard:
            badges = json.loads(user.badges) if user.badges else []

            leaderboard_data.append({
                "username": user.username,
                "total_points": user.total_points,
                "level": user.level,
                "reputation_score": user.reputation_score,
                "total_reports": user.total_reports,
                "verified_reports": user.verified_reports,
                "rank": rank,
                "badges_count": len(badges)
            })

        return APIResponse(success=True, data=leaderboard_data)

    except Exception as e:
        logger.error(f"Error getting leaderboard: {e}")
        raise HTTPException(status_code=500, detail="Failed to get leaderboard")

@router.get("/badges", response_model=APIResponse)
async def get_available_badges(db: Session = Depends(get_db)):
    """Get all available badges for gamification."""
    try:
        from stcp.models.database import GameBadge

        badges = db.query(GameBadge).filter(GameBadge.is_active == True).all()

        badges_data = [{
            "badge_id": badge.badge_id,
            "name": badge.name,
            "description": badge.description,
            "requirement_type": badge.requirement_type,
            "requirement_value": badge.requirement_value,
            "points_reward": badge.points_reward
        } for badge in badges]

        return APIResponse(success=True, data=badges_data)

    except Exception as e:
        logger.error(f"Error getting badges: {e}")
        raise HTTPException(status_code=500, detail="Failed to get badges")
