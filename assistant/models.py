import sqlalchemy as sa
from sqlalchemy import Column, Integer, Text, String, TIMESTAMP, func, ForeignKey, text
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import JSONB

Base = declarative_base()

class HelpChunk(Base):
    __tablename__ = "help_chunks"
    __table_args__ = (
        sa.UniqueConstraint("content_hash", name="uq_help_chunks_content_hash"),
    )

    id = Column(Integer, primary_key=True)
    heading = Column(Text)
    content = Column(Text)
    images = Column(JSONB)
    embedding = Column(JSONB)

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    content_hash = Column(String(64), nullable=True)

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False)

    chats = relationship("ChatHistory", back_populates="user")
    feedbacks = relationship("Feedback", back_populates="user")


class ChatHistory(Base):
    __tablename__ = "chat_history"

    chat_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)

    messages = Column(JSONB, nullable=False)
    started_at = Column(TIMESTAMP(timezone=True),server_default=func.now(),nullable=False)

    user = relationship("User", back_populates="chats")
    feedbacks = relationship("Feedback", back_populates="chat")


class Feedback(Base):
    __tablename__ = "feedbacks"

    feedback_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    chat_id = Column(Integer, ForeignKey("chat_history.chat_id", ondelete="CASCADE"), nullable=False)
    feedback = Column(Text, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True),server_default=func.now(),nullable=False)

    user = relationship("User", back_populates="feedbacks")
    chat = relationship("ChatHistory", back_populates="feedbacks")


