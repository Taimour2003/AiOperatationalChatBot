from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    # fastapi dev may import the module as a top-level file, so make src importable
    current = Path(__file__).resolve().parent
    sys.path.insert(0, str(current))
    sys.path.insert(0, str(current.parent))

try:
    from .database import engine, Base, get_db
    from .schemas import UserCreate, UserUpdate, UserDeleteRequest, UserResponse
    from .service import UserService
except ImportError:  # pragma: no cover
    from database import engine, Base, get_db
    from schemas import UserCreate, UserUpdate, UserDeleteRequest, UserResponse
    from service import UserService

# Generate SQLite tables instantly
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Admin Chatbot Backend Engine")

@app.post("/users/add", response_model=UserResponse, status_code=201)
def handle_add_user(user: UserCreate, db: Session = Depends(get_db)):
    return UserService.add_user(db, user)

@app.put("/users/update", response_model=UserResponse)
def handle_update_user(user: UserUpdate, db: Session = Depends(get_db)):
    return UserService.update_user(db, user)

@app.delete("/users/delete")
def handle_delete_user(request: UserDeleteRequest, db: Session = Depends(get_db)):
    return UserService.delete_users(db, request)