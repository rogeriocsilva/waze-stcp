"""
Enhanced CRUD operations for community features and API caching
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from stcp.models.database import *
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
import json
import math
import logging

logger = logging.getLogger(__name__)

# Original cache manager
class CacheManager:
    """Manages API response caching in database"""

    def __init__(self, db: Session):
        self.db = db

    def get_cached_response(self, endpoint: str, endpoint_key: str, max_age_minutes: int) -> Optional[Dict[Any, Any]]:
        """Get cached response if it's still valid"""
        try:
            cutoff_time = datetime.now() - timedelta(minutes=max_age_minutes)

            cached_item = self.db.query(APICache).filter(
                APICache.endpoint == endpoint,
                APICache.endpoint_key == endpoint_key,
                APICache.updated_at > cutoff_time
            ).first()

            if cached_item:
                return {
                    "data": json.loads(cached_item.response_data),
                    "cached": True,
                    "last_updated": cached_item.updated_at
                }

            return None

        except Exception as e:
            logger.error(f"Error retrieving cached response: {e}")
            return None

    def store_response(self, endpoint: str, endpoint_key: str, response_data: Any) -> bool:
        """Store API response in cache"""
        try:
            existing = self.db.query(APICache).filter(
                APICache.endpoint == endpoint,
                APICache.endpoint_key == endpoint_key
            ).first()

            if existing:
                existing.response_data = json.dumps(response_data, default=str)
                existing.updated_at = datetime.now()
            else:
                cache_item = APICache(
                    endpoint=endpoint,
                    endpoint_key=endpoint_key,
                    response_data=json.dumps(response_data, default=str)
                )
                self.db.add(cache_item)

            self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Error storing cached response: {e}")
            self.db.rollback()
            return False

