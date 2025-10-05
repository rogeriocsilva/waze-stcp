import aiohttp
import asyncio
import zipfile
import io
import csv
import logging
from fastapi import HTTPException
import aiosqlite

CONCURRENT_REQUESTS = 20  # adjust based on server tolerance



GTFS_STCP_URL = "https://opendata.porto.digital/dataset/5275c986-592c-43f5-8f87-aabbd4e4f3a4/resource/415bf8d5-4c18-40b3-9516-9d9187185ef9/download/gtfs_stcp.zip"
ROUTE_DETAILS_URL = (
    "https://stcp.pt/api/route/{route_id}/stops/direction?direction_id={direction_id}"
)
STOP_DETAILS_URL = "https://stcp.pt/api/stops/{stop_id}"

DB_FILE = "stcp_cache.db"


# -----------------------------------------------------------
# Database setup
# -----------------------------------------------------------
async def init_db():
    """Create SQLite database tables if they do not exist."""
    logging.info("Initializing database...")
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            """CREATE TABLE IF NOT EXISTS stops (
            stop_id TEXT PRIMARY KEY,
            stop_code TEXT,
            stop_name TEXT,
            stop_lat REAL,
            stop_lon REAL,
            zone_id TEXT,
            stop_url TEXT,
            stop_desc TEXT,
            location_type TEXT,
            parent_station TEXT,
            wheelchair_boarding TEXT,
            platform_code TEXT
        )"""
        )
        await db.execute(
            """CREATE TABLE IF NOT EXISTS routes (
            route_id TEXT PRIMARY KEY,
            route_short_name TEXT,
            route_long_name TEXT,
            route_desc TEXT,
            route_type TEXT,
            route_url TEXT,
            route_color TEXT,
            route_text_color TEXT
        )"""
        )
        await db.execute(
            """CREATE TABLE IF NOT EXISTS route_directions (
            route_id TEXT,
            direction_id INTEGER,
            direction_url TEXT,
            has_selected_stops BOOLEAN,
            PRIMARY KEY (route_id, direction_id),
            FOREIGN KEY (route_id) REFERENCES routes(route_id)
        )"""
        )
        await db.execute(
            """CREATE TABLE IF NOT EXISTS route_direction_stops (
            route_id TEXT,
            direction_id INTEGER,
            stop_id TEXT,
            stop_sequence INTEGER,
            description TEXT,
            PRIMARY KEY (route_id, direction_id, stop_id)
        )"""
        )
        await db.commit()
    logging.info("Database initialized successfully.")


# -----------------------------------------------------------
# DB save helpers
# -----------------------------------------------------------
async def db_save_stop(stop):
    """Insert or update stop data in the database."""
    logging.debug(f"Saving stop {stop.get('stop_id')}")
    
    if not stop.get("stop_id"):
        logging.warning("Stop missing stop_id, skipping.")
        return

    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                stop.get("stop_id"),
                stop.get("stop_code"),
                stop.get("stop_name"),
                float(stop.get("stop_lat")) if stop.get("stop_lat") else None,
                float(stop.get("stop_lon")) if stop.get("stop_lon") else None,
                stop.get("zone_id"),
                stop.get("stop_url"),
                stop.get("stop_desc"),
                stop.get("location_type"),
                stop.get("parent_station"),
                stop.get("wheelchair_boarding"),
                stop.get("platform_code"),
            ),
        )
        await db.commit()


async def db_save_route(route):
    """Insert or update route data in the database."""
    logging.debug(f"Saving route {route.get('route_id')}")
    if not route.get("route_id"):
        logging.warning("Route missing route_id, skipping.")
        return
    
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO routes VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                route.get("route_id"),
                route.get("route_short_name"),
                route.get("route_long_name"),
                route.get("route_desc"),
                route.get("route_type"),
                route.get("route_url"),
                route.get("route_color"),
                route.get("route_text_color"),
            ),
        )
        await db.commit()


