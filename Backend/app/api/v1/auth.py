from fastapi import Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.types import EmailStr
from app.models.user import UserModel

ALLOWED_ADMINS = ["admin@wpbrigade.com", "manager@wpbrigade.com", "testadmin@gmail.com"]


class LoginRequest(BaseModel):
    email: EmailStr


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
