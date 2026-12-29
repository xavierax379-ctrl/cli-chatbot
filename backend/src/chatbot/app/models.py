"""SQLAlchemy 2.x ORM 模型：会话、消息与回答收藏。

前两张表的既有列与第四次作业的建表语句（db.py 里的 SCHEMA）一致，可以直接读取已有 chat.db；
新增的 `sessions.title` 与 `favorites` 表会在启动时自动补齐，不需要手工迁移。
"""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """声明式基类，所有模型都继承它。"""


class Session(Base):
    """会话表。"""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    # 用户手动设置的名称；空字符串表示未命名，前端回退显示会话 ID
    title: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=text("''")
    )
    created_at: Mapped[str] = mapped_column(Text, server_default=text("(datetime('now'))"))
    updated_at: Mapped[str] = mapped_column(Text, server_default=text("(datetime('now'))"))

    # 一个会话对应多条消息；删会话时 ORM 也会删掉它的消息
    messages: Mapped[list[Message]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Message.id",
    )


class Message(Base):
    """消息表。"""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="ck_messages_role"),
        Index("idx_messages_session", "session_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        Text, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(Text, server_default=text("(datetime('now'))"))

    session: Mapped[Session] = relationship(back_populates="messages")

    # 一条消息最多被收藏一次；删除消息时会一起删掉收藏
    favorite: Mapped[Favorite | None] = relationship(
        back_populates="message",
        cascade="all, delete-orphan",
        uselist=False,
    )


class Favorite(Base):
    """回答收藏表：收藏的是某条 assistant 消息，并记录所属会话。"""

    __tablename__ = "favorites"
    __table_args__ = (Index("idx_favorites_session", "session_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("messages.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    session_id: Mapped[str] = mapped_column(
        Text, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[str] = mapped_column(Text, server_default=text("(datetime('now'))"))

    message: Mapped[Message] = relationship(back_populates="favorite")
