import aiohttp
import asyncio
import zipfile
import io
import csv
from fastapi import HTTPException
import aiosqlite
from app_cache import Meta

GTFS_STCP_URL = "https://opendata.porto.digital/dataset/5275c986-592c-43f5-8f87-aabbd4e4f3a4/resource/415bf8d5-4c18-40b3-9516-9d9187185ef9/download/gtfs_stcp.zip"
ROUTE_DETAILS_URL = (
    "https://stcp.pt/api/route/{route_id}/stops/direction?direction_id={direction_id}"
)
STOP_DETAILS_URL = "https://stcp.pt/api/stops/{stop_id}"

DB_FILE = "stcp_cache.db"
meta = Meta()


# -----------------------------------------------------------
# Database
# -----------------------------------------------------------
async def init_db():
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


# -----------------------------------------------------------
# DB save helpers
# -----------------------------------------------------------
async def db_save_stop(stop):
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
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(
            "SELECT direction_id FROM route_directions WHERE route_id=?", (route_id,)
        ) as cur:
            return {row[0] for row in await cur.fetchall()}


# -----------------------------------------------------------
# Fetch helpers
# -----------------------------------------------------------
async def fetch_json(session, url):
    async with session.get(url) as resp:
        if resp.status != 200:
            return None
        return await resp.json()


async def fetch_route_details(session, route_id):
    existing_dirs = await db_get_directions_for_route(route_id)
    directions_found = set()

    for direction_id in [0, 1]:
        if direction_id in existing_dirs:
            continue

        data = await fetch_json(session, ROUTE_DETAILS_URL)
        if data and isinstance(data, list):
            for direction in data:
                await db_save_direction(route_id, direction)
                directions_found.add(direction.get("direction_id"))
        await asyncio.sleep(0.5)


async def fetch_stop_details(session, stop_id):
    url = STOP_DETAILS_URL.format(stop_id=stop_id)
    data = await fetch_json(session, url)
    if data:
        await db_save_stop(data)
    await asyncio.sleep(0.5)


# -----------------------------------------------------------
# Clean database
# -----------------------------------------------------------
async def db_clear():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("DELETE FROM routes")
        await db.execute("DELETE FROM stops")
        await db.execute("DELETE FROM route_directions")
        await db.execute("DELETE FROM route_direction_stops")
        await db.commit()


# -----------------------------------------------------------
# Main loader
# -----------------------------------------------------------
async def load_stcp_gtfs(force_refresh: bool = False):
    await init_db()

    if force_refresh:
        await db_clear()
        await meta.set_stcp_routes(None)
        await meta.set_stcp_stops(None)

    async with aiohttp.ClientSession() as session:
        resp = await session.get(GTFS_STCP_URL)
        if resp.status != 200:
            raise HTTPException(status_code=500, detail="Cannot fetch STCP GTFS")
        content = await resp.read()

    routes, stops = [], []
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        with z.open("routes.txt") as f:
            routes = [
                row for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
            ]
        with z.open("stops.txt") as f:
            stops = [
                row for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
            ]

    for r in routes:
        await db_save_route(r)
    for s in stops:
        await db_save_stop(s)

    async with aiohttp.ClientSession() as session:
        for r in routes:
            await fetch_route_details(session, r["route_id"])
        for s in stops:
            await fetch_stop_details(session, s["stop_id"])

    await meta.set_stcp_routes(routes)
    await meta.set_stcp_stops(stops)


# -----------------------------------------------------------
# Force refresh
# -----------------------------------------------------------
async def refresh_stcp_data():
    await load_stcp_gtfs(force_refresh=True)
