from sqlalchemy import Column, Integer, String

try:
    from .database import Base
except ImportError:  # pragma: no cover
    from database import Base

class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    phone = Column(String, unique=True, nullable=False, index=True)
    city = Column(String, nullable=False, index=True) 