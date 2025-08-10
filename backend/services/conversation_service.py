from typing import List, Dict, Any
from datetime import datetime

from motor.motor_asyncio import AsyncIOMotorCollection
from fastapi import HTTPException

from schemas import ConversationEntry, ChatMessage, SendMessagePayload

async def ping_mongo(collection: AsyncIOMotorCollection) -> str:
    try:
        await collection.database.client.admin.command("ping")
        return "Pinged your deployment. You successfully connected to MongoDB!"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MongoDB ping failed: {e}") from e

async def get_chat_messages(collection: AsyncIOMotorCollection, chat_id: str) -> List[ChatMessage]:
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
                    "timestamp": {"$toLong": "$metaData.entry.changes.value.messages.timestamp"},
                    "msg_id": "$metaData.entry.id",
                    "sender_number": "$metaData.entry.changes.value.metadata.display_phone_number",
                }
            },
            {"$sort": {"timestamp": 1}},
        ]

        messages: list[Dict[str, Any]] = []
        async for doc in collection.aggregate(pipeline):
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

        msg_ids = [m["msg_id"] for m in messages]
        if not msg_ids:
            return [ChatMessage.parse_obj(m) for m in messages]

        status_pipeline = [
            {"$match": {"_id": {"$regex": "-status$"}, "metaData.entry.id": {"$in": msg_ids}}},
            {"$unwind": "$metaData.entry"},
            {"$unwind": "$metaData.entry.changes"},
            {"$unwind": "$metaData.entry.changes.value.statuses"},
            {
                "$project": {
                    "_id": 0,
                    "msg_id": "$metaData.entry.id",
                    "status": "$metaData.entry.changes.value.statuses.status",
                    "status_timestamp": {"$toLong": "$metaData.entry.changes.value.statuses.timestamp"},
                }
            },
        ]

        status_map: dict[str, dict[str, Any]] = {}
        async for status_doc in collection.aggregate(status_pipeline):
            status_map[status_doc["msg_id"]] = {
                "status": status_doc["status"],
                "status_timestamp": status_doc["status_timestamp"]
            }

        for msg in messages:
            if msg["msg_id"] in status_map:
                msg["status"] = status_map[msg["msg_id"]]["status"]
                msg["status_timestamp"] = status_map[msg["msg_id"]]["status_timestamp"]

        return [ChatMessage.parse_obj(m) for m in messages]

    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to fetch conversations") from e

async def send_message_and_clone_from_existing(collection: AsyncIOMotorCollection, chat_id: str, payload: SendMessagePayload) -> dict:
    try:
        id_to_search = chat_id.split('-')[0] + '-msg' + str(payload.message_length) + '-api'
        existing_doc = await collection.find_one({"_id": id_to_search})
        current_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        current_timestamp = str(int(datetime.now().timestamp()))

        if existing_doc:
            existing_doc["payload_type"] = existing_doc.get("payload_type", "") + "_mongo_insert"
            existing_doc["_id"] = chat_id.split('-')[0] + '-msg' + str(payload.message_length + 1) + '-api'
            existing_doc["metaData"]["entry"][0]["changes"][0]["value"]["messages"][0]["timestamp"] = current_timestamp
            existing_doc["metaData"]["entry"][0]["changes"][0]["value"]["messages"][0]["text"]["body"] = payload.text
            existing_doc["metaData"]["entry"][0]["id"] = str(int(existing_doc["metaData"]["entry"][0]["id"]) + 1)
            existing_doc["createdAt"] = current_dt
            existing_doc["startedAt"] = current_dt
            existing_doc["completedAt"] = current_dt
        else:
            raise HTTPException(status_code=404, detail="No document found with this _id")

        await collection.insert_one(existing_doc)

        return {
            "status": "sent",
            "socket_payload": {
                "id": chat_id,
                "from": "918329446654",
                "text": payload.text,
                "timestamp": current_timestamp,
                "type": "outgoing",
                "status": "sent",
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to send message") from e

async def get_conversations(collection: AsyncIOMotorCollection) -> List[ConversationEntry]:
    try:
        pipeline_latest_msg = [
            {"$sort": {"metaData.entry.0.changes.0.value.messages.0.timestamp": -1}},
            {"$group": {"_id": "$metaData.gs_app_id", "latest_entry": {"$first": "$$ROOT"}}},
        ]

        pipeline_latest_status = [
            {"$sort": {"metaData.entry.0.changes.0.value.statuses.0.timestamp": -1}},
            {"$group": {"_id": "$metaData.gs_app_id", "latest_entry": {"$first": "$$ROOT"}}},
        ]

        wa_id_to_status: dict[str, str] = {}
        async for stat in collection.aggregate(pipeline_latest_status):
            entry = stat.get("latest_entry", {})
            try:
                statuses = entry["metaData"]["entry"][0]["changes"][0]["value"]["statuses"][0]
                status_type = statuses.get("status")
                status_wa_id = entry["metaData"]["entry"][0]["id"]
                if status_wa_id and status_type:
                    wa_id_to_status[status_wa_id] = status_type
            except (KeyError, IndexError, TypeError):
                pass

        conversations: list[ConversationEntry] = []
        async for conv in collection.aggregate(pipeline_latest_msg):
            entry = conv.get("latest_entry", {})
            gs_app_id = conv.get("_id")
            name = wa_id = timestamp = text = ""
            phone_number: str = ""

            try:
                changes = entry["metaData"]["entry"][0]["changes"][0]["value"]
                contact = changes.get("contacts", [{}])[0]
                name = contact.get("profile", {}).get("name", "")
                wa_id = entry["metaData"]["entry"][0]["id"]
                message = changes.get("messages", [{}])[0]
                timestamp = message.get("timestamp", "")
                text = message.get("text", {}).get("body", "")
                phone_number = contact.get("wa_id", "")
            except (KeyError, IndexError, TypeError):
                pass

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
        raise HTTPException(status_code=500, detail="Failed to fetch conversations") from e
