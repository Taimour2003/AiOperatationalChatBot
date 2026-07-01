from pydantic import BaseModel, Field
from typing import Optional

from app.core.types import EmailStr


class UserBase(BaseModel):
    name: Optional[str] = None 
    email: EmailStr
    phone: str
    city: Optional[str] = None


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    identifier: str = Field(..., description="Can be Name, Email, or Phone to find the user")
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    city: Optional[str] = None


class UserDeleteRequest(BaseModel):
    identifier: str = Field(..., description="Can be Name, Email, Phone, or City")


class UserResponse(UserBase):
    id: int

    class Config:
        from_attributes = True
