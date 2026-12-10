from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime
from dotenv import load_dotenv
from azure.servicebus import ServiceBusClient, ServiceBusMessage
import os
import json
import uuid

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}, allow_headers=["Content-Type"], methods=["GET", "POST", "OPTIONS"])

load_dotenv()

# Load Azure Service Bus settings from environment variables (safe for production)
SERVICE_BUS_CONN_STR = os.getenv("AZURE_SERVICEBUS_CONNECTION_STRING")
QUEUE_NAME = os.getenv("AZURE_SERVICEBUS_QUEUE_NAME")

latest_payload = {
    "timestamp": None,
    "data": []
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BASE_DIR, "orders.json")

def reset_order_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

reset_order_history()

def load_order_history() -> list:
    """Loads existing orders from disk if the file exists."""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def cache_order_history(cart_items: list) -> dict:
    """Appends an incoming order to orders.json so it persists across restarts."""
    history = load_order_history()
    order_entry = {
        "order_id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_price": round(sum(item.get("sumPrice", 0) for item in cart_items), 2),
        "items": cart_items
    }
    history.insert(0, order_entry)

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

    return order_entry

def publish_to_broker(payload: list | dict):
    """Serializes JSON data and pushes it to an Azure Service Bus queue."""
    json_body = json.dumps(payload)

    # Local fallback if Azure credentials aren't configured yet
    if not SERVICE_BUS_CONN_STR:
        print(f"[MOCK BROKER -> {QUEUE_NAME}] Would publish payload: {json_body}")
        return False

    # Connect to Azure Service Bus and send the JSON message
    with ServiceBusClient.from_connection_string(conn_str=SERVICE_BUS_CONN_STR) as client:
        with client.get_queue_sender(queue_name=QUEUE_NAME) as sender:
            message = ServiceBusMessage(
                body=json_body,
                content_type="application/json",
                subject="cart-checkout"
            )
            sender.send_messages(message)
            print(f"[AZURE SERVICE BUS -> {QUEUE_NAME}] Published message successfully.")
            return True


@app.route("/api/cart", methods=["POST", "OPTIONS"])
def receive_cart():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200

    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    cart_items = request.get_json()

    if not isinstance(cart_items, list):
        return jsonify({"error": "Expected a JSON array"}), 400

    latest_payload["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    latest_payload["data"] = cart_items

    cached_order = cache_order_history(cart_items)

    try:
        sent_to_azure = publish_to_broker(cart_items)
    except Exception as e:
        print(f"Broker publish error: {e}")
        return jsonify({"error": "Failed to queue order in message broker"}), 502

    return jsonify({
        "status": "success",
        "items_received": len(cart_items),
        "queued_in_azure": sent_to_azure
    }), 200

@app.route("/view", methods=["GET"])
def view_json():
    formatted_json = json.dumps(latest_payload, indent=4)
    html = """
    <html>
        <head><title>Latest Cart Payload</title></head>
        <body style="font-family: monospace; padding: 20px; background: #1e1e1e; color: #d4d4d4;">
            <h2>Latest JSON Received</h2>
            <p>Refresh this page after sending data from your frontend.</p>
            <pre style="background: #252526; padding: 15px; border-radius: 5px;">{{ payload }}</pre>
        </body>
    </html>
    """
    return render_template_string(html, payload=formatted_json)

@app.route("/history", methods=["GET"])
def view_history():
    history = load_order_history()
    formatted_json = json.dumps(history, indent=4)
    html = """
    <html>
        <head><title>Order History</title></head>
        <body style="font-family: monospace; padding: 20px; background: #1e1e1e; color: #d4d4d4;">
            <h2>Cached Order History ({{ total_orders }} orders)</h2>
            <p>Newest orders appear at the top. | <a href="/view" style="color: #569cd6;">Back to Latest Cart</a></p>
            <pre style="background: #252526; padding: 15px; border-radius: 5px;">{{ payload }}</pre>
        </body>
    </html>
    """
    return render_template_string(html, total_orders=len(history), payload=formatted_json)

if __name__ == "__main__":
    app.run(port=5050, debug=True)
