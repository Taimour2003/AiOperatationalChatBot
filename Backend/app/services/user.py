import re
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserUpdate, UserDeleteRequest

ALLOWED_UPDATE_FIELDS = {"name", "email", "phone", "city"}
PHONE_REGEX = re.compile(r'^\+?[\d\s\-]{4,20}$')
EMAIL_REGEX = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


class UserService:

    @staticmethod
    def _validate_email(email: str):
        if not EMAIL_REGEX.match(email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid email format: '{email}'"
            )

    @staticmethod
    def _validate_phone(phone: str):
        if not PHONE_REGEX.match(phone):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid phone format: '{phone}'. Use digits, +, spaces, or dashes only."
            )

    @staticmethod
    def add_user(db: Session, user_data: UserCreate):
        # Edge Case: Format validation
        UserService._validate_email(user_data.email)
        UserService._validate_phone(user_data.phone)

        # Edge Case: Duplicate check - email aur phone alag alag check karo
        existing_user = UserRepository.get_user_by_unique_fields(
            db, email=user_data.email, phone=user_data.phone
        )
        if existing_user:
            if existing_user.email == user_data.email:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"User with email '{user_data.email}' already exists."
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"User with phone '{user_data.phone}' already exists."
                )

        return UserRepository.create_user(db, user_data)

    @staticmethod
    def delete_users(db: Session, request: UserDeleteRequest):
        matched_users = UserRepository.find_user_by_any_identifier(
            db, request.identifier
        )

        # Edge Case: User not found
        if not matched_users:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No user found matching: '{request.identifier}'"
            )

        # Edge Case: Multiple users found - list dikhao
        if len(matched_users) > 1:
            user_list = "\n".join(
                [f"{i+1}. {u.name} ({u.email})" for i, u in enumerate(matched_users)]
            )
            raise HTTPException(
                status_code=status.HTTP_300_MULTIPLE_CHOICES,
                detail=f"Multiple users found:\n{user_list}\n\nPlease retry using exact email or phone number."
            )

        deleted_name = matched_users[0].name
        UserRepository.delete_user(db, matched_users[0])
        return {"message": f"User '{deleted_name}' successfully deleted."}

    @staticmethod
    def update_user(db: Session, update_data: UserUpdate):
        matched_users = UserRepository.find_user_by_any_identifier(
            db, update_data.identifier
        )

        # Edge Case: User not found
        if not matched_users:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User '{update_data.identifier}' not found."
            )

        # Edge Case: Multiple users found - list dikhao
        if len(matched_users) > 1:
            user_list = "\n".join(
                [f"{i+1}. {u.name} ({u.email})" for i, u in enumerate(matched_users)]
            )
            raise HTTPException(
                status_code=status.HTTP_300_MULTIPLE_CHOICES,
                detail=f"Multiple users found:\n{user_list}\n\nPlease retry using exact email or phone number."
            )

        user_to_update = matched_users[0]
        update_dict = update_data.model_dump(
            exclude_unset=True, exclude={"identifier"}
        )

        # Edge Case: Invalid field - schema mein exist nahi karta
        invalid_fields = set(update_dict.keys()) - ALLOWED_UPDATE_FIELDS
        if invalid_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot update field(s): {invalid_fields}. Allowed fields: {ALLOWED_UPDATE_FIELDS}"
            )

        # Edge Case: Format validation agar email/phone update ho rahi hai
        if "email" in update_dict:
            UserService._validate_email(update_dict["email"])
        if "phone" in update_dict:
            UserService._validate_phone(update_dict["phone"])

        for key, value in update_dict.items():
            setattr(user_to_update, key, value)

        UserRepository.save_changes(db)
        return user_to_update