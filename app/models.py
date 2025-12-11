from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# Модели для данных
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str = "student"


class UserCreate(UserBase):
    password: str


class User(UserBase):
    id: int
    is_active: bool = True
    created_at: datetime

    class Config:
        from_attributes = True


class ArtworkBase(BaseModel):
    title: str
    description: Optional[str] = None


class ArtworkCreate(ArtworkBase):
    student_id: int


class Artwork(ArtworkBase):
    id: int
    image_url: str
    student_id: int
    status: str = "pending"
    created_at: datetime
    likes: int = 0
    views: int = 0
    file_size: Optional[int] = None
    content_type: Optional[str] = None

    class Config:
        from_attributes = True


# Для ответов API
class APIResponse(BaseModel):
    message: str
    data: Optional[dict] = None