import json
import os
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from azure.storage.blob import BlobServiceClient

load_dotenv()

app = Flask(__name__, static_url_path='/resources', static_folder='resources')
CORS(app)

CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
BLOB_NAME = os.getenv("BLOB_NAME")  

if not CONNECTION_STRING:
  raise ValueError(
      "CONNECTION_STRING is missing. Check your environment variables or .env"
      " file."
  )
blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)


@app.route("/api/data", methods=["GET"])
def get_data():
    try:
        blob_client = blob_service_client.get_blob_client(
            container=CONTAINER_NAME, 
            blob=BLOB_NAME
        )
        
        blob_bytes = blob_client.download_blob().readall()
        raw_data = json.loads(blob_bytes.decode("utf-8"))

        return jsonify({
            "status": "success",
            "items": raw_data["sample_items"]
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug_mode = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug_mode, port=port)

