from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.user import UserModel
from app.schemas.user import UserCreate


class UserRepository:
    @staticmethod
    def get_user_by_unique_fields(db: Session, email: str, phone: str):
        return (
            db.query(UserModel)
            .filter(or_(UserModel.email == email, UserModel.phone == phone))
            .first()
        )

    @staticmethod
    def find_user_by_any_identifier(db: Session, token: str):
        return (
            db.query(UserModel)
            .filter(
                or_(
                    UserModel.email == token,
                    UserModel.phone == token,
                    UserModel.name == token,
                    UserModel.city == token,
                )
            )
            .all()
        )

    @staticmethod
    def create_user(db: Session, user_data: UserCreate) -> UserModel:
        db_user = UserModel(**user_data.model_dump())
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    @staticmethod
    def delete_user(db: Session, user: UserModel):
        db.delete(user)
        db.commit()

    @staticmethod
    def save_changes(db: Session):
        db.commit()
