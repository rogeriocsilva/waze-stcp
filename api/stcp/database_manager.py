import logging
import aiosqlite
from typing import Optional, List, Dict, Set, Any, Tuple
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from stcp.config import Config
from stcp.models import DirectionStopModel, InternalRouteDirectionModel, RouteDetailsModel, RouteDirectionModel, RouteModel, StopDetailsModel, StopModel, StopRouteModel


# Database Manager
class DatabaseManager:
    def __init__(self, db_file: str = Config.DB_FILE):
        self.db_file = db_file

    @asynccontextmanager
    async def get_connection(self):
        """Get database connection with proper context management."""
        conn = await aiosqlite.connect(self.db_file)
        try:
            # Enable foreign key constraints
            await conn.execute("PRAGMA foreign_keys = ON")
            # Enable row factory for dict-like access
            conn.row_factory = aiosqlite.Row
            yield conn
        finally:
            await conn.close()

    async def init_db(self):
        """Create SQLite database tables with proper indexes and constraints."""
        logging.info("Initializing database...")
        async with self.get_connection() as db:
            # Create tables with better schema
            await db.execute("""
                CREATE TABLE IF NOT EXISTS stops (
                    stop_id TEXT PRIMARY KEY,
                    stop_code TEXT,
                    stop_name TEXT,
                    stop_lat REAL CHECK (stop_lat BETWEEN -90 AND 90),
                    stop_lon REAL CHECK (stop_lon BETWEEN -180 AND 180),
                    zone_id TEXT,
                    stop_url TEXT,
                    stop_desc TEXT,
                    location_type TEXT,
                    parent_station TEXT,
                    wheelchair_boarding TEXT,
                    platform_code TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS routes (
                    route_id TEXT PRIMARY KEY,
                    route_short_name TEXT,
                    route_long_name TEXT,
                    route_desc TEXT,
                    route_type TEXT,
                    route_url TEXT,
                    route_color TEXT,
                    route_text_color TEXT,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS route_directions (
                    route_id TEXT,
                    direction_id INTEGER CHECK (direction_id IN (0, 1)),
                    direction_url TEXT,
                    has_selected_stops BOOLEAN DEFAULT FALSE,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (route_id, direction_id),
                    FOREIGN KEY (route_id) REFERENCES routes(route_id) ON DELETE CASCADE
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS route_direction_stops (
                    route_id TEXT,
                    direction_id INTEGER,
                    stop_id TEXT,
                    stop_sequence INTEGER,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (route_id, direction_id, stop_id),
                    FOREIGN KEY (route_id, direction_id) REFERENCES route_directions(route_id, direction_id) ON DELETE CASCADE,
                    FOREIGN KEY (stop_id) REFERENCES stops(stop_id) ON DELETE CASCADE
                )
            """)

            # Create performance indexes
            await db.execute("CREATE INDEX IF NOT EXISTS idx_stops_lat_lon ON stops(stop_lat, stop_lon)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_stops_name ON stops(stop_name)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_routes_short_name ON routes(route_short_name)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_route_direction_stops_sequence ON route_direction_stops(route_id, direction_id, stop_sequence)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_stops_last_updated ON stops(last_updated)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_routes_last_updated ON routes(last_updated)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_route_direction_stops_stop_id ON route_direction_stops(stop_id)")
            
            await db.commit()
        logging.info("Database initialized successfully.")

    async def is_data_stale(self, table_name: str) -> bool:
        """Check if data in table is stale based on last_updated timestamp."""
        cutoff_time = datetime.utcnow() - timedelta(hours=Config.CACHE_VALIDITY_HOURS)
        async with self.get_connection() as db:
            async with db.execute(
                f"SELECT COUNT(*) FROM {table_name} WHERE last_updated < ?",
                (cutoff_time,)
            ) as cursor:
                result = await cursor.fetchone()
                return result[0] > 0 if result else True

    async def bulk_insert_stops(self, stops: List[StopModel]):
        """Bulk insert stops with conflict resolution."""
        if not stops:
            return
            
        async with self.get_connection() as db:
            stop_data = [
                (
                    stop.stop_id, stop.stop_code, stop.stop_name, stop.stop_lat,
                    stop.stop_lon, stop.zone_id, stop.stop_url, stop.stop_desc,
                    stop.location_type, stop.parent_station, stop.wheelchair_boarding,
                    stop.platform_code, stop.last_updated
                ) for stop in stops
            ]
            
            await db.executemany("""
                INSERT OR REPLACE INTO stops 
                (stop_id, stop_code, stop_name, stop_lat, stop_lon, zone_id, 
                 stop_url, stop_desc, location_type, parent_station, 
                 wheelchair_boarding, platform_code, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, stop_data)
            await db.commit()
            logging.info(f"Bulk inserted {len(stops)} stops")

    async def bulk_insert_routes(self, routes: List[RouteModel]):
        """Bulk insert routes with conflict resolution."""
        if not routes:
            return
            
        async with self.get_connection() as db:
            route_data = [
                (
                    route.route_id, route.route_short_name, route.route_long_name,
                    route.route_desc, route.route_type, route.route_url,
                    route.route_color, route.route_text_color, route.last_updated
                ) for route in routes
            ]
            
            await db.executemany("""
                INSERT OR REPLACE INTO routes 
                (route_id, route_short_name, route_long_name, route_desc,
                 route_type, route_url, route_color, route_text_color, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, route_data)
            await db.commit()
            logging.info(f"Bulk inserted {len(routes)} routes")

    async def get_stale_stops(self) -> Set[str]:
        """Get stop IDs that need refreshing."""
        cutoff_time = datetime.utcnow() - timedelta(hours=Config.CACHE_VALIDITY_HOURS)
        async with self.get_connection() as db:
            async with db.execute(
                "SELECT stop_id FROM stops WHERE last_updated < ? OR last_updated IS NULL",
                (cutoff_time,)
            ) as cursor:
                rows = await cursor.fetchall()
                return {row[0] for row in rows}

    async def get_missing_route_directions(self) -> Set[Tuple[str, int]]:
        """Get route/direction combinations that need to be fetched or refreshed."""
        cutoff_time = datetime.utcnow() - timedelta(hours=Config.CACHE_VALIDITY_HOURS)
        async with self.get_connection() as db:
            # Get all routes
            async with db.execute("SELECT route_id FROM routes") as cursor:
                route_ids = {row[0] for row in await cursor.fetchall()}
            
            # Get existing fresh directions - be more lenient with staleness for directions
            # since they don't change as often as stop details
            extended_cutoff = datetime.utcnow() - timedelta(hours=Config.CACHE_VALIDITY_HOURS * 7)  # 7 days for directions
            async with db.execute(
                "SELECT route_id, direction_id FROM route_directions WHERE last_updated >= ?",
                (extended_cutoff,)
            ) as cursor:
                existing_fresh = {(row[0], row[1]) for row in await cursor.fetchall()}
            
            # Generate missing combinations - always try both directions for each route
            missing = set()
            for route_id in route_ids:
                for direction_id in [0, 1]:
                    if (route_id, direction_id) not in existing_fresh:
                        missing.add((route_id, direction_id))
            
            return missing

    async def save_route_direction(self, route_id: str, direction: "InternalRouteDirectionModel"):
        """Save route direction and its stops in a transaction, handling missing stops."""
        async with self.get_connection() as db:
            # Insert/update direction
            await db.execute("""
                INSERT OR REPLACE INTO route_directions 
                (route_id, direction_id, direction_url, has_selected_stops, last_updated)
                VALUES (?, ?, ?, ?, ?)
            """, (
                route_id, direction.direction_id, direction.direction_url,
                direction.has_selected_stops, datetime.utcnow()
            ))
            
            # Clear existing stops for this direction
            await db.execute("""
                DELETE FROM route_direction_stops 
                WHERE route_id = ? AND direction_id = ?
            """, (route_id, direction.direction_id))
            
            # Insert new stops, creating missing stop records as needed
            if direction.stops:
                for stop in direction.stops:
                    # Check if stop exists, if not create a placeholder
                    async with db.execute("SELECT 1 FROM stops WHERE stop_id = ?", (stop.stop_id,)) as cursor:
                        exists = await cursor.fetchone()
                        
                    if not exists:
                        # Insert placeholder stop record
                        logging.warning(f"Creating placeholder for missing stop {stop.stop_id}")
                        await db.execute("""
                            INSERT OR IGNORE INTO stops 
                            (stop_id, stop_name, last_updated) 
                            VALUES (?, ?, ?)
                        """, (stop.stop_id, f"Stop {stop.stop_id} (placeholder)", datetime.utcnow()))
                    
                    # Now insert the route_direction_stop record
                    await db.execute("""
                        INSERT OR REPLACE INTO route_direction_stops 
                        (route_id, direction_id, stop_id, stop_sequence, description)
                        VALUES (?, ?, ?, ?, ?)
                    """, (route_id, direction.direction_id, stop.stop_id, 
                        stop.stop_sequence, stop.description))
            
            await db.commit()

    async def update_stop_details(self, stop: StopModel):
        """Update stop details with fresh API data."""
        async with self.get_connection() as db:
            await db.execute("""
                UPDATE stops SET 
                    stop_code = ?, stop_name = ?, stop_lat = ?, stop_lon = ?,
                    zone_id = ?, stop_url = ?, stop_desc = ?, location_type = ?,
                    parent_station = ?, wheelchair_boarding = ?, platform_code = ?,
                    last_updated = ?
                WHERE stop_id = ?
            """, (
                stop.stop_code, stop.stop_name, stop.stop_lat, stop.stop_lon,
                stop.zone_id, stop.stop_url, stop.stop_desc, stop.location_type,
                stop.parent_station, stop.wheelchair_boarding, stop.platform_code,
                stop.last_updated, stop.stop_id
            ))
            await db.commit()

    # Query methods for API endpoints
    async def get_all_routes(self) -> List[RouteModel]:
        """Get all routes."""
        async with self.get_connection() as db:
            async with db.execute("""
                SELECT route_id, route_short_name, route_long_name, route_desc,
                       route_type, route_url, route_color, route_text_color
                FROM routes 
                ORDER BY route_short_name, route_long_name
            """) as cursor:
                rows = await cursor.fetchall()
                return [RouteModel(**dict(row)) for row in rows]

    async def get_route_details(self, route_id: str) -> Optional[RouteDetailsModel]:
        """Get complete route details with all directions and stops in order."""
        async with self.get_connection() as db:
            # Get route basic info
            async with db.execute("""
                SELECT route_id, route_short_name, route_long_name, route_desc,
                       route_type, route_url, route_color, route_text_color
                FROM routes WHERE route_id = ?
            """, (route_id,)) as cursor:
                route_row = await cursor.fetchone()
                if not route_row:
                    return None
            
            # Get all directions for this route
            directions = []
            async with db.execute("""
                SELECT direction_id, direction_url, has_selected_stops
                FROM route_directions 
                WHERE route_id = ?
                ORDER BY direction_id
            """, (route_id,)) as cursor:
                direction_rows = await cursor.fetchall()
                
                for dir_row in direction_rows:
                    # Get stops for this direction in sequence order
                    async with db.execute("""
                        SELECT s.stop_id, s.stop_code, s.stop_name, s.stop_lat, s.stop_lon,
                               s.wheelchair_boarding, rds.stop_sequence, rds.description
                        FROM stops s
                        INNER JOIN route_direction_stops rds ON s.stop_id = rds.stop_id
                        WHERE rds.route_id = ? AND rds.direction_id = ?
                        ORDER BY rds.stop_sequence ASC
                    """, (route_id, dir_row['direction_id'])) as stop_cursor:
                        stop_rows = await stop_cursor.fetchall()
                        stops = [DirectionStopModel(**dict(stop_row)) for stop_row in stop_rows]
                    
                    directions.append(RouteDirectionModel(
                        direction_id=dir_row['direction_id'],
                        direction_url=dir_row['direction_url'],
                        has_selected_stops=bool(dir_row['has_selected_stops']),
                        stops=stops
                    ))
            
            return RouteDetailsModel(
                **dict(route_row),
                directions=directions
            )

    async def get_all_stops(self) -> List[StopModel]:
        """Get all stops."""
        async with self.get_connection() as db:
            async with db.execute("""
                SELECT stop_id, stop_code, stop_name, stop_lat, stop_lon, 
                       zone_id, stop_url, stop_desc, location_type, 
                       parent_station, wheelchair_boarding, platform_code
                FROM stops 
                ORDER BY stop_name
            """) as cursor:
                rows = await cursor.fetchall()
                return [StopModel(**dict(row)) for row in rows]

    async def get_stop_details(self, stop_id: str) -> Optional[StopDetailsModel]:
        """Get stop details with all routes that serve this stop."""
        async with self.get_connection() as db:
            # Get stop basic info
            async with db.execute("""
                SELECT stop_id, stop_code, stop_name, stop_lat, stop_lon,
                       zone_id, stop_url, stop_desc, location_type,
                       parent_station, wheelchair_boarding, platform_code
                FROM stops WHERE stop_id = ?
            """, (stop_id,)) as cursor:
                stop_row = await cursor.fetchone()
                if not stop_row:
                    return None
            
            # Get all routes that serve this stop
            async with db.execute("""
                SELECT r.route_id, r.route_short_name, r.route_long_name,
                       rds.direction_id, rds.stop_sequence
                FROM routes r
                INNER JOIN route_direction_stops rds ON r.route_id = rds.route_id
                WHERE rds.stop_id = ?
                ORDER BY r.route_short_name, rds.direction_id
            """, (stop_id,)) as cursor:
                route_rows = await cursor.fetchall()
                routes = [StopRouteModel(**dict(route_row)) for route_row in route_rows]
            
            return StopDetailsModel(
                **dict(stop_row),
                routes=routes
            )

    async def get_route_direction_stats(self) -> Dict[str, Any]:
        """Get statistics about route directions for debugging."""
        async with self.get_connection() as db:
            # Total routes
            async with db.execute("SELECT COUNT(*) FROM routes") as cursor:
                total_routes = (await cursor.fetchone())[0]
            
            # Routes with directions
            async with db.execute("""
                SELECT COUNT(DISTINCT route_id) FROM route_directions
            """) as cursor:
                routes_with_directions = (await cursor.fetchone())[0]
            
            # Direction counts
            async with db.execute("""
                SELECT route_id, COUNT(*) as direction_count 
                FROM route_directions 
                GROUP BY route_id 
                HAVING COUNT(*) < 2
            """) as cursor:
                routes_with_single_direction = await cursor.fetchall()
            
            # Routes with no directions
            async with db.execute("""
                SELECT r.route_id, r.route_short_name 
                FROM routes r 
                LEFT JOIN route_directions rd ON r.route_id = rd.route_id 
                WHERE rd.route_id IS NULL
                LIMIT 10
            """) as cursor:
                routes_without_directions = await cursor.fetchall()
            
            # Placeholder stops count
            async with db.execute("""
                SELECT COUNT(*) FROM stops 
                WHERE stop_name LIKE 'Stop % (placeholder)' 
                OR (stop_name IS NULL AND stop_lat IS NULL AND stop_lon IS NULL)
            """) as cursor:
                placeholder_stops = (await cursor.fetchone())[0]
            
            # Total stops
            async with db.execute("SELECT COUNT(*) FROM stops") as cursor:
                total_stops = (await cursor.fetchone())[0]
            
            return {
                "total_routes": total_routes,
                "routes_with_directions": routes_with_directions,
                "routes_missing_directions": total_routes - routes_with_directions,
                "routes_with_single_direction": [dict(row) for row in routes_with_single_direction],
                "sample_routes_without_directions": [dict(row) for row in routes_without_directions],
                "total_stops": total_stops,
                "placeholder_stops": placeholder_stops,
                "real_stops": total_stops - placeholder_stops
            }

    async def get_placeholder_stops(self) -> List[str]:
        """Get stop IDs that are placeholders (need to be fetched from API)."""
        async with self.get_connection() as db:
            async with db.execute("""
                SELECT stop_id FROM stops 
                WHERE stop_name LIKE 'Stop % (placeholder)' 
                OR (stop_name IS NULL AND stop_lat IS NULL AND stop_lon IS NULL)
            """) as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]

    async def cleanup_placeholder_stops(self):
        """Remove placeholder stops that have no route associations."""
        async with self.get_connection() as db:
            # Find placeholder stops not used in any routes
            async with db.execute("""
                DELETE FROM stops 
                WHERE (stop_name LIKE 'Stop % (placeholder)' 
                    OR (stop_name IS NULL AND stop_lat IS NULL AND stop_lon IS NULL))
                AND stop_id NOT IN (
                    SELECT DISTINCT stop_id FROM route_direction_stops
                )
            """) as cursor:
                deleted_count = cursor.rowcount
            
            await db.commit()
            logging.info(f"Cleaned up {deleted_count} unused placeholder stops")
            return deleted_count

    async def clear_all_data(self):
        """Clear all cached data."""
        async with self.get_connection() as db:
            tables = ["route_direction_stops", "route_directions", "routes", "stops"]
            for table in tables:
                await db.execute(f"DELETE FROM {table}")
            await db.commit()
        logging.info("Database cleared.")

