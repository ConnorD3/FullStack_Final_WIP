import json
import os
import aioodbc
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
        COUNT(oi.ItemId) AS total_sold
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
