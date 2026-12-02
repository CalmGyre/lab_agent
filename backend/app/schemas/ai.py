from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


class KbFileItem(BaseModel):
    name: str
    size: int
    updated_at: str
