import json
import os
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from azure.storage.blob import BlobServiceClient

# Maps URLs starting with /resources to your local 'resources' folder
app = Flask(__name__, static_url_path='/resources', static_folder='resources')
CORS(app)

load_dotenv()

CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
BLOB_NAME = os.getenv("BLOB_NAME")  # Use "folder/sample_items.json" if nested in virtual directories

if not CONNECTION_STRING:
  raise ValueError(
      "CONNECTION_STRING is missing. Check your environment variables or .env"
      " file."
  )
# Initialize the BlobServiceClient once when the app starts
blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)


@app.route("/api/data", methods=["GET"])
def get_data():
    try:
        # Point directly to the specific container and blob
        blob_client = blob_service_client.get_blob_client(
            container=CONTAINER_NAME, 
            blob=BLOB_NAME
        )
        
        # Download the blob content into memory and decode it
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
    app.run(debug=True, port=5000)

