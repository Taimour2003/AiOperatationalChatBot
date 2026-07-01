from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.types import EmailStr
from app.database import get_db, init_db
from app.models import UserModel
from app.dispatcher import handle_chatbot_message

app = FastAPI(title="Admin Chatbot API", version="1.0.0")

ALLOWED_ADMINS = ["admin@wpbrigade.com", "manager@wpbrigade.com", "testadmin@gmail.com"]


@app.on_event("startup")
def on_startup():
    init_db()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    email: EmailStr


class ChatRequest(BaseModel):
    message: str


@app.post("/api/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    if request.email.strip().lower() not in [email.lower() for email in ALLOWED_ADMINS]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access denied. This email does not have Admin privileges.",
        )

    user = db.query(UserModel).filter(UserModel.email == request.email.strip()).first()
    admin_name = user.name if user else "Admin"

    return {"success": True, "message": f"Welcome back, {admin_name}!"}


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


@app.get("/")
def root():
    return {"status": "Admin Chatbot API is running 🚀"}
