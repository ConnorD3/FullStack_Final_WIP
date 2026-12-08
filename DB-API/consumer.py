import asyncio
import json
import logging
import os
from azure.servicebus import ServiceBusReceiveMode
from azure.servicebus.aio import ServiceBusClient
from query import insert_event

logger = logging.getLogger(__name__)

SB_CONN_STR = os.getenv("SERVICE_BUS_CONNECTION_STR")
QUEUE_NAME = os.getenv("SERVICE_BUS_QUEUE_NAME")


async def run_consumer():
    """Continuously polls Azure Service Bus and writes messages to SQL."""
    logger.info(f"Starting Service Bus consumer for queue: {QUEUE_NAME}")

    async with ServiceBusClient.from_connection_string(conn_str=SB_CONN_STR) as client:
        receiver = client.get_queue_receiver(
            queue_name=QUEUE_NAME,
            receive_mode=ServiceBusReceiveMode.PEEK_LOCK,
        )
        async with receiver:
            while True:
                try:
                    messages = await receiver.receive_messages(
                        max_message_count=10, max_wait_time=5
                    )
                    for msg in messages:
                        msg_id = str(msg.message_id)
                        try:
                            raw_body = b"".join([b async for b in msg.body]).decode("utf-8")
                            payload = json.loads(raw_body)

                            await insert_event(msg_id, payload)
                            await receiver.complete_message(msg)
                            logger.info(f"Processed message: {msg_id}")

                        except json.JSONDecodeError as je:
                            logger.error(f"Invalid JSON in {msg_id}: {je}")
                            await receiver.dead_letter_message(msg, reason="InvalidJSON")
                        except Exception as db_err:
                            logger.error(f"Failed processing {msg_id}: {db_err}")
                            await receiver.abandon_message(msg)

                except asyncio.CancelledError:
                    logger.info("Consumer task cancelled. Shutting down cleanly...")
                    break
                except Exception as ex:
                    logger.error(f"Service Bus loop error: {ex}")
                    await asyncio.sleep(5) 
