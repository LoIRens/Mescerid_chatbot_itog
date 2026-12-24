import uuid
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Session as ChatSession, Message
from app.schemas import MessageRequest, MessageResponse, SessionResponse, HistoryResponse
from app.dependencies import get_current_user
from app.bot_logic import get_bot_response

logger = logging.getLogger("chatbot")

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/session", response_model=SessionResponse, status_code=201)
def create_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session_id = uuid.uuid4().hex
    new_session = ChatSession(session_id=session_id, user_id=current_user.id)
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    logger.info(f"Создана сессия {session_id} для пользователя {current_user.username}")
    return new_session


@router.post("/message", response_model=MessageResponse)
def send_message(
    msg: MessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.session_id == msg.session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена или не принадлежит пользователю")

    if not msg.text.strip():
        raise HTTPException(status_code=400, detail="Сообщение не может быть пустым")

    user_msg = Message(session_id=session.id, sender="user", text=msg.text)
    db.add(user_msg)
    db.flush()

    bot_text = get_bot_response(msg.text)
    bot_msg = Message(session_id=session.id, sender="bot", text=bot_text)
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)

    logger.info(f"Сообщение в сессии {msg.session_id}: user='{msg.text}', bot='{bot_text}'")

    return MessageResponse(
        sender=bot_msg.sender,
        text=bot_msg.text,
        created_at=bot_msg.created_at,
    )


@router.get("/history/{session_id}", response_model=HistoryResponse)
def get_history(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена или недоступна")

    messages = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.created_at)
        .all()
    )
    return HistoryResponse(
        session_id=session_id,
        messages=[
            MessageResponse(sender=m.sender, text=m.text, created_at=m.created_at)
            for m in messages
        ],
    )