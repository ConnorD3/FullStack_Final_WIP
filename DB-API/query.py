import json
import os
import aioodbc
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SQL_CONN_STR = (
    "Driver={ODBC Driver 18 for SQL Server};"
    "Server=tcp:dbserverbest.database.windows.net,1433;"
    "Database=free-sql-db-2071440;"
    "Uid=azureuser;"
    "Pwd=password123!;"
    "Encrypt=yes;"
    "TrustServerCertificate=no;"
    "Connection Timeout=90;"
)

from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

async def insert_event(msg_id: str, payload: dict | list) -> None:
    """Inserts consumed Service Bus order data into Orders and OrderItems."""
    # Check if payload is directly a list of item dicts (has 'name' and 'quantity')
    if isinstance(payload, list) and payload and "name" in payload[0]:
        orders = [
            {
                "order_id": msg_id,
                "total_price": sum(float(item.get("sumPrice", 0.0)) for item in payload),
                "timestamp": None,
                "items": payload,
            }
        ]
    else:
        orders = payload if isinstance(payload, list) else [payload]

    check_order_query = "SELECT 1 FROM Orders WHERE OrderId = ?"

    insert_order_query = """
    INSERT INTO Orders (OrderId, Cost, OrderTimestamp)
    VALUES (?, ?, ?)
    """

    get_item_id_query = "SELECT ItemId FROM Items WHERE ItemName = ?"

    insert_item_query = """
    INSERT INTO Items (ItemName)
    OUTPUT INSERTED.ItemId
    VALUES (?)
    """

    insert_order_item_query = """
    INSERT INTO OrderItems (OrderId, ItemId, Quantity)
    VALUES (?, ?, ?)
    """

    async with aioodbc.connect(dsn=SQL_CONN_STR, autocommit=False) as conn:
        async with conn.cursor() as cursor:
            try:
                for order in orders:
                    order_id = str(order.get("order_id", msg_id))
                    total_price = float(order.get("total_price", 0.0))

                    raw_ts = order.get("timestamp")
                    order_ts = (
                        datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S")
                        if raw_ts
                        else datetime.now(timezone.utc).replace(tzinfo=None)
                    )

                    items = order.get("items", [])

                    # 1. Idempotency check
                    await cursor.execute(check_order_query, (order_id,))
                    if await cursor.fetchone():
                        continue

                    # 2. Insert parent order
                    await cursor.execute(
                        insert_order_query, (order_id, total_price, order_ts)
                    )

                    # 3. Resolve ItemId and insert into OrderItems
                    for item in items:
                        item_name = item["name"]
                        quantity = int(item.get("quantity", 1))

                        await cursor.execute(get_item_id_query, (item_name,))
                        row = await cursor.fetchone()

                        if row:
                            item_id = row[0]
                        else:
                            await cursor.execute(insert_item_query, (item_name,))
                            new_row = await cursor.fetchone()
                            item_id = new_row[0]

                        await cursor.execute(
                            insert_order_item_query, (order_id, item_id, quantity)
                        )

                await conn.commit()
                logger.info(f"Successfully inserted order {order_id} with {len(items)} item lines.")
            except Exception:
                await conn.rollback()
                raise

# fetch orders that are awaiting approval
async def get_unapproved_orders() -> list[dict]:
    query = """
    SELECT 
        oi.OrderId, 
        STRING_AGG(i.ItemName, ', ') AS items, 
        o.IsApproved
    FROM OrderItems AS oi
    INNER JOIN Items AS i ON oi.ItemId = i.ItemId
    INNER JOIN Orders AS o ON oi.OrderId = o.OrderId
    WHERE o.IsApproved = 0
    GROUP BY oi.OrderId, o.IsApproved
    """

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()
            
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in rows]
            

# Get orders that have been approved by employee
async def get_approved_orders() -> list[dict]:
    query = """
    SELECT 
        oi.OrderId, 
        STRING_AGG(i.ItemName, ', ') AS items, 
        o.IsApproved
    FROM OrderItems AS oi
    INNER JOIN Items AS i ON oi.ItemId = i.ItemId
    INNER JOIN Orders AS o ON oi.OrderId = o.OrderId
    WHERE o.IsApproved = 1
    GROUP BY oi.OrderId, o.IsApproved
    """

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()
             
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

async def approve_order_in_db(order_id: str) -> bool:
    query = "UPDATE Orders SET IsApproved = 1 WHERE OrderId = ?"

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            # Await the query execution
            await cursor.execute(query, (str(order_id),))
            rows_updated = cursor.rowcount

            # Await the commit
            await conn.commit()

            return rows_updated > 0

async def get_total_revenue() -> float:
    query = "SELECT COALESCE(SUM(Cost), 0) AS total_revenue FROM Orders"

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query)
            row = await cursor.fetchone()
            return float(row[0]) if row else 0.0

async def get_items_sold_counts() -> list[dict]:
    query = """
    SELECT 
        i.ItemName, 
        COALESCE(SUM(oi.Quantity), 0) AS total_sold
    FROM OrderItems AS oi
    INNER JOIN Items AS i ON oi.ItemId = i.ItemId
    GROUP BY i.ItemName
    ORDER BY total_sold DESC
    """

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()
            
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

async def get_total_orders() -> int:
    query = "SELECT COUNT(OrderId) AS total_orders FROM Orders"

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query)
            row = await cursor.fetchone()
            return int(row[0]) if row else 0

async def add_item(item_name: str) -> dict:
    query = """
    INSERT INTO Items (ItemName)
    OUTPUT INSERTED.ItemId, INSERTED.ItemName
    VALUES (?)
    """

    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query, (item_name,))
            row = await cursor.fetchone()
            await conn.commit()

            if row:
                return {"ItemId": row[0], "ItemName": row[1]}
            return {}
