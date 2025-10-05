# 🚌 Porto Public Transport API - Enhanced Edition

A comprehensive, community-driven API for Porto's public transport system that replicates the official STCP API while adding powerful community features inspired by Waze.

## 🌟 **Overview**

This API provides complete access to Porto's transport network through:

- **📋 Complete STCP API Coverage**: All official endpoints with intelligent caching
- **👥 Community Features**: Waze-style reporting and user-generated content  
- **🗺️ Multimodal Route Planning**: Metro + STCP buses + walking directions
- **📍 Geolocation Services**: Find nearby stops and real-time information
- **⭐ Personalization**: User favorites, trip history, and smart notifications
- **🎯 Smart Alerts**: Real-time service disruptions and alternative suggestions
- **🏆 Gamification**: Reputation system with badges and leaderboards

## 🎯 **Key Features**

### Core Transport Data
- **Real-time schedules** with delay predictions
- **Route information** including stops, shapes, and services
- **Stop details** with accessibility information
- **Service alerts** for disruptions and maintenance

### Community Features (Waze-Style)
- **User Reports**: Delays, cancellations, overcrowding, accessibility issues
- **Community Voting**: Upvote/downvote reports for accuracy
- **Reputation System**: Build credibility through quality contributions
- **Comments & Feedback**: Rate routes and share experiences

### Smart Services
- **Nearby Search**: Find stops within configurable radius
- **Route Planning**: Multimodal journey planning with alternatives
- **Trip Tracking**: Record journeys for analytics and insights
- **Favorites Management**: Save frequently used routes and stops

### Notifications & Alerts
- **Personalized Alerts**: Based on user favorites and preferences
- **Disruption Notifications**: Real-time service interruptions
- **Alternative Routes**: Suggestions during disruptions
- **Overcrowding Alerts**: Community-reported capacity issues

## 📖 **API Endpoints**

### 🚌 Original STCP API (Enhanced)
```
GET  /api/route/{id}/stops/direction    # Route stops by direction
GET  /api/route/{id}/services           # Route services by date
GET  /api/route/{id}/schedule           # Route schedules/timetables
GET  /api/route/{id}/shape              # Route geographic path
GET  /api/stops/{id}                    # Stop information
GET  /api/stops/{id}/realtime           # Real-time arrivals
GET  /api/stops/{id}/routes             # Routes serving stop
GET  /api/stops/{id}/services           # Stop services by date
```

### 👥 Community Features
```
POST /api/community/users               # Create user account
GET  /api/community/users/{id}          # Get user profile
POST /api/community/reports             # Submit community report
GET  /api/community/reports             # Get community reports
POST /api/community/reports/{id}/vote   # Vote on reports
POST /api/community/comments            # Add route/stop comments
GET  /api/community/leaderboard         # Top contributors
GET  /api/community/badges              # Available badges
```

### 📍 Location & Routing
```
GET  /api/location/nearby               # Find nearby stops
POST /api/location/route-planning       # Plan multimodal routes
GET  /api/location/alternative-routes   # Get alternative routes
POST /api/location/trips/start          # Start trip tracking
GET  /api/location/trips/history        # Trip history
GET  /api/location/distance             # Distance calculation
```

### ⭐ User Personalization
```
POST /api/user/favorites                # Add favorite
GET  /api/user/favorites                # Get user favorites
GET  /api/user/notifications            # Get notifications
PATCH /api/user/notification-settings   # Update preferences
GET  /api/user/alerts                   # Get service alerts
```

### 🔧 System Management
```
GET  /health                            # Health check
GET  /stats                             # System statistics
```

## 🚀 **Quick Start**

### Option 1: Docker (Recommended)
```bash
git clone <repository-url>
cd porto-transport-api
docker-compose up -d
```

### Option 2: Local Development
```bash
# Make start script executable
chmod +x start.sh
./start.sh
```

### Option 3: Manual Setup
```bash
pip install -r requirements.txt
python main.py
```

**Access Points:**
- API: `http://localhost:8000`
- Documentation: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## 📱 **Usage Examples**

### Basic Transport Data
```python
import requests

# Get real-time bus arrivals
response = requests.get("http://localhost:8000/api/stops/CMS5/realtime")
arrivals = response.json()

# Find nearby stops
response = requests.get(
    "http://localhost:8000/api/location/nearby",
    params={"latitude": 41.1579, "longitude": -8.6291, "radius_km": 1.0}
)
nearby_stops = response.json()
```

### Community Features
```python
# Create user account
user_data = {
    "username": "transport_user",
    "email": "user@example.com"
}
response = requests.post("http://localhost:8000/api/community/users", json=user_data)
user = response.json()

# Report overcrowding
report_data = {
    "report_type": "overcrowding",
    "title": "Bus 704 very crowded at 8 AM",
    "description": "Standing room only, difficult to board",
    "route_id": "704",
    "stop_id": "CMS5"
}
response = requests.post(
    "http://localhost:8000/api/community/reports",
    json=report_data,
    params={"user_id": user["data"]["user_id"]}
)
```

### Route Planning
```python
# Plan multimodal journey
route_request = {
    "origin_lat": 41.1579,
    "origin_lon": -8.6291,
    "destination_lat": 41.1456,
    "destination_lon": -8.6108,
    "departure_time": "2025-10-05T14:30:00",
    "max_walking_distance": 1000
}
response = requests.post(
    "http://localhost:8000/api/location/route-planning",
    json=route_request
)
routes = response.json()
```

