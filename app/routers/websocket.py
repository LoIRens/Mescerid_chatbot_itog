import json
import uuid
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import User, Session as ChatSession, Message
from app.auth import decode_token
from app.bot_logic import get_bot_response

logger = logging.getLogger("chatbot")

router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/chat")
async def websocket_chat(ws: WebSocket):
    await ws.accept()
    token = ws.query_params.get("token")
    if not token:
        await ws.close(code=4001)
        return

    payload = decode_token(token)
    if not payload:
        await ws.close(code=4001)
        return

    username = payload.get("sub")
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if not user:
            await ws.close(code=4001)
            return

        session_id = uuid.uuid4().hex
        session = ChatSession(session_id=session_id, user_id=user.id)
        db.add(session)
        db.commit()
        db.refresh(session)

        await ws.send_json({"type": "session_created", "session_id": session_id})

        while True:
            data = await ws.receive_text()
            try:
                payload_msg = json.loads(data)
            except json.JSONDecodeError:
                await ws.send_json({"error": "Неверный формат JSON"})
                continue

            text = payload_msg.get("text", "").strip()
            if not text:
                await ws.send_json({"error": "Пустое сообщение"})
                continue

            user_msg = Message(session_id=session.id, sender="user", text=text)
            db.add(user_msg)
            db.flush()

            bot_text = get_bot_response(text)
            bot_msg = Message(session_id=session.id, sender="bot", text=bot_text)
            db.add(bot_msg)
            db.commit()

            await ws.send_json({
                "sender": "bot",
                "text": bot_text,
                "created_at": bot_msg.created_at.isoformat(),
            })
    except WebSocketDisconnect:
        logger.info(f"WebSocket отключён для пользователя {username}")
    finally:
        db.close()