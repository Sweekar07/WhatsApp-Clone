from datetime import datetime
import os
import socketio
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient

app = FastAPI(title="WhatsApp Clone API", version="1.0.0")

MONGODB_URL = os.getenv("MONGODB_URL", "")

# Create a new client and connect to the server
client = AsyncIOMotorClient(MONGODB_URL)
db = client.whatsapp
messages_collection = db.processed_messages

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Socket.IO setup
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=True,
    engineio_logger=True
)
socket_app = socketio.ASGIApp(sio, other_asgi_app=app)

# Pydantic models
class ConversationEntry(BaseModel):
    id: str
    name: str
    timestamp: str
    text: str
    wa_id: str
    phone_no: str
    status: Optional[str] = None
    
# API Routes
@app.get("/")
async def root():
    return {"message": "WhatsApp Clone API is running"}

@app.get("/ping")
async def test_mongodb_conn():
    # Send a ping to confirm a successful connection
    try:
        client.admin.command('ping')
        db = client.whatsapp
        return {"message": "Pinged your deployment. You successfully connected to MongoDB!"}
    except Exception as e:
        print(e)
        return {"error": "{e}"}

@app.get("/conversations/{chat_id}")
async def get_chat(chat_id: str):
    try:
        pipeline = [
            {"$match": {"metaData.gs_app_id": chat_id}},
            {"$unwind": "$metaData.entry"},
            {"$unwind": "$metaData.entry.changes"},
            {"$unwind": "$metaData.entry.changes.value.messages"},
            {
                "$project": {
                    "_id": 0,
                    "from": "$metaData.entry.changes.value.messages.from",
                    "text": "$metaData.entry.changes.value.messages.text.body",
                    "timestamp": {
                        "$toLong": "$metaData.entry.changes.value.messages.timestamp"
                    },
                    "msg_id":  "$metaData.entry.id",
                    "sender_number": "$metaData.entry.changes.value.metadata.display_phone_number"
                }
            },
            {"$sort": {"timestamp": 1}}
        ]

        messages = []
        async for doc in messages_collection.aggregate(pipeline):
            msg_type = "incoming" if doc["from"] != doc["sender_number"] else "outgoing"
            messages.append({
                "id": f"{chat_id}-{doc['timestamp']}",
                "from": doc["from"],
                "text": doc["text"],
                "timestamp": doc["timestamp"],
                "msg_id": doc["msg_id"],
                "type": msg_type,
                "status": None,
                "status_timestamp": None
            })

        # 2️⃣ For each message, look up status in a separate pipeline
        msg_ids = [m["msg_id"] for m in messages]
        status_pipeline = [
            {
                "$match": {
                    "_id": {"$regex": "-status$"},
                    "metaData.entry.id": {"$in": msg_ids}
                }
            },
            {"$unwind": "$metaData.entry"},
            {"$unwind": "$metaData.entry.changes"},
            {"$unwind": "$metaData.entry.changes.value.statuses"},
            {
                "$project": {
                    "_id": 0,
                    "msg_id": "$metaData.entry.id",
                    "status": "$metaData.entry.changes.value.statuses.status",
                    "status_timestamp": {
                        "$toLong": "$metaData.entry.changes.value.statuses.timestamp"
                    }
                }
            }
        ]

        status_map = {}
        async for status_doc in messages_collection.aggregate(status_pipeline):
            status_map[status_doc["msg_id"]] = {
                "status": status_doc["status"],
                "status_timestamp": status_doc["status_timestamp"]
            }
        print("status map:", status_map)

        # 3️⃣ Merge statuses into messages
        for msg in messages:
            if msg["msg_id"] in status_map:
                msg["status"] = status_map[msg["msg_id"]]["status"]
                msg["status_timestamp"] = status_map[msg["msg_id"]]["status_timestamp"]

        return messages

    except Exception as e:
        print("Exception:", e)
        raise HTTPException(status_code=500, detail="Failed to fetch conversations")
    
