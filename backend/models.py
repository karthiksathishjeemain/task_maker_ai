"""
Pydantic models for request/response schemas
"""
from pydantic import BaseModel
from typing import List, Dict, Any

class ChatMessage(BaseModel):
    message: str
    conversation_history: List[Dict[str, str]] = []

class ChatResponse(BaseModel):
    response: str
    actions: List[Dict[str, Any]] = []
