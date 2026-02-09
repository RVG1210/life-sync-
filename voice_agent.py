"""
Voice agent service for handling outbound and inbound calls via Vapi.ai
"""
from typing import Optional, Dict, List
from models import Task, CallLog, UserPreferences, TaskStatus
from sqlmodel import Session, select
from services.navigator import handle_delivery_call
from twilio.rest import Client
import os
from dotenv import load_dotenv
import json

load_dotenv()

# Initialize Twilio client
twilio_client = Client(
    os.getenv("TWILIO_ACCOUNT_SID"),
    os.getenv("TWILIO_AUTH_TOKEN")
)

VAPI_API_KEY = os.getenv("VAPI_API_KEY")
VAPI_BASE_URL = "https://api.vapi.ai"


def send_location_sms(phone_number: str, location_pin: Optional[str] = None):
    """
    Send location pin via SMS using Twilio.
    If location_pin is None, sends a generic message asking user to share location.
    """
    try:
        twilio_phone = os.getenv("TWILIO_PHONE_NUMBER")
        
        if not twilio_phone:
            print("Warning: TWILIO_PHONE_NUMBER not set")
            return False
        
        # If no location pin provided, send a message asking for location share
        if not location_pin:
            message_body = "Namaste! Please share your location via Google Maps so I can guide you better."
        else:
            message_body = f"Namaste! Here's the location: {location_pin}"
        
        message = twilio_client.messages.create(
            body=message_body,
            from_=twilio_phone,
            to=phone_number
        )
        
        print(f"Location SMS sent to {phone_number}: {message.sid}")
        return True
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return False


def trigger_call(phone_number: str, task_description: str, db: Session) -> Dict[str, any]:
    """
    Trigger an outbound call via Vapi.ai to execute a task.
    
    Args:
        phone_number: Target phone number
        task_description: Description of the task (e.g., "Book a table for 2 at 7 PM")
        db: Database session
    
    Returns:
        Dict with call status and details
    """
    try:
        import requests
        
        # Create task record
        task = Task(
            action=task_description,
            status=TaskStatus.IN_PROGRESS,
            time=None
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # Prepare Vapi.ai call request
        # Note: This is a placeholder - actual Vapi.ai API structure may vary
        headers = {
            "Authorization": f"Bearer {VAPI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "phoneNumberId": phone_number,
            "assistantId": os.getenv("VAPI_ASSISTANT_ID"),  # You'll need to create this in Vapi.ai
            "customer": {
                "number": phone_number
            },
            "metadata": {
                "task_id": task.id,
                "task_description": task_description
            }
        }
        
        # Make API call to Vapi.ai
        # response = requests.post(
        #     f"{VAPI_BASE_URL}/call",
        #     headers=headers,
        #     json=payload
        # )
        
        # For now, return mock response (uncomment above when Vapi.ai is configured)
        print(f"Would trigger call to {phone_number} for task: {task_description}")
        
        # Log the call
        call_log = CallLog(
            caller_number=phone_number,
            call_type="outbound",
            purpose="task_execution",
            status="initiated"
        )
        db.add(call_log)
        db.commit()
        
        return {
            "success": True,
            "task_id": task.id,
            "message": "Call initiated successfully"
        }
        
    except Exception as e:
        print(f"Error triggering call: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def handle_inbound_webhook(webhook_data: Dict, db: Session) -> Dict[str, any]:
    """
    Handle inbound call webhook from Vapi.ai.
    
    Args:
        webhook_data: Webhook payload from Vapi.ai
        db: Database session
    
    Returns:
        Response dict for Vapi.ai
    """
    try:
        caller_number = webhook_data.get("from") or webhook_data.get("caller_number")
        transcript = webhook_data.get("transcript", "")
        message = webhook_data.get("message", "")
        call_id = webhook_data.get("call_id")
        
        # Get user preferences (address guide)
        user_prefs = db.exec(
            select(UserPreferences).where(UserPreferences.user_id == "default")
        ).first()
        
        if not user_prefs:
            # Create default preferences
            user_prefs = UserPreferences(
                user_id="default",
                address_guide="Please set your address guide in settings"
            )
            db.add(user_prefs)
            db.commit()
            db.refresh(user_prefs)
        
        address_guide = user_prefs.address_guide
        
        # Check if this is a known contact
        from models import Contact
        known_contact = db.exec(
            select(Contact).where(Contact.phone == caller_number)
        ).first()
        
        # If unknown number, activate gatekeeper mode
        if not known_contact:
            # Handle as potential delivery/spam call
            delivery_result = handle_delivery_call(
                transcript=transcript or message,
                caller_number=caller_number,
                address_guide=address_guide
            )
            
            # Log the call
            call_log = CallLog(
                caller_number=caller_number,
                call_type="inbound",
                purpose="delivery" if delivery_result["is_delivery"] else "unknown",
                transcript=transcript or message,
                status="handled"
            )
            db.add(call_log)
            db.commit()
            
            if delivery_result["is_delivery"]:
                # Send location SMS if needed
                if delivery_result.get("should_send_location"):
                    send_location_sms(caller_number)
                
                # Return response for Vapi.ai to speak
                return {
                    "response": delivery_result["response_text"],
                    "action": "continue",
                    "metadata": {
                        "is_delivery": True,
                        "caller_number": caller_number
                    }
                }
        
        # For known contacts or non-delivery calls, use default assistant behavior
        return {
            "response": "Hello! How can I help you today?",
            "action": "continue"
        }
        
    except Exception as e:
        print(f"Error handling inbound webhook: {e}")
        return {
            "response": "I'm sorry, I'm having trouble understanding. Could you please repeat?",
            "action": "continue",
            "error": str(e)
        }

