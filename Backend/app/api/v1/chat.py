from fastapi import Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.dispatcher import handle_chatbot_message


class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    result = handle_chatbot_message(db, request.message.strip())
    action = result.get("action")
    raw_result = result.get("result", {})

    if hasattr(raw_result, "__dict__"):
        result_data = {
            "id": raw_result.id,
            "name": raw_result.name,
            "email": raw_result.email,
            "phone": raw_result.phone,
            "city": raw_result.city,
        }
    elif isinstance(raw_result, dict):
        result_data = raw_result
    else:
        result_data = {}

    if action == "add":
        message = f"✅ User '{result_data.get('name')}' successfully added."
    elif action == "update":
        message = f"✅ User '{result_data.get('name')}' successfully updated."
    elif action == "delete":
        message = "✅ User successfully deleted."
    else:
        message = "✅ Action completed."

    return {
        "status": "success",
        "action": action,
        "message": message,
        "data": result_data,
    }
