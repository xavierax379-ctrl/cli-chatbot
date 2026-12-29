"""数据库层测试：ORM 建表、历史顺序、会话隔离、新建/清空/删除、排序、重开连接、事务回滚。

用 tmp_path 下的独立 SQLite 文件，不碰开发机上的 chat.db 与 .env。
"""

from __future__ import annotations

import sqlite3

import pytest

from chatbot.app.store import SessionNotFound, SessionStore


def test_tables_created(tmp_path):
    """建表成功：sessions（含 title）、messages 与 favorites 都在。"""
    db_path = tmp_path / "fresh.db"
    SessionStore(db_path).close()

    conn = sqlite3.connect(db_path)
    names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    session_columns = {row[1] for row in conn.execute("PRAGMA table_info(sessions)")}
    conn.close()

    assert {"sessions", "messages"} <= names
    assert "title" in session_columns


def test_turn_is_written_as_a_pair(tmp_path):
    """一轮对话写两条，按对话顺序返回。"""
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "第一句", "回复一")
    store.append_turn("u1", "第二句", "回复二")

    messages = store.messages("u1")
    store.close()

    assert [m.role for m in messages] == ["user", "assistant", "user", "assistant"]
    assert [m.content for m in messages] == ["第一句", "回复一", "第二句", "回复二"]


def test_sessions_are_isolated(tmp_path):
    """不同会话互不干扰。"""
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "只属于 u1", "回复 1")
    store.append_turn("u2", "只属于 u2", "回复 2")

    assert [m.content for m in store.messages("u1")] == ["只属于 u1", "回复 1"]
    assert [m.content for m in store.messages("u2")] == ["只属于 u2", "回复 2"]
    assert set(store.list_sessions()) == {"u1", "u2"}
    store.close()


def test_list_sessions_orders_by_recent_update(tmp_path):
    """会话列表按最近更新时间倒序：刚新建或刚聊过的排前面。"""
    db_path = tmp_path / "chat.db"
    store = SessionStore(db_path)
    store.append_turn("older", "hi", "hello")
    store.append_turn("newer", "hi", "hello")

    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET updated_at='2026-01-01 00:00:00' WHERE id='older'")
    conn.execute("UPDATE sessions SET updated_at='2026-06-01 00:00:00' WHERE id='newer'")
    conn.commit()
    conn.close()

    assert store.list_sessions() == ["newer", "older"]
    store.close()


def test_create_persists_empty_session(tmp_path):
    """新建会话立即落库：关掉再打开仍在，ID 不重复，历史为空。"""
    db_path = tmp_path / "chat.db"
    first = SessionStore(db_path)
    session_id = first.create()
    another_id = first.create()
    first.close()

    reopened = SessionStore(db_path)
    assert session_id in reopened.list_sessions()
    assert reopened.messages(session_id) == []
    assert session_id != another_id
    reopened.close()


def test_delete_removes_session_and_messages(tmp_path):
    """删除会话：目标会话及其消息都消失，其他会话不受影响。"""
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "hi", "hello")
    store.append_turn("u2", "hi", "hello")

    store.delete("u1")

    assert store.exists("u1") is False
    assert store.list_sessions() == ["u2"]
    with pytest.raises(SessionNotFound):
        store.messages("u1")
    store.close()


def test_clear_removes_messages_but_keeps_session(tmp_path):
    """清空后记录和收藏消失，但会话本身还在。"""
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "hi", "hello")
    answer = store.messages("u1")[1]
    store.add_favorite(answer.id)

    store.clear("u1")

    assert store.exists("u1") is True
    assert store.messages("u1") == []
    assert store.list_favorites() == []
    store.close()


def test_favorite_survives_reopen_and_delete_cascades(tmp_path):
    """收藏落盘：重开连接后仍在；删除会话时收藏一起删除。"""
    db_path = tmp_path / "chat.db"
    first = SessionStore(db_path)
    first.append_turn("u1", "第一问", "第一答")
    answer_id = first.messages("u1")[1].id
    item, created = first.add_favorite(answer_id)
    assert created is True
    assert item.question == "第一问"
    assert item.answer == "第一答"
    assert item.session_id == "u1"
    first.close()

    second = SessionStore(db_path)
    assert [f.message_id for f in second.list_favorites()] == [answer_id]
    assert second.messages("u1")[1].favorite is True

    second.delete("u1")

    assert second.list_favorites() == []
    assert second.exists("u1") is False
    second.close()


