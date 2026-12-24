from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MessageRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=64)
    text: str = Field(..., min_length=1, max_length=2000)


class MessageResponse(BaseModel):
    sender: str
    text: str
    created_at: datetime


class SessionCreate(BaseModel):
    pass


class SessionResponse(BaseModel):
    session_id: str
    created_at: datetime
    user_id: Optional[int] = None

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    session_id: str
    messages: List[MessageResponse]