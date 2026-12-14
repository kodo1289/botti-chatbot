from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    @field_validator('username', 'password')
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('Поле не может быть пустым')
        return value

class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'

class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class MessageIn(BaseModel):
    session_id: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=500)
    @field_validator('text')
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Введите сообщение')
        return value

class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sender: str
    text: str
    created_at: datetime

class ReplyOut(BaseModel):
    user_message: MessageOut
    bot_message: MessageOut
