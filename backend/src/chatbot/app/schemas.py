"""HTTP 请求 / 响应模型。

校验放在这里：空消息、空 session_id 会在进入路由之前就被 422 拦下。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """/chat 和 /chat/stream 共用的请求体。"""

    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1)

    @field_validator("session_id", "message")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        """去掉首尾空白后不能为空 —— "   " 这种也要拒绝。"""
        value = value.strip()
        if not value:
            raise ValueError("不能为空或只包含空白字符")
        return value

class WordRequest(BaseModel):
    """单词讲解请求。"""

    word: str = Field(min_length=1, max_length=64)

    @field_validator("word")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("不能为空或只包含空白字符")
        return value


class WordResponse(BaseModel):
    word: str
    explanation: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class Message(BaseModel):
    """一条对话记录：id 用于定位/收藏，favorite 表示是否已被收藏。"""

    id: int
    role: Literal["user", "assistant"]
    content: str
    favorite: bool = False


class SessionList(BaseModel):
    sessions: list[str]


class SessionCreated(BaseModel):
    """POST /sessions 的响应：新会话的 ID。"""

    session_id: str


class MessageList(BaseModel):
    session_id: str
    messages: list[Message]


class FavoriteCreate(BaseModel):
    """POST /favorites 的请求体：要收藏的助手消息 ID。"""

    message_id: int = Field(ge=1)


class FavoriteItem(BaseModel):
    """一条收藏：记录原会话、原问题、回答内容与收藏时间。"""

    message_id: int
    session_id: str
    question: str = ""
    answer: str
    created_at: str


class FavoriteList(BaseModel):
    favorites: list[FavoriteItem]


class AgentStep(BaseModel):
    """Agent 的一次工具调用。"""

    type: str
    query: str
    count: int


class AgentSource(BaseModel):
    """搜索结果里的一条来源。"""

    title: str = ""
    url: str


class AgentResponse(BaseModel):
    """Agent 接口的响应：回复 + 调用过程 + 来源。"""

    session_id: str
    reply: str
    steps: list[AgentStep] = Field(default_factory=list)
    sources: list[AgentSource] = Field(default_factory=list)
