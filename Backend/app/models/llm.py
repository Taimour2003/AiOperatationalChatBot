from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ActionEnum(str, Enum):
    ADD = "add"
    UPDATE = "update"
    DELETE = "delete"
    UNKNOWN = "unknown"


class IdentifierModel(BaseModel):
    email: Optional[str] = Field(None, description="The email address used to identify the target")
    phone: Optional[str] = Field(None, description="The phone number used to identify the target")
    name: Optional[str] = Field(None, description="The name used to identify the target")
    city: Optional[str] = Field(None, description="The city used to identify the target")


class DataModel(BaseModel):
    name: Optional[str] = Field(None, description="The name of the user")
    email: Optional[str] = Field(None, description="The email address extracted")
    phone: Optional[str] = Field(None, description="The phone number extracted")
    city: Optional[str] = Field(None, description="The city name extracted")


class ExtractedIntentSchema(BaseModel):
    action: ActionEnum = Field(..., description="The detected operation: add, update, or delete")
    identifier: IdentifierModel = Field(default_factory=IdentifierModel, description="The identifier object for the target")
    data: DataModel = Field(default_factory=DataModel, description="The user data object")
    update_field: Optional[str] = Field(None, description="The field to update for an update request")
    update_value: Optional[str] = Field(None, description="The new value for the field being updated")
    missing_fields: List[str] = Field(default_factory=list, description="Any missing required fields for an add request")


__all__ = ["ActionEnum", "IdentifierModel", "DataModel", "ExtractedIntentSchema"]