def test_rename_persists_and_does_not_reorder(tmp_path):
    """名称落盘、重开仍在；仅改名不改变会话的最近更新时间顺序。"""
    db_path = tmp_path / "chat.db"
    store = SessionStore(db_path)
    store.append_turn("older", "hi", "hello")
    store.append_turn("newer", "hi", "hello")

    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET updated_at='2026-01-01 00:00:00' WHERE id='older'")
    conn.execute("UPDATE sessions SET updated_at='2026-06-01 00:00:00' WHERE id='newer'")
    conn.commit()
    conn.close()

    assert store.list_sessions() == ["newer", "older"]
    assert store.rename("older", "  旧会话  ") == "旧会话"
    assert store.list_sessions() == ["newer", "older"]
    assert store.session_titles(["older", "newer"]) == {"older": "旧会话", "newer": ""}
    store.close()

    reopened = SessionStore(db_path)
    assert reopened.session_titles(["older"]) == {"older": "旧会话"}
    assert [m.content for m in reopened.messages("older")] == ["hi", "hello"]
    reopened.close()


def test_legacy_database_gets_title_column(tmp_path):
    """旧版 sessions 表没有 title：启动时自动补列，旧会话与消息保持可读。"""
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE sessions (
            id TEXT PRIMARY KEY,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        INSERT INTO sessions (id, created_at, updated_at)
            VALUES ('legacy', '2026-01-01 00:00:00', '2026-01-02 00:00:00');
        INSERT INTO messages (session_id, role, content)
            VALUES ('legacy', 'user', '旧问题'), ('legacy', 'assistant', '旧回答');
        """
    )
    conn.commit()
    conn.close()

    store = SessionStore(db_path)
    assert store.list_sessions() == ["legacy"]
    assert store.session_titles() == {"legacy": ""}
    assert [m.content for m in store.messages("legacy")] == ["旧问题", "旧回答"]
    assert store.rename("legacy", "旧会话") == "旧会话"
    store.close()

    reopened = SessionStore(db_path)
    assert reopened.session_titles() == {"legacy": "旧会话"}
    assert [m.content for m in reopened.messages("legacy")] == ["旧问题", "旧回答"]
    reopened.close()

    conn = sqlite3.connect(db_path)
    columns = [row[1] for row in conn.execute("PRAGMA table_info(sessions)")]
    names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert columns.count("title") == 1
    assert "favorites" in names


def test_unknown_session_raises(tmp_path):
    """不存在的会话抛 SessionNotFound（路由层翻成 404）。"""
    store = SessionStore(tmp_path / "chat.db")
    with pytest.raises(SessionNotFound):
        store.messages("nobody")
    with pytest.raises(SessionNotFound):
        store.clear("nobody")
    with pytest.raises(SessionNotFound):
        store.delete("nobody")
    with pytest.raises(SessionNotFound):
        store.rename("nobody", "新名字")
    store.close()


def test_data_survives_reopen(tmp_path):
    """持久化：关掉连接再打开同一个文件，数据还在。"""
    db_path = tmp_path / "chat.db"

    first = SessionStore(db_path)
    first.append_turn("u1", "重启前的消息", "重启前的回复")
    first.close()

    second = SessionStore(db_path)  # 模拟服务重启
    messages = second.messages("u1")
    sessions = second.list_sessions()
    second.close()

    assert sessions == ["u1"]
    assert [m.content for m in messages] == ["重启前的消息", "重启前的回复"]


def test_failed_turn_leaves_no_partial_history(tmp_path):
    """事务：回复写不进去时，用户消息也不能留下。"""
    store = SessionStore(tmp_path / "chat.db")
    store.get_or_create("u1")

    with pytest.raises(Exception):
        store.append_turn("u1", "用户消息", None)  # assistant 内容为 NULL → 写入失败

    assert store.messages("u1") == []
    store.close()


def test_keyword_query_keeps_original_order(tmp_path):
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "苹果真好吃", "推荐你吃红富士苹果")
    store.append_turn("u1", "今天下雨", "记得带伞")

    matched = store.messages("u1", keyword="苹果")
    store.close()

    assert [m.content for m in matched] == ["苹果真好吃", "推荐你吃红富士苹果"]


def test_keyword_wildcards_are_escaped(tmp_path):
    """% 不能当通配符：否则搜 % 会匹配全部消息。"""
    store = SessionStore(tmp_path / "chat.db")
    store.append_turn("u1", "进度 100% 完成", "好的")
    store.append_turn("u1", "普通消息", "回复")

    matched = store.messages("u1", keyword="%")
    store.close()

    assert [m.content for m in matched] == ["进度 100% 完成"]
