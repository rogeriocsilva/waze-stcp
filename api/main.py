import logging

from fastapi import FastAPI

from stcp.utils import load_stcp_gtfs
from stcp.routes import router as stcp_router


app = FastAPI()
app.include_router(stcp_router)


# -----------------------------------------------------------
# Logging configuration
# -----------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,  # set to DEBUG for more verbose logs
    format="%(asctime)s [%(levelname)s] %(message)s",
)


@app.on_event("startup")
async def startup_event():
    await load_stcp_gtfs()

@app.get("/force_refresh")
async def force_refresh():
    await load_stcp_gtfs(force_refresh=True)
    return {"status": "refreshed"}

@app.get("/")
def read_root():
    return {"Hello": "World"}

