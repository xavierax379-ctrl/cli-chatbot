"""会话存储：SQLAlchemy ORM 实现。

所有会话、消息与收藏的读写都集中在这里，路由只调用这些方法。
一轮对话（用户消息 + 机器人回复）由 append_turn() 在同一个事务里写入，
要么都成功，要么都不写，不会留下半轮对话。
"""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import sessionmaker

from chatbot.app.database import build_engine
from chatbot.app.models import Favorite as FavoriteRow
from chatbot.app.models import Message as MessageRow
from chatbot.app.models import Session as SessionRow
from chatbot.app.schemas import FavoriteItem, Message


class SessionNotFound(KeyError):
    """会话不存在。路由层会把它翻成 HTTP 404。"""


class MessageNotFound(KeyError):
    """消息不存在（或已经随会话被删除）。"""


class NotAssistantMessage(ValueError):
    """只有助手回答可以被收藏。"""


class SessionStore:
    """基于 SQLAlchemy ORM 的会话存储。"""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._engine = build_engine(db_path)
        # expire_on_commit=False：commit 之后对象还能读属性，不用再查一次库
        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)

    # ---------- 写入 ----------

    def get_or_create(self, session_id: str) -> None:
        """会话不存在就创建一个空会话。"""
        with self._session_factory() as db, db.begin():
            if db.get(SessionRow, session_id) is None:
                db.add(SessionRow(id=session_id))

    def create(self) -> str:
        """新建一个空会话并立即落库，返回新 ID。"""
        session_id = f"u{uuid.uuid4().hex[:12]}"
        with self._session_factory() as db, db.begin():
            db.add(SessionRow(id=session_id))
        return session_id

    def append_turn(
        self,
        session_id: str,
        user_content: str,
        assistant_content: str,
    ) -> None:
        """把一轮对话写进同一个事务：要么两条都在，要么一条都没有。"""
        with self._session_factory() as db, db.begin():
            if db.get(SessionRow, session_id) is None:
                db.add(SessionRow(id=session_id))
            db.add(MessageRow(session_id=session_id, role="user", content=user_content))
            db.add(
                MessageRow(
                    session_id=session_id,
                    role="assistant",
                    content=assistant_content,
                )
            )
            db.execute(
                update(SessionRow)
                .where(SessionRow.id == session_id)
                .values(updated_at=func.datetime("now"))
            )

    def clear(self, session_id: str) -> None:
        """清空会话里的消息，但会话本身保留。"""
        with self._session_factory() as db, db.begin():
            if db.get(SessionRow, session_id) is None:
                raise SessionNotFound(session_id)
            db.execute(delete(MessageRow).where(MessageRow.session_id == session_id))

    def delete(self, session_id: str) -> None:
        """删除会话及其全部消息。"""
        with self._session_factory() as db, db.begin():
            row = db.get(SessionRow, session_id)
            if row is None:
                raise SessionNotFound(session_id)
            # 关系上配置了 cascade="all, delete-orphan"，消息会一起删除
            db.delete(row)

    def rename(self, session_id: str, title: str) -> str:
        """手动命名会话，返回去除首尾空白后的名称；空字符串表示恢复默认显示。

        重命名不触碰 updated_at，避免仅因改名改变会话列表顺序。
        """
        title = title.strip()
        with self._session_factory() as db, db.begin():
            row = db.get(SessionRow, session_id)
            if row is None:
                raise SessionNotFound(session_id)
            row.title = title
        return title

    def add_favorite(self, message_id: int) -> tuple[FavoriteItem, bool]:
        """收藏一条助手回答；已收藏时保持幂等，返回 (收藏项, 是否新建)。"""
        with self._session_factory() as db, db.begin():
            message = db.get(MessageRow, message_id)
            if message is None:
                raise MessageNotFound(message_id)
            if message.role != "assistant":
                raise NotAssistantMessage(message_id)

            favorite = db.execute(
                select(FavoriteRow).where(FavoriteRow.message_id == message_id)
            ).scalar_one_or_none()
            created = favorite is None
            if favorite is None:
                favorite = FavoriteRow(
                    message_id=message_id, session_id=message.session_id
                )
                db.add(favorite)
                db.flush()
                db.refresh(favorite)
            return self._favorite_item(db, favorite), created

    def remove_favorite(self, message_id: int) -> None:
        """取消收藏；消息本来未收藏时也视为成功。"""
        with self._session_factory() as db, db.begin():
            db.execute(delete(FavoriteRow).where(FavoriteRow.message_id == message_id))

    # ---------- 读取 ----------

    def exists(self, session_id: str) -> bool:
        with self._session_factory() as db:
            return db.get(SessionRow, session_id) is not None

    def messages(self, session_id: str, keyword: str | None = None) -> list[Message]:
        """按对话顺序返回该会话的消息；传 keyword 时只返回内容包含它的那些。"""
        with self._session_factory() as db:
            if db.get(SessionRow, session_id) is None:
                raise SessionNotFound(session_id)

            favorite_ids = set(
                db.execute(
                    select(FavoriteRow.message_id).where(
                        FavoriteRow.session_id == session_id
                    )
                ).scalars().all()
            )
            stmt = select(MessageRow).where(MessageRow.session_id == session_id)
            if keyword:
                # contains() 编译成 LIKE '%关键词%'；autoescape 会把 % 和 _ 转义成字面量
                stmt = stmt.where(MessageRow.content.contains(keyword, autoescape=True))

            rows = db.execute(stmt.order_by(MessageRow.id)).scalars().all()
            return [
                Message(
                    id=row.id,
                    role=row.role,
                    content=row.content,
                    favorite=row.id in favorite_ids,
                )
                for row in rows
            ]

    def list_favorites(self) -> list[FavoriteItem]:
        """按最近收藏时间倒序返回收藏；同一秒内按收藏 ID 倒序。"""
        with self._session_factory() as db:
            favorites = db.execute(
                select(FavoriteRow).order_by(
                    FavoriteRow.created_at.desc(), FavoriteRow.id.desc()
                )
            ).scalars().all()
            items: list[FavoriteItem] = []
            for favorite in favorites:
                if db.get(MessageRow, favorite.message_id) is None:
                    continue
                items.append(self._favorite_item(db, favorite))
            return items

    def list_sessions(self) -> list[str]:
        """按最近更新时间倒序返回会话 ID；同一秒内按 ID 排序保证结果稳定。"""
        with self._session_factory() as db:
            rows = db.execute(
                select(SessionRow.id).order_by(
                    SessionRow.updated_at.desc(), SessionRow.id.asc()
                )
            ).scalars().all()
            return list(rows)

    def session_titles(self, session_ids: list[str] | None = None) -> dict[str, str]:
        """返回会话名称映射；传 session_ids 时只查这些会话。"""
        with self._session_factory() as db:
            stmt = select(SessionRow.id, SessionRow.title)
            if session_ids is not None:
                if not session_ids:
                    return {}
                stmt = stmt.where(SessionRow.id.in_(session_ids))
            return {session_id: title for session_id, title in db.execute(stmt).all()}

    def close(self) -> None:
        self._engine.dispose()

    @staticmethod
    def _favorite_item(db, favorite: FavoriteRow) -> FavoriteItem:
        """把一个收藏行组装成接口返回结构，并找到它前面的那条用户提问。"""
        message = db.get(MessageRow, favorite.message_id)
        if message is None:
            raise MessageNotFound(favorite.message_id)
        session = db.get(SessionRow, favorite.session_id)
        question = db.execute(
            select(MessageRow.content)
            .where(
                MessageRow.session_id == favorite.session_id,
                MessageRow.id < favorite.message_id,
                MessageRow.role == "user",
            )
            .order_by(MessageRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        return FavoriteItem(
            message_id=favorite.message_id,
            session_id=favorite.session_id,
            session_title=session.title if session is not None else "",
            question=question or "",
            answer=message.content,
            created_at=favorite.created_at,
        )
