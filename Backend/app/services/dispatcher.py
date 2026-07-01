from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.llm.pipeline import run_intent_pipeline
from app.schemas.llm import ActionEnum
from app.services.user import UserService
from app.schemas.user import UserCreate, UserUpdate, UserDeleteRequest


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


def _detect_multiple_actions(message: str) -> bool:
    """Ek message mein multiple conflicting actions detect karo."""
    msg = message.lower()

    add_present = any(kw in msg for kw in ["add", "create", "insert"])
    delete_present = any(kw in msg for kw in ["delete", "remove", "erase"])
    update_present = any(kw in msg for kw in ["update", "change", "modify", "set"])

    active = sum([add_present, delete_present, update_present])
    return active > 1


def handle_chatbot_message(db: Session, user_natural_language_command: str):

    # Edge Case: Empty / whitespace only message
    if not user_natural_language_command.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty."
        )

    # Edge Case: Multiple actions in one prompt
    if _detect_multiple_actions(user_natural_language_command):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One action at a time please. Try 'add user...', 'delete user...', or 'update user...' as separate commands."
        )

    # Edge Case: LLM service failure
    try:
        pipeline_result = run_intent_pipeline(user_natural_language_command)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is temporarily unavailable. Please try again in a moment."
        )

    if pipeline_result["status"] == "error":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not understand the command. Try: 'add user email@x.com with phone +92300...'"
        )

    ai_data = pipeline_result["data"]
    action = ai_data["action"]

    try:
        if action == ActionEnum.ADD:
            if ai_data.get("missing_fields"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot add user. Missing required fields: {ai_data['missing_fields']}",
                )

            user_payload = ai_data.get("data", {})
            user_dto = UserCreate(
                name=user_payload.get("name"),
                email=user_payload.get("email"),
                phone=user_payload.get("phone"),
                city=user_payload.get("city"),
            )
            db_response = UserService.add_user(db, user_dto)
            return {
                "status": "dispatched",
                "action": "add",
                "result": {
                    "id": db_response.id,
                    "name": db_response.name,
                    "email": db_response.email,
                    "phone": db_response.phone,
                    "city": db_response.city,
                },
            }

        elif action == ActionEnum.UPDATE:
            identifier_string = _get_identifier_string(ai_data.get("identifier", {}))
            update_payload = ai_data.get("data", {})
            update_field = ai_data.get("update_field")
            update_value = ai_data.get("update_value")

            if update_field and update_value:
                update_payload[update_field] = update_value

            update_args = {k: v for k, v in update_payload.items() if v is not None}
            update_dto = UserUpdate(identifier=identifier_string, **update_args)
            db_response = UserService.update_user(db, update_dto)
            return {
                "status": "dispatched",
                "action": "update",
                "result": {
                    "id": db_response.id,
                    "name": db_response.name,
                    "email": db_response.email,
                    "phone": db_response.phone,
                    "city": db_response.city,
                },
            }

        elif action == ActionEnum.DELETE:
            identifier_string = _get_identifier_string(ai_data.get("identifier", {}))
            delete_dto = UserDeleteRequest(identifier=identifier_string)
            db_response = UserService.delete_users(db, delete_dto)
            return {
                "status": "dispatched",
                "action": "delete",
                "result": db_response
            }

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sorry, I couldn't understand what action to perform. Please ask me to add, update, or remove a user.",
            )

    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database execution error during auto-dispatch: {str(e)}",
        )