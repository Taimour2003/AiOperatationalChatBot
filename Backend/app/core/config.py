import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = "sqlite:///./users.db"
ALLOWED_ORIGINS = ["http://localhost:3000"]
ADMIN_EMAILS = [
    email.strip().lower()
    for email in os.getenv("ADMIN_EMAILS", "").split(",")
    if email.strip()
]

__all__ = ["DATABASE_URL", "ALLOWED_ORIGINS", "ADMIN_EMAILS"]
