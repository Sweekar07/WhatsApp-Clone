from pydantic import BaseModel, Field
from typing import Optional, Literal

class ConversationEntry(BaseModel):
    id: str
    name: str
    timestamp: str
    text: str
    wa_id: str
    phone_no: str
    status: Optional[Literal['sent', 'delivered', 'read']] = None

class ChatMessage(BaseModel):
    id: str
    from_: str = Field(alias="from")
    text: str
    timestamp: int
    msg_id: str
    type: Literal["incoming", "outgoing"]
    status: Optional[Literal['sent', 'delivered', 'read']] = None
    status_timestamp: Optional[int] = None

    class Config:
        validate_by_name = True

class SendMessagePayload(BaseModel):
    message_length: int
    text: str

class HealthResponse(BaseModel):
    message: str

class ErrorResponse(BaseModel):
    error: str