async def db_save_direction(route_id, direction):
    """Insert or update route direction and its stops."""
    logging.debug(
        f"Saving direction {direction.get('direction_id')} for route {route_id}"
    )
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO route_directions VALUES (?, ?, ?, ?)
        """,
            (
                route_id,
                direction.get("direction_id"),
                direction.get("direction_url"),
                int(direction.get("has_selected_stops", False)),
            ),
        )

        for stop in direction.get("stops", []):
            await db.execute(
                """
                INSERT OR REPLACE INTO route_direction_stops VALUES (?, ?, ?, ?, ?)
            """,
                (
                    route_id,
                    direction.get("direction_id"),
                    stop.get("stop_id"),
                    stop.get("stop_sequence"),
                    stop.get("description"),
                ),
            )
        await db.commit()


async def db_get_directions_for_route(route_id: str):
    """Return the set of direction IDs already stored for a given route."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT direction_id FROM route_directions WHERE route_id=?", (route_id,)
        ) as cur:
            return {row[0] for row in await cur.fetchall()}

async def db_get_all_stops():
    """Return all stop IDs stored in the database."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT * FROM stops") as cur:
            all_stops = await cur.fetchall()
            return [dict(zip([column[0] for column in cur.description], row)) for row in all_stops]
        
        
async def db_get_all_routes():
    """Return all route IDs stored in the database."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT * FROM routes") as cur:
            all_routes = await cur.fetchall()
            return [dict(zip([column[0] for column in cur.description], row)) for row in all_routes]

async def db_get_stop(stop_id):
    """Return stop details for a given stop ID."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT * FROM stops WHERE stop_id=?", (stop_id,)) as cur:
            row = await cur.fetchone()
            if row:
                columns = [column[0] for column in cur.description]
                return dict(zip(columns, row))
            return None

async def db_get_route(route_id):
    """Return route details for a given route ID."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT * FROM routes WHERE route_id=?", (route_id,)) as cur:
            row = await cur.fetchone()
            if row:
                columns = [column[0] for column in cur.description]
                return dict(zip(columns, row))
            return None
        

async def db_get_stops_for_route_and_direction(route_id, direction_id):
    """Return all stops for a given route ID and direction ID."""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            """
            SELECT s.* FROM stops s
            JOIN route_direction_stops rds ON s.stop_id = rds.stop_id
            WHERE rds.route_id=? AND rds.direction_id=?
            ORDER BY rds.stop_sequence
            """,
            (route_id, direction_id),
        ) as cur:
            rows = await cur.fetchall()
            columns = [column[0] for column in cur.description]
            return [dict(zip(columns, row)) for row in rows]

# -----------------------------------------------------------
# Fetch helpers
# -----------------------------------------------------------
async def fetch_json(session, url):
    """Fetch JSON from a given URL, return None if request fails."""
    logging.debug(f"Fetching JSON from {url}")
    async with session.get(url) as resp:
        if resp.status != 200:
            logging.warning(f"Request failed: {url} (status {resp.status})")
            return None
        return await resp.json()


async def fetch_route_details(session, route_id):
    """Fetch route directions and save them if not already in DB."""
    logging.info(f"Fetching route details for route {route_id}")
    existing_dirs = await db_get_directions_for_route(route_id)
    directions_found = set()

    for direction_id in [0, 1]:
        if direction_id in existing_dirs:
            logging.debug(
                f"Direction {direction_id} for route {route_id} already in DB, skipping."
            )
            continue

        url = ROUTE_DETAILS_URL.format(route_id=route_id, direction_id=direction_id)
        data = await fetch_json(session, url)
        if data:
            await db_save_direction(route_id, data)
            directions_found.add(direction_id)
            logging.debug(f"Saved directions for route {route_id}: {directions_found}")
        else: # If no data returned, assume no more directions
            logging.debug(f"No data for direction {direction_id} of route {route_id}")


