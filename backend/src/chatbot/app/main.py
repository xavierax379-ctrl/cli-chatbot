"""FastAPI 应用：对话接口与会话管理。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse, StreamingResponse

from fastapi.staticfiles import StaticFiles
from chatbot.app.agent import run_agent
from chatbot.app.deps import get_client, get_store
from chatbot.app.schemas import (
    AgentResponse,
    ChatRequest,
    ChatResponse,
    FavoriteCreate,
    FavoriteItem,
    FavoriteList,
    MessageList,
    SessionCreated,
    SessionList,
    SessionRename,
    SessionRenamed,
    WordRequest,
    WordResponse,
)
from chatbot.app.store import (
    MessageNotFound,
    NotAssistantMessage,
    SessionNotFound,
    SessionStore,
)
from chatbot.app.study import explain_word
from chatbot.config import Settings, get_settings
from chatbot.llm import ChatClient

app = FastAPI(title="Chatbot API", version="0.1.0")

@app.get("/health")
def health() -> dict[str, str]:
    """给调用方（或以后的前端）一个探活接口。"""
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    store: SessionStore = Depends(get_store),
    client: ChatClient = Depends(get_client),
) -> ChatResponse:
    """一问一答：带上该会话的历史，返回完整回复。"""
    session_id = payload.session_id
    store.get_or_create(session_id)

    # 历史单独取出来；本轮用户消息只参与请求，不单独落库
    history = store.messages(session_id)
    turn = [*history, {"role": "user", "content": payload.message}]

    try:
        reply = client.chat(turn)
    except Exception as exc:  # 网络 / 鉴权 / 限流等
        raise HTTPException(
            status_code=502,
            detail=f"模型调用失败：{type(exc).__name__}",
        ) from exc

    if not reply.strip():
        raise HTTPException(status_code=502, detail="模型没有返回内容")

    # 用户消息与回复在同一个事务里写入，失败不会留下半轮
    store.append_turn(session_id, payload.message, reply)
    return ChatResponse(session_id=session_id, reply=reply)


@app.get("/sessions", response_model=SessionList, response_model_exclude_none=True)
def list_sessions(
    with_titles: bool = Query(
        default=False,
        description="为 true 时在 titles 中附带每个会话的自定义名称",
    ),
    store: SessionStore = Depends(get_store),
) -> SessionList:
    """列出所有会话 ID（最近更新的在前）；with_titles=1 时附带名称映射。"""
    session_ids = store.list_sessions()
    if not with_titles:
        return SessionList(sessions=session_ids)
    return SessionList(sessions=session_ids, titles=store.session_titles(session_ids))


@app.post("/sessions", response_model=SessionCreated, status_code=201)
def create_session(store: SessionStore = Depends(get_store)) -> SessionCreated:
    """新建空会话并立即持久化，刷新页面后它仍在列表里。"""
    return SessionCreated(session_id=store.create())


@app.get("/sessions/{session_id}/messages", response_model=MessageList)
def list_messages(
    session_id: str,
    keyword: str | None = Query(
        default=None,
        max_length=50,
        description="可选：只返回内容包含该关键词的消息",
    ),
    store: SessionStore = Depends(get_store),
) -> MessageList:
    """按对话顺序返回该会话的消息记录；可用 keyword 过滤。"""
    try:
        messages = store.messages(session_id, keyword=keyword.strip() if keyword else None)
    except SessionNotFound as exc:
        raise HTTPException(status_code=404, detail="会话不存在") from exc
    return MessageList(session_id=session_id, messages=messages)


@app.delete("/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: str,
    store: SessionStore = Depends(get_store),
) -> None:
    """删除会话及其全部消息，之后刷新不会恢复。"""
    try:
        store.delete(session_id)
    except SessionNotFound as exc:
        raise HTTPException(status_code=404, detail="会话不存在") from exc


@app.patch("/sessions/{session_id}", response_model=SessionRenamed)
def rename_session(
    session_id: str,
    payload: SessionRename,
    store: SessionStore = Depends(get_store),
) -> SessionRenamed:
    """手动命名会话；title 为空字符串时清除自定义名称（不改动会话排序）。"""
    try:
        title = store.rename(session_id, payload.title)
    except SessionNotFound as exc:
        raise HTTPException(status_code=404, detail="会话不存在") from exc
    return SessionRenamed(session_id=session_id, title=title)


@app.get("/favorites", response_model=FavoriteList)
def list_favorites(store: SessionStore = Depends(get_store)) -> FavoriteList:
    """按最近收藏时间倒序返回收藏的回答（带原会话与原问题）。"""
    return FavoriteList(favorites=store.list_favorites())


@app.post("/favorites", response_model=FavoriteItem, status_code=201)
def add_favorite(
    payload: FavoriteCreate,
    response: Response,
    store: SessionStore = Depends(get_store),
) -> FavoriteItem:
    """收藏一条助手回答；重复收藏保持幂等（首次 201，再次 200）。"""
    try:
        item, created = store.add_favorite(payload.message_id)
    except MessageNotFound as exc:
        raise HTTPException(status_code=404, detail="消息不存在") from exc
    except NotAssistantMessage as exc:
        raise HTTPException(status_code=400, detail="只能收藏助手的回答") from exc
    if not created:
        response.status_code = 200
    return item


@app.delete("/favorites/{message_id}", status_code=204)
def remove_favorite(
    message_id: int,
    store: SessionStore = Depends(get_store),
) -> None:
    """取消收藏；消息本来未收藏时也返回 204，重复调用安全。"""
    store.remove_favorite(message_id)


@app.post("/chat/stream")
def chat_stream(
    payload: ChatRequest,
    store: SessionStore = Depends(get_store),
    client: ChatClient = Depends(get_client),
) -> StreamingResponse:
    """流式回复：边生成边返回纯文本，结束后把完整回复写入历史。"""
    session_id = payload.session_id
    store.get_or_create(session_id)
    history = store.messages(session_id)
    turn = [*history, {"role": "user", "content": payload.message}]

    def generate() -> Iterator[str]:
        parts: list[str] = []
        completed = False
        try:
            for piece in client.stream_reply(turn):
                parts.append(piece)
                yield piece
            completed = True
        finally:
            # 流正常结束才把整轮写库；中途失败则什么都不写
            if completed:
                store.append_turn(session_id, payload.message, "".join(parts))

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8")


@app.post("/study/word", response_model=WordResponse)
def study_word(
    payload: WordRequest,
    settings: Settings = Depends(get_settings),
    client: ChatClient = Depends(get_client),
) -> WordResponse:
    """学习功能：讲解一个英语单词（独立接口，不写入会话历史）。"""
    try:
        explanation = explain_word(client, settings.study_system_prompt, payload.word)
    except Exception as exc:  # 网络 / 鉴权 / 限流等
        raise HTTPException(
            status_code=502,
            detail=f"模型调用失败：{type(exc).__name__}",
        ) from exc
    return WordResponse(word=payload.word, explanation=explanation)

@app.post("/agent", response_model=AgentResponse, response_model_exclude_none=True)
def agent(
    payload: ChatRequest,
    store: SessionStore = Depends(get_store),
    client: ChatClient = Depends(get_client),
    settings: Settings = Depends(get_settings),
) -> AgentResponse:
    """Agent 模式：模型可自行调用 search_web，返回回复 + 调用过程 + 来源。"""
    session_id = payload.session_id
    store.get_or_create(session_id)
    history = store.messages(session_id)

    try:
        result = run_agent(client, settings, payload.message, history)
    except Exception as exc:  # 模型超时 / 鉴权 / 解析失败等
        raise HTTPException(
            status_code=502,
            detail=f"Agent 调用失败：{type(exc).__name__}",
        ) from exc

    if not result.reply:
        raise HTTPException(status_code=502, detail="模型没有返回内容")

    # 用户消息与最终回复在同一事务里写入
    store.append_turn(session_id, payload.message, result.reply)
    return AgentResponse(
        session_id=session_id,
        reply=result.reply,
        steps=result.steps,
        sources=result.sources,
    )


# 静态托管（必须放在所有路由之后）
# Starlette 按注册顺序匹配：先挂 "/" 会把 /chat 等接口吞掉。
STATIC_DIR = Path(__file__).parent / "static"
# 仓库根目录下的 frontend/dist（存在就用它，否则回退到旧的单页 static/）
FRONTEND_DIST = (Path(__file__).resolve().parents[4] / "frontend" / "dist").resolve()

if FRONTEND_DIST.is_dir():
    INDEX_HTML = FRONTEND_DIST / "index.html"

    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="frontend-assets",
    )

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        """前端用 history 模式：静态文件优先，其余路径一律返回 index.html。"""
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and FRONTEND_DIST in candidate.parents:
            if candidate == INDEX_HTML:
                # 重新构建后脚本文件名会变，禁止浏览器拿旧 index.html 去引用旧脚本
                return FileResponse(candidate, headers={"Cache-Control": "no-cache"})
            return FileResponse(candidate)
        return FileResponse(INDEX_HTML, headers={"Cache-Control": "no-cache"})

else:
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
