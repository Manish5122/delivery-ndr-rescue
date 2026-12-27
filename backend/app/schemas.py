from pydantic import BaseModel, Field
from typing import Optional, Any

class StartConversationRequest(BaseModel):
    awb: str = Field(min_length=3, max_length=64)
    tms_api_key: str = Field(min_length=1)

class CustomerMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

class Message(BaseModel):
    text: str

class ConversationResponse(BaseModel):
    conversation_id: str
    messages: list[Message]

class MessageResponse(BaseModel):
    messages: list[Message]

class Outcome(BaseModel):
    action: str
    data: dict[str, Any] = {}
    status: str = "pending"
