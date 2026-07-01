import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.services.dispatcher import handle_chatbot_message
from app.models.user import UserModel


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


def test_add_user_command_creates_user(db_session):
    response = handle_chatbot_message(
        db_session,
        'can you add the user "john.smith@xyz.com" with phone number "+92332"',
    )

    assert response["action"] == "add"
    saved_user = db_session.query(UserModel).filter(UserModel.email == "john.smith@xyz.com").first()
    assert saved_user is not None
    assert saved_user.phone == "+92332"
    assert saved_user.name == "john"


def test_delete_user_command_removes_user(db_session):
    user = UserModel(name="john", email="john.smith@xyz.com", phone="+92332", city="Lahore")
    db_session.add(user)
    db_session.commit()

    response = handle_chatbot_message(db_session, 'can you remove the user "john.smith@xyz.com"')

    assert response["action"] == "delete"
    saved_user = db_session.query(UserModel).filter(UserModel.email == "john.smith@xyz.com").first()
    assert saved_user is None


def test_update_user_command_updates_city(db_session):
    user = UserModel(name="Samantha", email="samantha@example.com", phone="+111", city="Old City")
    db_session.add(user)
    db_session.commit()

    response = handle_chatbot_message(db_session, 'can you update samanthas city to Cordoba')

    assert response["action"] == "update"
    saved_user = db_session.query(UserModel).filter(UserModel.email == "samantha@example.com").first()
    assert saved_user is not None
    assert saved_user.city == "Cordoba"
