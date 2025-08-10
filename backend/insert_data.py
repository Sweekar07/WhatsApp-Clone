import os
import json
from pymongo import errors
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi

def main():
    # MongoDB connection URI 
    uri = os.environ.get("MONGODB_URL")

    # Create a new client and connect to the server
    client = MongoClient(uri, server_api=ServerApi('1'))

    # Access the database and collection
    db = client.whatsapp
    collection = db.processed_messages

    folder = r"sample_data"
    documents = []
    failed_files = []

    for file in os.listdir(folder):
        if file.endswith('.json') and 'conversation_1_status_1' not in file:
            file_path = os.path.join(folder, file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    doc = json.load(f)
                    documents.append(doc)
            except (json.JSONDecodeError, OSError) as e:
                print(f"Error reading {file}: {e}")
                failed_files.append(file)

    if documents:
        try:
            result = collection.insert_many(documents)
            print(f"Inserted {len(result.inserted_ids)} documents.")
        except errors.BulkWriteError as bwe:
            print("Bulk write error:", bwe.details)
        except errors.PyMongoError as pme:
            print("MongoDB error:", pme)
    else:
        print("No valid JSON documents found to insert.")

    if failed_files:
        print("Files with errors:")
        for file in failed_files:
            print(f" - {file}")

if __name__ == "__main__":
    main()