import asyncio
import logging
import uuid
from uuid import UUID
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# from consumer import run_consumer
from query import get_unapproved_orders, get_approved_orders, approve_order_in_db, get_total_revenue, get_items_sold_counts, get_total_orders

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


#@asynccontextmanager
#async def lifespan(app: FastAPI):
    # Start the Service Bus consumer in the background on startup
#    consumer_task = asyncio.create_task(run_consumer())
#    yield
    # Gracefully cancel the consumer when the API shuts down
#    consumer_task.cancel()
#    try:
#        await consumer_task
#    except asyncio.CancelledError:
#        logging.info("Service Bus consumer stopped gracefully.")


app = FastAPI(title="Service Bus & Dashboard API")#, lifespan=lifespan)PLEASE RE-ADD WHEN THE CONSUMER NEEDS TO BE HERE

# Enable CORS so your JS frontend can fetch data without browser blocks
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace "*" with your frontend URL (e.g., "http://localhost:3000")
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestrators."""
    return {"status": "healthy"}


@app.get("/api/orders/unapproved")
async def fetch_unapproved_orders():
    """Endpoint for the JS frontend to fetch orders awaiting approval."""
    try:
        orders = await get_unapproved_orders()
        return {"count": len(orders), "data": orders}
    except Exception as e:
        logging.error(f"Error fetching unapproved orders: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch unapproved orders.")


@app.get("/api/orders/approved")
async def fetch_approved_orders():
    """Endpoint for the JS frontend to fetch approved orders."""
    try:
        orders = await get_approved_orders()
        return {"count": len(orders), "data": orders}
    except Exception as e:
        logging.error(f"Error fetching approved orders: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch approved orders.")

@app.patch("/api/orders/approve/{order_id}")
async def approve_order(order_id: UUID):
    try:
        was_updated = await approve_order_in_db(order_id)

        if not was_updated:
            raise HTTPException(status_code=404, detail=f"Order {order_id} not found")

        return {"message": f"Order {order_id} approved successfully"}

    except HTTPException:
        # Re-raise the 404 error so it isn't caught as a 500 error below
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/metrics")
async def get_dashboard_metrics():
    try:
        # Execute all three async queries at the same time
        total_revenue, items_sold, total_orders = await asyncio.gather(
            get_total_revenue(),
            get_items_sold_counts(),
            get_total_orders(),
        )

        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "items_sold": items_sold,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Database error: {str(e)}"
        )
