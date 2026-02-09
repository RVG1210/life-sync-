"""
Data models for Life-Sync India
"""
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Relationship
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class UserPreferences(SQLModel, table=True):
    """Stores user preferences including Indian-style address guide"""
    __tablename__ = "user_preferences"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(default="default", index=True)
    address_guide: str = Field(
        default="",
        description="Indian-style address explanation for delivery drivers"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Contact(SQLModel, table=True):
    """Stores contact information"""
    __tablename__ = "contacts"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    phone: str = Field(index=True)
    role: Optional[str] = Field(default=None, description="e.g., 'delivery', 'restaurant', 'friend'")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Task(SQLModel, table=True):
    """Stores tasks/actions to be executed"""
    __tablename__ = "tasks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    action: str = Field(description="The action to be performed")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    time: Optional[datetime] = Field(default=None)
    result: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class CallLog(SQLModel, table=True):
    """Stores call logs for inbound and outbound calls"""
    __tablename__ = "call_logs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    caller_number: str = Field(index=True)
    call_type: str = Field(description="'inbound' or 'outbound'")
    purpose: Optional[str] = Field(default=None, description="e.g., 'delivery', 'booking'")
    transcript: Optional[str] = Field(default=None)
    status: str = Field(default="completed")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

