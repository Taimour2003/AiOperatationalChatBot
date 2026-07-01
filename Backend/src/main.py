# from fastapi import FastAPI, Depends
# from sqlalchemy.orm import Session
# import sys
# from pathlib import Path

# if __package__ is None or __package__ == "":
#     # fastapi dev may import the module as a top-level file, so make src importable
#     current = Path(__file__).resolve().parent
#     sys.path.insert(0, str(current))
#     sys.path.insert(0, str(current.parent))

# try:
#     from .database import engine, Base, get_db
#     from .schemas import UserCreate, UserUpdate, UserDeleteRequest, UserResponse
#     from .service import UserService
# except ImportError:  # pragma: no cover
#     from database import engine, Base, get_db
#     from schemas import UserCreate, UserUpdate, UserDeleteRequest, UserResponse
#     from service import UserService

# # Generate SQLite tables instantly
# Base.metadata.create_all(bind=engine)

# app = FastAPI(title="Admin Chatbot Backend Engine")

# @app.post("/users/add", response_model=UserResponse, status_code=201)
# def handle_add_user(user: UserCreate, db: Session = Depends(get_db)):
#     return UserService.add_user(db, user)

# @app.put("/users/update", response_model=UserResponse)
# def handle_update_user(user: UserUpdate, db: Session = Depends(get_db)):
#     return UserService.update_user(db, user)

# @app.delete("/users/delete")
# def handle_delete_user(request: UserDeleteRequest, db: Session = Depends(get_db)):
#     return UserService.delete_users(db, request)


from sqlalchemy.orm import Session
from fastapi import HTTPException, status

# Aapki files se modules ka import
from src.LLmIntegration.intentPipeline import run_intent_pipeline
from src.LLmIntegration.schemas import ActionEnum
from src.service import UserService
from src.schemas import UserCreate, UserUpdate, UserDeleteRequest


def _get_identifier_string(identifier_data: dict) -> str:
    if identifier_data.get("email"):
        return identifier_data["email"]
    if identifier_data.get("phone"):
        return identifier_data["phone"]
    if identifier_data.get("name"):
        return identifier_data["name"]
    if identifier_data.get("city"):
        return identifier_data["city"]
    return ""


def handle_chatbot_message(db: Session, user_natural_language_command: str):
    # 1. Fire up LLM Intent Extraction Pipeline
    pipeline_result = run_intent_pipeline(user_natural_language_command)
    
    # 2. Pipeline processing fail ho jaye (e.g., Validation error/JSON structural crash)
    if pipeline_result["status"] == "error":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"AI parsing failed: {pipeline_result['message']}"
        )
        
    # Extrahiert parsed valid data dictionary
    ai_data = pipeline_result["data"]
    action = ai_data["action"]
    
    # 3. ACTION DISPATCHER ENGINE (Sahi service call karne ki logic)
    try:
        if action == ActionEnum.ADD:
            # Check if there are fields missing for creating a user
            if ai_data.get("missing_fields"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot add user. Missing required fields: {ai_data['missing_fields']}"
                )
            # Map nested AI data object to clean Pydantic UserCreate payload
            user_payload = ai_data.get("data", {})
            user_dto = UserCreate(
                name=user_payload.get("name"),
                email=user_payload.get("email"),
                phone=user_payload.get("phone"),
                city=user_payload.get("city")
            )
            db_response = UserService.add_user(db, user_dto)
            return {"status": "dispatched", "action": "add", "result": db_response}
            
        elif action == ActionEnum.UPDATE:
            # Build the identifier and update payload from nested AI response
            identifier_string = _get_identifier_string(ai_data.get("identifier", {}))
            update_payload = ai_data.get("data", {})
            update_field = ai_data.get("update_field")
            update_value = ai_data.get("update_value")

            if update_field and update_value:
                update_payload[update_field] = update_value

            # Only include fields that are actually set, to avoid overwriting with None.
            update_args = {k: v for k, v in update_payload.items() if v is not None}
            update_dto = UserUpdate(identifier=identifier_string, **update_args)
            db_response = UserService.update_user(db, update_dto)
            return {"status": "dispatched", "action": "update", "result": db_response}
            
        elif action == ActionEnum.DELETE:
            identifier_string = _get_identifier_string(ai_data.get("identifier", {}))
            delete_dto = UserDeleteRequest(identifier=identifier_string)
            db_response = UserService.delete_users(db, delete_dto)
            return {"status": "dispatched", "action": "delete", "result": db_response}
            
        else:
            # Unknown command types guard (Unrelated chat)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sorry, I couldn't understand what action to perform. Please ask me to add, update, or remove a user."
            )
            
    except HTTPException as http_err:
        # FastAPI custom error forward kar dein jo handles.py ya user standard trigger ho rahe hain
        raise http_err
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database execution error during auto-dispatch: {str(e)}"
        )