async def fetch_stop_details(session, stop_id):
    """Fetch stop details from API and save them."""
    logging.debug(f"Fetching stop details for stop {stop_id}")
    url = STOP_DETAILS_URL.format(stop_id=stop_id)
    data = await fetch_json(session, url)
    if data:
        await db_save_stop(data)
        logging.debug(f"Saved stop details for stop {stop_id}")
    else:
        logging.debug(f"No data found for stop {stop_id}")


# -----------------------------------------------------------
# Clean database
# -----------------------------------------------------------
async def db_clear():
    """Clear all cached STCP data from the database."""
    logging.warning("Clearing database...")
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("DELETE FROM routes")
        await db.execute("DELETE FROM stops")
        await db.execute("DELETE FROM route_directions")
        await db.execute("DELETE FROM route_direction_stops")
        await db.commit()
    logging.info("Database cleared.")


async def fetch_stop_details_limited(session, stop_id, sem):
    """Fetch stop details with concurrency limit."""
    async with sem:
        if await db_get_stop(stop_id):
            logging.debug(f"Stop {stop_id} already in DB, skipping.")
            return
        await fetch_stop_details(session, stop_id)


async def fetch_all_stops_concurrent(session, stop_ids):
    sem = asyncio.Semaphore(CONCURRENT_REQUESTS)
    tasks = [fetch_stop_details_limited(session, stop_id, sem) for stop_id in stop_ids]
    await asyncio.gather(*tasks)


async def fetch_route_details_limited(session, route_id, sem):
    """Fetch route directions with concurrency limit."""
    async with sem:
        if await db_get_directions_for_route(route_id):
            logging.debug(f"Route {route_id} directions already in DB, skipping.")
            return
        await fetch_route_details(session, route_id)


async def fetch_all_routes_concurrent(session, route_ids):
    sem = asyncio.Semaphore(CONCURRENT_REQUESTS)
    tasks = [
        fetch_route_details_limited(session, route_id, sem) for route_id in route_ids
    ]
    await asyncio.gather(*tasks)


# -----------------------------------------------------------
# Main loader
# -----------------------------------------------------------
async def load_stcp_gtfs(force_refresh: bool = False):
    """Download GTFS ZIP, parse routes and stops, and store them in DB."""
    logging.info("Loading STCP GTFS data...")
    await init_db()

    if force_refresh:
        logging.info("Force refresh requested, clearing cache...")
        await db_clear()

    # Download GTFS ZIP file
    async with aiohttp.ClientSession() as session:
        resp = await session.get(GTFS_STCP_URL)
        if resp.status != 200:
            logging.error(f"Failed to fetch GTFS data (status {resp.status})")
            raise HTTPException(status_code=500, detail="Cannot fetch STCP GTFS")
        content = await resp.read()

    routes, stops = [], []
    # Extract ZIP content
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        with z.open("routes.txt") as f:
            routes = [
                row for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
            ]
        with z.open("stops.txt") as f:
            stops = [
                row for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
            ]
    logging.info(f"Parsed {len(routes)} routes and {len(stops)} stops from GTFS.")

    # Save routes and stops to DB
    for r in routes:
        await db_save_route(r)
    for s in stops:
        await db_save_stop(s)

    # Fetch route directions and stop details concurrently
    async with aiohttp.ClientSession() as session:
        route_ids = [r["route_id"] for r in routes]
        stop_ids = [s["stop_id"] for s in stops]

        await fetch_all_routes_concurrent(session, route_ids)
        await fetch_all_stops_concurrent(session, stop_ids)

    logging.info("STCP GTFS data successfully loaded and cached.")


# -----------------------------------------------------------
# Force refresh wrapper
# -----------------------------------------------------------
async def refresh_stcp_data():
    """Force refresh GTFS data (clears cache and reloads everything)."""
    logging.info("Refreshing STCP GTFS data...")
    await load_stcp_gtfs(force_refresh=True)
