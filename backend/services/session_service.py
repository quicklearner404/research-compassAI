from sqlalchemy.orm import Session

from backend.models.session import Session as ResearchSession
from backend.repositories.session_repository import SessionRepository


class SessionService:

    def __init__(self):
        self.repository = SessionRepository()

    def get_all(self, db: Session, user_id: str) -> list[ResearchSession]:
        return self.repository.get_all(db, user_id)

    def get(self, db: Session, session_id: int, user_id: str) -> ResearchSession | None:
        return self.repository.get(db, session_id, user_id)

    def create(self, db: Session, title: str, user_id: str) -> ResearchSession:
        return self.repository.create(db=db, title=title, user_id=user_id)

    def touch(self, db: Session, session: ResearchSession) -> None:
        self.repository.touch(db=db, session=session)

    def update_title(self, db: Session, session: ResearchSession, title: str) -> ResearchSession:
        return self.repository.update_title(db=db, session=session, title=title)
