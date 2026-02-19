from datetime import datetime
from models import User, ChatHistory, Feedback
from sqlalchemy.orm import Session


def get_or_create_user(session: Session, username: str) -> User:
    """Get existing user or create a new one."""
    user = session.query(User).filter_by(username=username).first()
    if not user:
        user = User(username=username)
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def store_chat(session: Session, user_id: int, messages: list) -> int:
    """Store the entire conversation (Q&A pairs) at once."""
    chat = ChatHistory(
        user_id=user_id,
        messages=messages,
        started_at=datetime.now()
    )
    session.add(chat)
    session.commit()
    return chat.chat_id


def store_feedback(session: Session, user_id: int, chat_id: int, feedback: str):
    fb = Feedback(user_id=user_id, chat_id=chat_id, feedback=feedback)
    session.add(fb)
    session.commit()


def get_last_chats_with_messages(session: Session, user_id: int, limit: int = 5):
    """Return last N chats with all their messages."""
    chats = (
        session.query(ChatHistory)
        .filter_by(user_id=user_id)
        .order_by(ChatHistory.started_at.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(chats))  # oldest first
