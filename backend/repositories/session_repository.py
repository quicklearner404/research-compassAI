from sqlalchemy.orm import Session

from backend.models.session import Session as ResearchSession
from backend.models.utils import utcnow


class SessionRepository:
    """Every read is scoped to an owner, so one user can never load another's session."""

    def get_all(self, db: Session, user_id: str) -> list[ResearchSession]:
        return (
            db.query(ResearchSession)
            .filter(ResearchSession.user_id == user_id)
            .order_by(ResearchSession.updated_at.desc())
            .all()
        )

    def get(self, db: Session, session_id: int, user_id: str) -> ResearchSession | None:
        return (
            db.query(ResearchSession)
            .filter(
                ResearchSession.id == session_id,
                ResearchSession.user_id == user_id,
            )
            .first()
        )

    def create(self, db: Session, title: str, user_id: str) -> ResearchSession:
        session = ResearchSession(title=title, user_id=user_id)
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def touch(self, db: Session, session: ResearchSession) -> None:
        session.updated_at = utcnow()
        db.commit()
        db.refresh(session)

    def update_title(self, db: Session, session: ResearchSession, title: str) -> ResearchSession:
        session.title = title
        db.add(session)
        db.commit()
        db.refresh(session)
        return session
