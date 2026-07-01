from sqlalchemy.orm import Session
from fastapi import HTTPException, status

try:
    from .repository import UserRepository
    from .schemas import UserCreate, UserUpdate, UserDeleteRequest
except ImportError:  # pragma: no cover
    from repository import UserRepository
    from schemas import UserCreate, UserUpdate, UserDeleteRequest

class UserService:
    @staticmethod
    def add_user(db: Session, user_data: UserCreate):
        # Business Rule: Email and Phone must be unique
        existing_user = UserRepository.get_user_by_unique_fields(
            db, email=user_data.email, phone=user_data.phone
        )
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email or phone number already exists."
            )
        return UserRepository.create_user(db, user_data)

    @staticmethod
    def delete_users(db: Session, request: UserDeleteRequest):
        matched_users = UserRepository.find_user_by_any_identifier(db, request.identifier)
        if not matched_users:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=f"No user found matching: '{request.identifier}'"
            )
        
        # Safe Guard: Agar name ya city match hone par multiple users milain
        if len(matched_users) > 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Multiple users found with identifier '{request.identifier}'. Please delete using unique Email or Phone."
            )
            
        UserRepository.delete_user(db, matched_users[0])
        return {"message": "User successfully deleted."}

    @staticmethod
    def update_user(db: Session, update_data: UserUpdate):
        matched_users = UserRepository.find_user_by_any_identifier(db, update_data.identifier)
        if not matched_users:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User target '{update_data.identifier}' not found."
            )
        
        # Safe Guard: Name unique nahi hai, isliye amiguity se bachne ke liye block karenge
        if len(matched_users) > 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Multiple users found named '{update_data.identifier}'. Please specify the user using their unique Email or Phone."
            )
            
        user_to_update = matched_users[0]
        update_dict = update_data.model_dump(exclude_unset=True, exclude={"identifier"})
        
        for key, value in update_dict.items():
            setattr(user_to_update, key, value)
            
        UserRepository.save_changes(db)
        return user_to_update