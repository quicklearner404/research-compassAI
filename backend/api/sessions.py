import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.auth import CurrentUser, get_current_user
from backend.core.security import RateLimiter, rate_limit
from backend.dependencies import get_db
from backend.schemas.chat import ChatRequest, ChatResponse
from backend.schemas.message import MessageResponse
from backend.schemas.session import SessionCreate, SessionResponse
from backend.services.chat_service import ChatService
from backend.services.message_service import MessageService
from backend.services.session_service import SessionService
from config import CHAT_RATE_LIMIT_PER_MINUTE

logger = logging.getLogger(__name__)

# Every route requires a signed-in user. A session owned by someone else
# answers 404, exactly like one that does not exist, so ids cannot be probed.
router = APIRouter(
    prefix="/sessions",
    tags=["Sessions"],
    dependencies=[Depends(get_current_user)],
)

session_service = SessionService()
message_service = MessageService()
chat_service = ChatService()

chat_limiter = RateLimiter(limit=CHAT_RATE_LIMIT_PER_MINUTE, window=60)

SESSION_NOT_FOUND = HTTPException(status_code=404, detail="Session not found")


@router.get("/", response_model=list[SessionResponse])
def get_sessions(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return session_service.get_all(db, user.uid)


@router.post("/", response_model=SessionResponse)
def create_session(
    session: SessionCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return session_service.create(db=db, title=session.title, user_id=user.uid)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    session = session_service.get(db=db, session_id=session_id, user_id=user.uid)
    if session is None:
        raise SESSION_NOT_FOUND
    return session


@router.get("/{session_id}/messages", response_model=list[MessageResponse])
def get_messages(
    session_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    try:
        return message_service.get_by_session(db=db, session_id=session_id, user_id=user.uid)
    except ValueError:
        raise SESSION_NOT_FOUND from None


@router.post(
    "/{session_id}/chat",
    response_model=ChatResponse,
    dependencies=[Depends(rate_limit(chat_limiter, "chat"))],
)
def chat(
    session_id: int,
    request: ChatRequest,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    try:
        return chat_service.chat(
            session_id=session_id,
            query=request.query,
            db=db,
            user_id=user.uid,
        )
    except ValueError:
        raise SESSION_NOT_FOUND from None
    except Exception:
        logger.exception("Chat request failed for session %s", session_id)
        raise HTTPException(status_code=500, detail="Failed to generate response.") from None
