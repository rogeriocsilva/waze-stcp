from aiocache import Cache
from typing import List, Dict


cache = Cache(Cache.MEMORY, namespace="main")


class Meta:
    def __init__(self):
        pass

    async def get_stcp_stops(self) -> List[Dict] | None:
        return await cache.get("stcp_stops", default=None)

    def set_stcp_stops(self, stops: List[Dict]) -> None:
        return cache.set("stcp_stops", stops, ttl=86400)  # Cache for 1 day

    async def get_stcp_routes(self) -> List[Dict] | None:
        return await cache.get("stcp_routes", default=None)

    def set_stcp_routes(self, routes: List[Dict]) -> None:
        return cache.set("stcp_routes", routes, ttl=86400)  # Cache for 1 day


meta = Meta()
