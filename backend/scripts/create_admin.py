"""Create the first HELA administrator from a trusted terminal."""

import getpass
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

import app.models  # noqa: F401 - register every model with SQLAlchemy metadata
from app.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.user import User


def main() -> None:
    Base.metadata.create_all(bind=engine)
    username = input("Administrator username: ").strip()
    full_name = input("Administrator full name: ").strip()
    password = getpass.getpass("Strong password (minimum 12 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", username):
        raise SystemExit("Username must be 3-80 characters: letters, numbers, dot, underscore or hyphen.")
    if not full_name or len(password) < 12 or password != confirm:
        raise SystemExit("Full name is required; passwords must match and be at least 12 characters.")
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.role == "super_admin"))
        if existing:
            raise SystemExit("A super administrator already exists. No account was created.")
        if db.scalar(select(User).where(User.username == username)):
            raise SystemExit("That username is already in use.")
        user = User(username=username, full_name=full_name, password_hash=hash_password(password), role="super_admin")
        db.add(user)
        db.commit()
        print(f"Created initial super administrator: {user.username}")


if __name__ == "__main__":
    main()
