"""
Life-Sync India - FastAPI Backend
"""
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select
from typing import List, Optional
from pydantic import BaseModel
import os
from dotenv import load_dotenv

from database import get_session, init_db
from models import (
    UserPreferences, Contact, Task, CallLog, TaskStatus
)
from services.voice_agent import handle_inbound_webhook, trigger_call, send_location_sms
from services.navigator import handle_delivery_call

load_dotenv()

app = FastAPI(title="Life-Sync India API", version="1.0.0")

# CORS middleware for React Native
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()


# Pydantic models for request/response
class UserPreferencesUpdate(BaseModel):
    address_guide: str


class ContactCreate(BaseModel):
    name: str
    phone: str
    role: Optional[str] = None


class TaskCreate(BaseModel):
    action: str
    phone_number: Optional[str] = None


class VoiceWebhookRequest(BaseModel):
    from: Optional[str] = None
    caller_number: Optional[str] = None
    transcript: Optional[str] = None
    message: Optional[str] = None
    call_id: Optional[str] = None
    # Add other Vapi.ai webhook fields as needed


# API Routes

@app.get("/")
def root():
    return {"message": "Life-Sync India API", "status": "running"}


@app.get("/api/user/preferences", response_model=UserPreferences)
def get_user_preferences(
    user_id: str = "default",
    session: Session = Depends(get_session)
):
    """Get user preferences"""
    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == user_id)
    ).first()
    
    if not prefs:
        # Create default preferences
        prefs = UserPreferences(user_id=user_id, address_guide="")
        session.add(prefs)
        session.commit()
        session.refresh(prefs)
    
    return prefs


@app.put("/api/user/preferences", response_model=UserPreferences)
def update_user_preferences(
    preferences: UserPreferencesUpdate,
    user_id: str = "default",
    session: Session = Depends(get_session)
):
    """Update user preferences (especially address guide)"""
    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == user_id)
    ).first()
    
    if not prefs:
        prefs = UserPreferences(
            user_id=user_id,
            address_guide=preferences.address_guide
        )
        session.add(prefs)
    else:
        prefs.address_guide = preferences.address_guide
    
    session.commit()
    session.refresh(prefs)
    return prefs


@app.post("/api/contacts", response_model=Contact)
def create_contact(
    contact: ContactCreate,
    session: Session = Depends(get_session)
):
    """Create a new contact"""
    db_contact = Contact(**contact.dict())
    session.add(db_contact)
    session.commit()
    session.refresh(db_contact)
    return db_contact


@app.get("/api/contacts", response_model=List[Contact])
def get_contacts(session: Session = Depends(get_session)):
    """Get all contacts"""
    contacts = session.exec(select(Contact)).all()
    return contacts


@app.post("/api/tasks", response_model=Task)
def create_task(
    task_data: TaskCreate,
    session: Session = Depends(get_session)
):
    """Create a new task and optionally trigger a call"""
    task = Task(
        action=task_data.action,
        status=TaskStatus.PENDING
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    
    # If phone number provided, trigger call
    if task_data.phone_number:
        trigger_call(task_data.phone_number, task_data.action, session)
    
    return task


@app.get("/api/tasks", response_model=List[Task])
def get_tasks(session: Session = Depends(get_session)):
    """Get all tasks"""
    tasks = session.exec(select(Task)).all()
    return tasks


@app.get("/api/call-logs", response_model=List[CallLog])
def get_call_logs(session: Session = Depends(get_session)):
    """Get recent call logs"""
    logs = session.exec(
        select(CallLog).order_by(CallLog.timestamp.desc()).limit(50)
    ).all()
    return logs


@app.post("/api/voice-webhook")
async def voice_webhook(
    request: Request,
    session: Session = Depends(get_session)
):
    """
    Webhook endpoint for Vapi.ai inbound calls.
    This endpoint receives call events from Vapi.ai and handles them.
    """
    try:
        # Get webhook data (Vapi.ai sends JSON)
        webhook_data = await request.json()
        
        # Handle the inbound call
        response = handle_inbound_webhook(webhook_data, session)
        
        return response
    except Exception as e:
        print(f"Error in voice webhook: {e}")
        return {
            "response": "I'm sorry, I'm having trouble. Please try again.",
            "action": "continue",
            "error": str(e)
        }


@app.post("/api/trigger-call")
def api_trigger_call(
    phone_number: str,
    task_description: str,
    session: Session = Depends(get_session)
):
    """API endpoint to trigger an outbound call"""
    result = trigger_call(phone_number, task_description, session)
    return result


@app.post("/api/send-location")
def api_send_location(
    phone_number: str,
    location_pin: Optional[str] = None
):
    """API endpoint to send location via SMS"""
    success = send_location_sms(phone_number, location_pin)
    return {"success": success, "message": "Location SMS sent" if success else "Failed to send SMS"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

