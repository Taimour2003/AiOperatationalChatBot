from pydantic import BaseModel, EmailStr, Field
from typing import Optional

# Base Schema sharing common attributes
class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: str
    city: Optional[str] = None

# For adding a user (All 3 required and validated)
class UserCreate(UserBase):
    pass

# For updating a user (All fields optional, but at least identifier must be sent)
class UserUpdate(BaseModel):
    identifier: str = Field(..., description="Can be Name, Email, or Phone to find the user")
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    city: Optional[str] = None

# For deleting a user
class UserDeleteRequest(BaseModel):
    identifier: str = Field(..., description="Can be Name, Email, Phone, or City")

# Response schema
class UserResponse(UserBase):
    id: int

    class Config:
        from_attributes = True