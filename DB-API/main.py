import asyncio
import logging
import uuid
import json
import os
from uuid import UUID
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from azure.storage.blob import BlobClient
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

from consumer import run_consumer
from query import get_unapproved_orders, get_approved_orders, approve_order_in_db, get_total_revenue, get_items_sold_counts, get_total_orders, add_item

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

blob_client = BlobClient.from_connection_string(
    conn_str=os.environ["AZURE_STORAGE_CONNECTION_STRING"],
    container_name=os.environ["CONTAINER_NAME"],
    blob_name=os.environ["BLOB_NAME"],
)

class SampleItemCreate(BaseModel):
    name: str
    price: float
    image: str
    description: str

def _append_item_to_blob(item_data: dict) -> dict:
    # 1. Download existing JSON from Azure Blob Storage
    data = json.loads(blob_client.download_blob().readall())
    items = data.setdefault("sample_items", [])

    # 2. Generate the next incremented int ID based on existing IDs in the file
    next_id = max((item.get("id", 0) for item in items), default=0) + 1

    new_record = {
        "id": next_id,
        "name": item_data["name"],
        "price": item_data["price"],
        "image": item_data["image"],
        "description": item_data["description"],
    }

    # 3. Append and re-upload the updated JSON
    items.append(new_record)
    blob_client.upload_blob(json.dumps(data, indent=2), overwrite=True)

    return new_record

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the Service Bus consumer in the background on startup
    consumer_task = asyncio.create_task(run_consumer())
    yield
    # Gracefully cancel the consumer when the API shuts down
    consumer_task.cancel()
    try:
        await consumer_task
    except asyncio.CancelledError:
        logging.info("Service Bus consumer stopped gracefully.")


app = FastAPI(title="Service Bus & Dashboard API", lifespan=lifespan)#PLEASE RE-ADD WHEN THE CONSUMER NEEDS TO BE HERE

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

@app.post("/api/sample-items")
async def create_sample_item(item: SampleItemCreate):
    """Inserts the item name into Azure SQL and appends the full record to sample_items.json."""
    try:
        db_item = await add_item(item.name)
        json_item = await asyncio.to_thread(_append_item_to_blob, item.model_dump())

        return {
            "message": "Item added successfully",
            "db_item": db_item,
            "json_item": json_item,
        }
    except Exception as e:
        logging.error(f"Error adding sample item: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to add item: {str(e)}")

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
