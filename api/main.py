import logging
import logging

from datetime import datetime
from fastapi import FastAPI,Depends, HTTPException

from stcp.service import STCPDataService, get_stcp_service, initialize_stcp_service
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

# Startup event
@app.on_event("startup")
async def init():
    await initialize_stcp_service()
    logging.info("STCP service initialized.")

# Admin routes for data management
@app.post("/admin/refresh-data")
async def refresh_data(service: STCPDataService = Depends(get_stcp_service)):
    """Force refresh all STCP data."""
    try:
        await service.refresh_data()
        return {"message": "Data refresh completed successfully"}
    except Exception as e:
        logging.error(f"Error refreshing data: {e}")
        raise HTTPException(status_code=500, detail="Failed to refresh data")

# Health check endpoint
@app.get("/healthcheck")
async def health_check(service: STCPDataService = Depends(get_stcp_service)):
    """Health check endpoint."""
    try:
        stats = await service.get_route_direction_stats()
        return stats
    except Exception as e:
        logging.error(f"Error getting direction stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get direction stats")

