from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
# Enable CORS so your frontend can make requests to this API
CORS(app)

# Sample data
sample_items = [
    {"id": 1, "name": "Series 3200 Laptop", "price": 1299.99, "image": "/resources/series-3200-laptop.jpg"},
    {"id": 2, "name": "ZPhone Generation 4", "price": 959.99 "image": "/resources/zphone-gen-4.jpg"},
    {"id": 3, "name": "QWERTY Gaming Desktop", "price": 1709.99 "image": "/resources/qwerty-desktop.jpg"},
    {"id": 4, "name": "Robco Robot Assistant", "price": 7999.99 "image": "/resources/robco-assistant.jpg"},
    {"id": 5, "name": "Cortado Thought-Pod Business Laptop", "price": 1059.99 "image": "/resources/cortado-thought.jpg"},
    {"id": 6, "name": "Sungsam Nebula Smart Phone", "price": 359.89 "image": "/resources/sungsam-nebula.jpg"}
]

# Basic GET route returning JSON
@app.route("/api/data", methods=["GET"])
def get_data():
    return jsonify({
        "status": "success",
        "items": sample_items
    }), 200

if __name__ == "__main__":
    # Runs on http://127.0.0.1:5000
    app.run(debug=True, port=5000)
