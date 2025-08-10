import socketio
from fastapi import FastAPI
from config import get_settings

def create_socket_app(fastapi_app: FastAPI) -> socketio.ASGIApp:
    settings = get_settings()
    sio = socketio.AsyncServer(
        async_mode="asgi",
        cors_allowed_origins=settings.cors_allow_origins,
        logger=True,
        engineio_logger=True,
    )

    @sio.event
    async def connect(sid, environ):
        print("Client connected:", sid)

    @sio.event
    async def join_room(sid, data):
        room = data.get("room")
        if room:
            sio.enter_room(sid, room)
            print(f"Client {sid} joined room {room}")

    @sio.event
    async def disconnect(sid):
        print("Client disconnected:", sid)

    socket_app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
    return socket_app, sio
