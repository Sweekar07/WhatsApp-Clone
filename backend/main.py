from fastapi import FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorCollection
import uvicorn
import os

from config import get_settings
from db import get_messages_collection
from schemas import ConversationEntry, HealthResponse, ErrorResponse, SendMessagePayload, ChatMessage
from services.conversation_service import (
    ping_mongo,
    get_chat_messages,
    send_message_and_clone_from_existing,
    get_conversations as svc_get_conversations
)
from sockets import create_socket_app

settings = get_settings()
app = FastAPI(title=settings.app_name, version=settings.version)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)

# Create Socket.IO and mount
socket_app, sio = create_socket_app(app)
app.mount("/socket.io", socket_app)

@app.get("/", response_model=HealthResponse)
async def root() -> HealthResponse:
    return HealthResponse(message="WhatsApp Clone API is running")

@app.get("/ping", response_model=HealthResponse, responses={500: {"model": ErrorResponse}})
async def test_mongodb_conn(messages_collection: AsyncIOMotorCollection = Depends(get_messages_collection)) -> HealthResponse:
    msg = await ping_mongo(messages_collection)
    return HealthResponse(message=msg)

@app.get(
    "/conversations/{chat_id}",
    response_model=list[ChatMessage],
    responses={500: {"model": ErrorResponse}}
)
async def get_chat(
    chat_id: str,
    messages_collection: AsyncIOMotorCollection = Depends(get_messages_collection)
) -> list[ChatMessage]:
    return await get_chat_messages(messages_collection, chat_id)

@app.post(
    "/conversations/{chat_id}/send",
    responses={
        200: {"description": "Message sent"},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    }
)
async def send_message(
    chat_id: str,
    payload: SendMessagePayload,
    messages_collection: AsyncIOMotorCollection = Depends(get_messages_collection)
):
    result = await send_message_and_clone_from_existing(messages_collection, chat_id, payload)
    # Emit new message via Socket.IO to room = chat_id
    await sio.emit("new_message", result["socket_payload"], room=chat_id)
    return {"status": "sent"}

@app.get(
    "/conversations",
    response_model=list[ConversationEntry],
    status_code=status.HTTP_200_OK,
    responses={500: {"model": ErrorResponse}}
)
async def get_conversations(
    messages_collection: AsyncIOMotorCollection = Depends(get_messages_collection)
) -> list[ConversationEntry]:
    return await svc_get_conversations(messages_collection)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
