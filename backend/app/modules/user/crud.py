from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.user.models import User


class UserCRUD:
    """Persistence operations for users."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_username(self, username: str) -> User | None:
        """Find one user by exact username."""
        statement = select(User).where(User.username == username)
        return self._db.scalar(statement)

    def get_by_id(self, user_id: int) -> User | None:
        """Find one user by primary key."""
        return self._db.get(User, user_id)

    def create(self, user: User) -> User:
        """Persist and return a new user."""
        self._db.add(user)
        self._db.flush()
        return user

    def commit(self, user: User) -> User:
        """Commit a pending user and reload generated fields."""
        self._db.commit()
        self._db.refresh(user)
        return user