@app.post("/conversations/{chat_id}/send")
async def send_message(chat_id: str, payload: dict):
    try:
        print("chat id: ", chat_id)
        print("paylaod: ", payload)
        # # Count existing messages for this conversation
        id_to_search = chat_id.split('-')[0] + '-msg' + str(payload['message_length']) + '-api'
        print("id to search:", id_to_search)

        existing_doc = await messages_collection.find_one({"_id": id_to_search})
        current_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        current_timestamp = str(int(datetime.now().timestamp()))

        if existing_doc:
            existing_doc["payload_type"] = existing_doc["payload_type"] + '_mongo_insert'
            existing_doc["_id"] = chat_id.split('-')[0] + '-msg' + str(payload['message_length'] + 1) + '-api'
            existing_doc["metaData"]["entry"][0]["changes"][0]["value"]["messages"][0]["timestamp"] = current_timestamp
            existing_doc["metaData"]["entry"][0]["changes"][0]["value"]["messages"][0]["text"]["body"] =  payload["text"]
            existing_doc["metaData"]["entry"][0]["id"] = str(int(existing_doc["metaData"]["entry"][0]["id"]) + 1)
            existing_doc["createdAt"] = current_dt
            existing_doc["startedAt"] = current_dt
            existing_doc["completedAt"] = current_dt
            print("Document found:", existing_doc)
        else:
            print("No document found with this _id")

        # Save to Mongo
        await messages_collection.insert_one(existing_doc)

        # Emit the new message to all connected clients
        await sio.emit("new_message", {
            "id": chat_id,
            "from": "918329446654",
            "text": payload["text"],
            "timestamp": current_timestamp,
            "type": "outgoing",
            "status": "sent"
        }, room=chat_id)

        return {"status": "sent"}
    except Exception as e:
        print("Error sending message:", e)
        raise HTTPException(status_code=500, detail="Failed to send message")

@app.get("/conversations", response_model=List[ConversationEntry], status_code=status.HTTP_200_OK)
async def get_conversations():
    try:
        pipeline = [
            {
                "$sort": {
                    "metaData.entry.0.changes.0.value.messages.0.timestamp": -1
                }
            },
            {
                "$group": {
                    "_id": "$metaData.gs_app_id",
                    "latest_entry": { "$first": "$$ROOT" }
                }
            }
        ]

        pipeline1 = [
            {
                "$sort": {
                    "metaData.entry.0.changes.0.value.statuses.0.timestamp": -1
                }
            },
            {
                "$group": {
                    "_id": "$metaData.gs_app_id",
                    "latest_entry": { "$first": "$$ROOT" }
                }
            }
        ]

        wa_id_to_status = {}
        async for stat in messages_collection.aggregate(pipeline1):
            entry = stat.get("latest_entry", {})
            status_type, status_wa_id = "", ""
            try:
                statuses = entry["metaData"]["entry"][0]["changes"][0]["value"]["statuses"][0]
                status_type = statuses.get("status")
                status_wa_id = entry["metaData"]["entry"][0]["id"]
                if status_wa_id and status_type:
                    wa_id_to_status[status_wa_id] = status_type
            except (KeyError, IndexError, TypeError) as e:
                print("error", e)
                pass  # Gracefully skip malformed entries

        conversations: List[ConversationEntry] = []

        async for conv in messages_collection.aggregate(pipeline):
            entry = conv.get("latest_entry", {})
            gs_app_id = conv.get("_id")

            # Safely extract nested metadata
            name, wa_id, timestamp, text, phone_number = "", "", "", "", ""
            try:
                changes = entry["metaData"]["entry"][0]["changes"][0]["value"]
                contact = changes.get("contacts", [{}])[0]
                name = contact.get("profile", {}).get("name", "")
                wa_id = entry["metaData"]["entry"][0]["id"]
                message = changes.get("messages", [{}])[0]
                timestamp = message.get("timestamp", "")
                text = message.get("text", {}).get("body", "")
                phone_number = contact.get("wa_id", {})
                
                if "statuses" in changes:
                    msg_status = changes.get("statuses")[0].get("status")
                    print("msg status: ", msg_status, "for wa_id: ", wa_id)
            except (KeyError, IndexError, TypeError) as e:
                print("error", e)
                pass  # Gracefully skip malformed entries

            if gs_app_id and name and timestamp and text:
                conversations.append(ConversationEntry(
                    id=gs_app_id,
                    name=name,
                    timestamp=timestamp,
                    text=text,
                    wa_id=wa_id,
                    phone_no=phone_number,
                    status=wa_id_to_status.get(wa_id)
                ))

        return conversations

    except Exception as e:
        print("Exception:", e)
        raise HTTPException(status_code=500, detail="Failed to fetch conversations")

@sio.event
async def connect(sid, environ):
    print("Client connected:", sid)

@sio.event
async def join_room(sid, data):
    room = data["room"]
    sio.enter_room(sid, room)
    print(f"Client {sid} joined room {room}")

@sio.event
async def disconnect(sid):
    print("Client disconnected:", sid)

# Mount Socket.IO app
app.mount("/socket.io", socket_app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)