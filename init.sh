#!/bin/bash
# Initialize and run the FastAPI application with Uvicorn
# Ensure the virtual environment is activated
source api/env/bin/activate

# exec uvicorn api.main:app --host localhost --port 8000 --reload 2>&1 | tee output.log
exec fastapi dev api/main.py 2>&1 | tee output.log