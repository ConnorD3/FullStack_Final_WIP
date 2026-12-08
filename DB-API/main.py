import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from consumer import run_consumer
from query import get_recent_events

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the Service Bus consumer in the background on startup
    consumer_task = asyncio.create_task(run_consumer())
    yield
    # Gracefully cancel the consumer when the API shuts down
    consumer_task.cancel()
    await consumer_task


app = FastAPI(title="Service Bus & Dashboard API", lifespan=lifespan)


@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestrators."""
    return {"status": "healthy"}


@app.get("/api/events")
async def fetch_dashboard_events(limit: int = 50):
    """Endpoint for your frontend dashboard to fetch processed events."""
    try:
        events = await get_recent_events(limit=limit)
        return {"count": len(events), "data": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
