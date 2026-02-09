"""
Navigation and delivery call handling logic
"""
from typing import Optional, Dict
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize GPT-4o model
llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.3,
    openai_api_key=os.getenv("OPENAI_API_KEY")
)


def detect_delivery_intent(transcript: str) -> Dict[str, any]:
    """
    Detect if the caller is a delivery driver based on transcript.
    Returns dict with 'is_delivery': bool and 'confidence': float
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an AI assistant that detects if a phone caller is a delivery driver.
        
        Look for keywords in Hindi or English:
        - "location", "address", "parcel", "delivery", "kahan aana hai", "kahan hai", 
        - "gali", "road", "landmark", "pata", "location bhejo"
        
        Respond with JSON format:
        {{"is_delivery": true/false, "confidence": 0.0-1.0, "language": "hindi"/"english"/"mixed"}}
        """),
        ("human", "Transcript: {transcript}")
    ])
    
    try:
        chain = prompt | llm
        response = chain.invoke({"transcript": transcript})
        
        # Parse the response (assuming JSON format)
        import json
        # Try to extract JSON from the response
        response_text = response.content if hasattr(response, 'content') else str(response)
        
        # Try to find JSON in the response
        try:
            # Look for JSON object in the response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                result = json.loads(json_str)
                return result
        except:
            pass
        
        # Fallback: simple keyword matching
        transcript_lower = transcript.lower()
        delivery_keywords = [
            "delivery", "parcel", "location", "address", "kahan", 
            "aana", "gali", "road", "landmark", "pata"
        ]
        
        matches = sum(1 for keyword in delivery_keywords if keyword in transcript_lower)
        confidence = min(matches / 3.0, 1.0)
        
        return {
            "is_delivery": confidence > 0.3,
            "confidence": confidence,
            "language": "mixed"
        }
    except Exception as e:
        print(f"Error in detect_delivery_intent: {e}")
        # Fallback to simple detection
        transcript_lower = transcript.lower()
        delivery_keywords = ["delivery", "parcel", "location", "address", "kahan", "aana"]
        matches = sum(1 for keyword in delivery_keywords if keyword in transcript_lower)
        return {
            "is_delivery": matches > 0,
            "confidence": min(matches / 3.0, 1.0),
            "language": "mixed"
        }


def handle_delivery_call(transcript: str, caller_number: str, address_guide: str) -> Dict[str, any]:
    """
    Handle an incoming call from a potential delivery driver.
    
    Args:
        transcript: The conversation transcript so far
        caller_number: Phone number of the caller
        address_guide: The user's Indian-style address guide text
    
    Returns:
        Dict with 'is_delivery', 'response_text', 'should_send_location'
    """
    # Detect if this is a delivery call
    detection_result = detect_delivery_intent(transcript)
    
    if detection_result.get("is_delivery", False):
        # Generate response in Hindi/English mix
        response_prompt = f"""You are a helpful assistant. A delivery driver is asking for directions.
        
        User's address guide: {address_guide}
        
        Respond naturally in Hindi-English mix (Hinglish) like:
        "Haan bhaiya, {address_guide}. Main aapko location pin bhi SMS kar raha hoon."
        
        Keep it friendly and clear. Return ONLY the response text, no explanations."""
        
        try:
            response = llm.invoke([HumanMessage(content=response_prompt)])
            response_text = response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            print(f"Error generating response: {e}")
            response_text = f"Haan bhaiya, {address_guide}. Main aapko location pin bhi SMS kar raha hoon."
        
        return {
            "is_delivery": True,
            "response_text": response_text,
            "should_send_location": True,
            "caller_number": caller_number,
            "confidence": detection_result.get("confidence", 0.5)
        }
    
    return {
        "is_delivery": False,
        "response_text": None,
        "should_send_location": False,
        "confidence": detection_result.get("confidence", 0.0)
    }

