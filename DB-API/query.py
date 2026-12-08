import json
import os
import aioodbc
from dotenv import load_dotenv

load_dotenv()

SQL_CONN_STR = (
    f"DRIVER={{ODBC Driver 18 for SQL Server}};"
    f"SERVER=tcp:{os.getenv('SQL_SERVER')},1433;"
    f"DATABASE={os.getenv('SQL_DATABASE')};"
    f"UID={os.getenv('SQL_USERNAME')};"
    f"PWD={os.getenv('SQL_PASSWORD')};"
    f"Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
)


async def insert_event(message_id: str, payload: dict) -> None:
    """Inserts a processed Service Bus message into Azure SQL."""
    query = "INSERT INTO IncomingEvents (MessageId, Payload) VALUES (?, ?)"
    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query, (message_id, json.dumps(payload)))
        await conn.commit()


async def get_recent_events(limit: int = 50) -> list[dict]:
    """Fetches recent records to serve to your dashboard."""
    query = f"""
        SELECT TOP (?) Id, MessageId, Payload, ProcessedAt 
        FROM IncomingEvents 
        ORDER BY ProcessedAt DESC
    """
    async with aioodbc.connect(dsn=SQL_CONN_STR) as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(query, (limit,))
            rows = await cursor.fetchall()
            return [
                {
                    "id": row.Id,
                    "message_id": row.MessageId,
                    "payload": json.loads(row.Payload),
                    "processed_at": row.ProcessedAt.isoformat(),
                }
                for row in rows
            ]
