from fastapi import FastAPI, HTTPException

from stcp.utils import load_stcp_gtfs
from stcp.routes import router as stcp_router
import aiohttp

app = FastAPI()
app.include_router(stcp_router)


@app.on_event("startup")
async def startup_event():
    await load_stcp_gtfs()


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/test")
async def read():
    async with aiohttp.ClientSession() as session:
        resp = await session.get(
            "https://stcp.pt/api/route/704/stops/direction?direction_id=0"
        )
        if resp.status != 200:
            raise HTTPException(status_code=500, detail="Cannot fetch STCP GTFS")
        return await resp.json()