# User management
class UserManager:
    """Manages user accounts and profiles"""

    def __init__(self, db: Session):
        self.db = db

    def create_user(self, user_data: Dict[str, Any]) -> User:
        """Create new user"""
        try:
            user = User(**user_data)
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            return user
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            self.db.rollback()
            raise

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.user_id == user_id).first()

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()

    def update_user(self, user_id: str, update_data: Dict[str, Any]) -> Optional[User]:
        """Update user information"""
        try:
            user = self.get_user_by_id(user_id)
            if not user:
                return None

            for key, value in update_data.items():
                if hasattr(user, key):
                    setattr(user, key, value)

            user.last_active = datetime.now()
            self.db.commit()
            return user

        except Exception as e:
            logger.error(f"Error updating user: {e}")
            self.db.rollback()
            raise

    def update_user_points(self, user_id: str, points: int) -> bool:
        """Update user points and level"""
        try:
            user = self.get_user_by_id(user_id)
            if not user:
                return False

            user.total_points += points
            # Simple level calculation: level = floor(total_points / 100) + 1
            user.level = (user.total_points // 100) + 1

            self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Error updating user points: {e}")
            self.db.rollback()
            return False

# Community reporting
class ReportManager:
    """Manages user-generated reports"""

    def __init__(self, db: Session):
        self.db = db

    def create_report(self, user_id: int, report_data: Dict[str, Any]) -> UserReport:
        """Create new user report"""
        try:
            report = UserReport(user_id=user_id, **report_data)
            self.db.add(report)

            # Update user statistics
            user = self.db.query(User).filter(User.id == user_id).first()
            if user:
                user.total_reports += 1

            self.db.commit()
            self.db.refresh(report)
            return report

        except Exception as e:
            logger.error(f"Error creating report: {e}")
            self.db.rollback()
            raise

    def get_reports(self, filters: Dict[str, Any] = None, 
                   limit: int = 50, offset: int = 0) -> List[UserReport]:
        """Get reports with optional filters"""
        try:
            query = self.db.query(UserReport)

            if filters:
                if 'report_type' in filters:
                    query = query.filter(UserReport.report_type == filters['report_type'])
                if 'status' in filters:
                    query = query.filter(UserReport.status == filters['status'])
                if 'route_id' in filters:
                    query = query.filter(UserReport.route_id == filters['route_id'])
                if 'stop_id' in filters:
                    query = query.filter(UserReport.stop_id == filters['stop_id'])
                if 'since' in filters:
                    query = query.filter(UserReport.reported_time >= filters['since'])

            return query.order_by(desc(UserReport.reported_time)).offset(offset).limit(limit).all()

        except Exception as e:
            logger.error(f"Error getting reports: {e}")
            return []

    def vote_on_report(self, report_id: int, vote_type: str, user_id: int) -> bool:
        """Vote on a report"""
        try:
            report = self.db.query(UserReport).filter(UserReport.id == report_id).first()
            if not report:
                return False

            # Simple voting logic (in real app, would track individual votes)
            if vote_type == "upvote":
                report.upvotes += 1
            elif vote_type == "downvote":
                report.downvotes += 1
            elif vote_type == "helpful":
                report.helpful_count += 1

                # Award points to report author
                report_user = self.db.query(User).filter(User.id == report.user_id).first()
                if report_user:
                    report_user.helpful_votes += 1

            # Auto-verify if enough upvotes
            if report.upvotes >= 3 and report.status == ReportStatus.PENDING:
                report.status = ReportStatus.VERIFIED
                report.verified_at = datetime.now()

                # Award points to report author
                report_user = self.db.query(User).filter(User.id == report.user_id).first()
                if report_user:
                    report_user.verified_reports += 1

            self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Error voting on report: {e}")
            self.db.rollback()
            return False

# Service alerts
class AlertManager:
    """Manages service alerts and disruptions"""

    def __init__(self, db: Session):
        self.db = db

    def create_alert(self, alert_data: Dict[str, Any]) -> ServiceAlert:
        """Create service alert"""
        try:
            # Convert lists to JSON strings
            if 'affected_routes' in alert_data:
                alert_data['affected_routes'] = json.dumps(alert_data['affected_routes'])
            if 'affected_stops' in alert_data:
                alert_data['affected_stops'] = json.dumps(alert_data['affected_stops'])
            if 'transport_modes' in alert_data:
                alert_data['transport_modes'] = json.dumps(alert_data['transport_modes'])

            alert = ServiceAlert(**alert_data)
            self.db.add(alert)
            self.db.commit()
            self.db.refresh(alert)
            return alert

        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            self.db.rollback()
            raise

    def get_active_alerts(self, route_id: str = None, stop_id: str = None) -> List[ServiceAlert]:
        """Get active alerts, optionally filtered by route or stop"""
        try:
            query = self.db.query(ServiceAlert).filter(
                ServiceAlert.is_active == True,
                or_(
                    ServiceAlert.end_time.is_(None),
                    ServiceAlert.end_time > datetime.now()
                )
            )

            if route_id:
                query = query.filter(ServiceAlert.affected_routes.like(f'%"{route_id}"%'))

            if stop_id:
                query = query.filter(ServiceAlert.affected_stops.like(f'%"{stop_id}"%'))

            return query.order_by(desc(ServiceAlert.created_at)).all()

        except Exception as e:
            logger.error(f"Error getting active alerts: {e}")
            return []

# Favorites management
class FavoriteManager:
    """Manages user favorites"""

    def __init__(self, db: Session):
        self.db = db

    def add_favorite(self, user_id: int, favorite_data: Dict[str, Any]) -> UserFavorite:
        """Add favorite for user"""
        try:
            # Check if already exists
            existing = self.db.query(UserFavorite).filter(
                UserFavorite.user_id == user_id,
                UserFavorite.favorite_type == favorite_data['favorite_type'],
                UserFavorite.reference_id == favorite_data['reference_id']
            ).first()

            if existing:
                # Update existing
                for key, value in favorite_data.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                favorite = existing
            else:
                # Create new
                favorite = UserFavorite(user_id=user_id, **favorite_data)
                self.db.add(favorite)

            self.db.commit()
            self.db.refresh(favorite)
            return favorite

        except Exception as e:
            logger.error(f"Error adding favorite: {e}")
            self.db.rollback()
            raise

    def get_user_favorites(self, user_id: int, favorite_type: str = None) -> List[UserFavorite]:
        """Get user's favorites"""
        try:
            query = self.db.query(UserFavorite).filter(UserFavorite.user_id == user_id)

            if favorite_type:
                query = query.filter(UserFavorite.favorite_type == favorite_type)

            return query.order_by(desc(UserFavorite.last_used)).all()

        except Exception as e:
            logger.error(f"Error getting favorites: {e}")
            return []

# Trip history
class TripManager:
    """Manages trip history"""

    def __init__(self, db: Session):
        self.db = db

    def create_trip(self, user_id: int, trip_data: Dict[str, Any]) -> TripHistory:
        """Create trip record"""
        try:
            # Convert lists to JSON strings
            if 'routes_used' in trip_data:
                trip_data['routes_used'] = json.dumps(trip_data['routes_used'])
            if 'transport_modes' in trip_data:
                trip_data['transport_modes'] = json.dumps(trip_data['transport_modes'])

            trip = TripHistory(user_id=user_id, **trip_data)
            self.db.add(trip)
            self.db.commit()
            self.db.refresh(trip)
            return trip

        except Exception as e:
            logger.error(f"Error creating trip: {e}")
            self.db.rollback()
            raise

    def get_user_trips(self, user_id: int, limit: int = 50) -> List[TripHistory]:
        """Get user's trip history"""
        try:
            return self.db.query(TripHistory).filter(
                TripHistory.user_id == user_id
            ).order_by(desc(TripHistory.created_at)).limit(limit).all()

        except Exception as e:
            logger.error(f"Error getting trip history: {e}")
            return []

# Gamification
class GamificationManager:
    """Manages gamification features"""

    def __init__(self, db: Session):
        self.db = db

    def get_leaderboard(self, limit: int = 50) -> List[Tuple[User, int]]:
        """Get user leaderboard"""
        try:
            users = self.db.query(User).filter(
                User.is_active == True
            ).order_by(desc(User.total_points)).limit(limit).all()

            # Add rank
            leaderboard = []
            for i, user in enumerate(users):
                leaderboard.append((user, i + 1))

            return leaderboard

        except Exception as e:
            logger.error(f"Error getting leaderboard: {e}")
            return []

    def check_badge_achievements(self, user_id: int) -> List[GameBadge]:
        """Check if user has earned new badges"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return []

            # Get all badges user doesn't have yet
            earned_badges = json.loads(user.badges) if user.badges else []
            available_badges = self.db.query(GameBadge).filter(
                GameBadge.is_active == True,
                ~GameBadge.badge_id.in_(earned_badges)
            ).all()

            new_badges = []
            for badge in available_badges:
                if self._check_badge_requirement(user, badge):
                    new_badges.append(badge)
                    earned_badges.append(badge.badge_id)

            # Update user badges
            if new_badges:
                user.badges = json.dumps(earned_badges)
                # Award points for badges
                total_badge_points = sum(badge.points_reward for badge in new_badges)
                user.total_points += total_badge_points
                user.level = (user.total_points // 100) + 1
                self.db.commit()

            return new_badges

        except Exception as e:
            logger.error(f"Error checking badge achievements: {e}")
            self.db.rollback()
            return []

    def _check_badge_requirement(self, user: User, badge: GameBadge) -> bool:
        """Check if user meets badge requirements"""
        if badge.requirement_type == "reports_count":
            return user.total_reports >= badge.requirement_value
        elif badge.requirement_type == "verified_reports":
            return user.verified_reports >= badge.requirement_value
        elif badge.requirement_type == "helpful_votes":
            return user.helpful_votes >= badge.requirement_value
        elif badge.requirement_type == "total_points":
            return user.total_points >= badge.requirement_value

        return False