## ⚙️ **Configuration**

Environment variables:
```bash
# API Configuration
API_TITLE="Porto Public Transport API"
API_VERSION="2.0.0"
HOST="0.0.0.0"
PORT=8000
DEBUG=false

# Database
DATABASE_URL="sqlite:///./porto_transport.db"

# STCP API
STCP_API_BASE="https://stcp.pt/api"
REQUEST_TIMEOUT=10

# Cache TTL (minutes)
CACHE_DURATION_ROUTES=60
CACHE_DURATION_STOPS=30
CACHE_DURATION_REALTIME=1
CACHE_DURATION_SCHEDULES=60

# Geolocation
NEARBY_SEARCH_RADIUS_KM=2.0
MAX_NEARBY_RESULTS=20

# Gamification
POINTS_PER_REPORT=10
POINTS_PER_HELPFUL_VOTE=5
POINTS_PER_VERIFIED_REPORT=25
```

## 🏗 **Architecture**

```
┌─────────────────────────────────────────────────────────────┐
│                   Client Applications                        │
│              (Mobile Apps, Web Apps, etc.)                  │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────┐
│                 Porto Transport API                         │
│  ┌─────────────┬────────────────┬─────────────────────────┐ │
│  │ STCP Routes │ Community APIs │ Location & Routing APIs │ │
│  └─────────────┴────────────────┴─────────────────────────┘ │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────┐
│                  Enhanced Services                          │
│  ┌─────────────┬────────────────┬─────────────────────────┐ │
│  │STCP Service │Community Service│Location & Route Service│ │
│  └─────────────┴────────────────┴─────────────────────────┘ │
└─────────────────────┬───────────────────┬───────────────────┘
                      │                   │
┌─────────────────────┴─────────┐ ┌───────┴───────────────────┐
│       Database Layer          │ │     External APIs         │
│  • User Management            │ │  • Official STCP API      │
│  • Community Reports          │ │  • Porto Digital Platform │
│  • Favorites & History        │ │  • Real-time Data Sources │
│  • Gamification Data          │ │                           │
│  • Cached API Responses       │ │                           │
└───────────────────────────────┘ └───────────────────────────┘
```

## 🎮 **Gamification System**

### Points System
- **10 points**: Submit a report
- **5 points**: Receive helpful vote
- **25 points**: Get report verified

### Badge Examples
- 🏅 **First Reporter**: Submit your first report
- 🌟 **Helpful Citizen**: 10+ helpful votes
- ✅ **Verified Reporter**: 5+ verified reports
- 🚀 **Transport Expert**: 50+ reports submitted
- 🏆 **Point Collector**: 1000+ total points

### Reputation System
Users build reputation through:
- Quality report contributions
- Community verification
- Helpful votes from other users
- Consistent participation

## 📊 **Data Sources & Integration**

### Primary Sources
- **Official STCP API** (`stcp.pt/api`) - Routes, schedules, real-time data
- **Community Reports** - User-generated transport conditions
- **Trip Analytics** - Historical journey data and patterns

### Data Flow
1. **Real-time Updates**: Official API data cached with smart TTL
2. **Community Input**: User reports validated by community voting
3. **Smart Aggregation**: Combines official and community data
4. **Personalization**: Tailored based on user favorites and history

## 🔐 **Security & Privacy**

- **Data Privacy**: Minimal personal data collection
- **Community Moderation**: User reputation and voting system
- **Input Validation**: Comprehensive data validation
- **Error Handling**: Graceful degradation when external APIs fail

## 🚦 **Performance Features**

- **Intelligent Caching**: Different TTL for various data types
- **Database Optimization**: Indexed queries for fast response
- **Async Architecture**: Non-blocking request handling
- **Fallback Mechanisms**: Serves cached data when APIs unavailable
- **Geospatial Efficiency**: Grid-based nearby search

## 📈 **Monitoring & Analytics**

### Built-in Metrics
- Cache hit rates and performance
- Community report statistics
- User engagement metrics
- API response times
- System health indicators

### Endpoints
- `/health` - Comprehensive health check
- `/stats` - System statistics

## 🤝 **Community Guidelines**

### Reporting Best Practices
- **Be Specific**: Include route, stop, and time information
- **Be Helpful**: Focus on actionable information for other users
- **Be Respectful**: Maintain constructive community atmosphere
- **Verify Information**: Vote responsibly on other reports

### Building Reputation
- Submit accurate, helpful reports
- Participate in community verification
- Provide constructive feedback
- Help improve data quality

## 🛠 **Development**

### Adding New Features
1. Update database models in `stcp/models/database.py`
2. Create schemas in `stcp/models/schemas.py`
3. Implement services in `stcp/services/`
4. Add endpoints in `stcp/routes/`
5. Update documentation

### Testing
```bash
pytest test_api.py -v
pytest --cov=stcp --cov-report=html
```

### Database Migrations
```bash
# Generate migration
alembic revision --autogenerate -m "Add new feature"

# Apply migration
alembic upgrade head
```

## 📄 **License**

This project is open source and available under the MIT License.

## 🙏 **Acknowledgments**

- **STCP** - For providing the official public transport API
- **Porto Digital** - For open data initiatives
- **Community Contributors** - For improving data quality and coverage

---

**Note**: This API enhances the official STCP data with community-driven features. It is not affiliated with STCP but serves as a complementary service for the Porto transport community.

🚀 **Ready to transform Porto's public transport experience!**
