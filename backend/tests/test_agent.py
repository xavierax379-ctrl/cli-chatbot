"""Agent 测试：工具调用、来源去重、搜索失败降级、失败不留半轮历史。

全部离线：模型用脚本化假 client，搜索函数直接注入。
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from chatbot.app.agent import run_agent
from chatbot.config import Settings
from chatbot.llm import ChatClient

TOOL_CALL = {
    "id": "call_1",
    "type": "function",
    "function": {
        "name": "search_web",
        "arguments": '{"query": "DeepSeek 新模型"}',
    },
}

TIME_TOOL_CALL = {
    "id": "call_time_1",
    "type": "function",
    "function": {
        "name": "get_current_time",
        "arguments": "{}",
    },
}

FIXED_TIME = {
    "datetime": "2026-12-30 19:30:05",
    "date": "2026-12-30",
    "time": "19:30:05",
    "weekday": "星期三",
    "timezone": "UTC+08:00",
}


class ScriptedMessage:
    """冒充 SDK 返回的 message：支持 model_dump，agent 就能把它回传给模型。"""

    def __init__(self, content: str | None = None, tool_calls: list | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls

    def model_dump(self, **_kwargs) -> dict:
        data: dict = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            data["tool_calls"] = self.tool_calls
        return data


class ScriptedCompletions:
    """带 tools 的调用按脚本返回；不带 tools 的收口调用返回 final。"""

    def __init__(self, script: list[ScriptedMessage], final: ScriptedMessage | None = None) -> None:
        self.script = list(script)
        self.final = final or ScriptedMessage(content="最终回答")
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if "tools" not in kwargs:
            message = self.final
        else:
            message = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class ScriptedOpenAI:
    def __init__(
        self,
        script: list[ScriptedMessage],
        final: ScriptedMessage | None = None,
    ) -> None:
        self.completions = ScriptedCompletions(script, final)
        self.chat = SimpleNamespace(completions=self.completions)


def make_client(
    script: list[ScriptedMessage],
    final: ScriptedMessage | None = None,
) -> tuple[ChatClient, ScriptedOpenAI]:
    settings = Settings(api_key="sk-test")
    fake = ScriptedOpenAI(script, final)
    return ChatClient(settings, client=fake), fake


def test_agent_calls_search_then_answers():
    """模型先要工具、再给最终回答：断言搜索被调用、步骤与来源正确。"""
    client, fake = make_client(
        [
            ScriptedMessage(tool_calls=[TOOL_CALL]),
            ScriptedMessage(content="根据搜索结果，DeepSeek 最近发布了新模型。"),
        ]
    )
    searched: list[str] = []

    def fake_search(query: str, count: int | None = None) -> list[dict]:
        searched.append(query)
        return [
            {"title": "新闻 A", "url": "https://a.com", "summary": "摘要 A"},
            {"title": "重复链接", "url": "https://a.com", "summary": "摘要 B"},
            {"title": "新闻 B", "url": "https://b.com", "summary": "摘要 C"},
        ]

    result = run_agent(
        client,
        Settings(api_key="sk-test"),
        "最近 DeepSeek 有什么新模型？",
        [],
        search_fn=fake_search,
    )

    assert searched == ["DeepSeek 新模型"]
    assert result.reply.startswith("根据搜索结果")
    assert result.steps == [{"type": "search", "query": "DeepSeek 新模型", "count": 3}]
    # 同一 URL 只保留一条来源
    assert [source["url"] for source in result.sources] == ["https://a.com", "https://b.com"]
    # 第一次请求带了工具定义，第二次带了 role=tool 的结果
    assert fake.completions.calls[0]["tools"][0]["function"]["name"] == "search_web"
    tool_messages = [m for m in fake.completions.calls[1]["messages"] if m["role"] == "tool"]
    assert tool_messages and "摘要 A" in tool_messages[0]["content"]


def test_search_failure_degrades_to_answer():
    """搜索失败时把错误交给模型，仍能给出回答，且不抛异常。"""
    client, _ = make_client(
        [
            ScriptedMessage(tool_calls=[TOOL_CALL]),
            ScriptedMessage(content="搜索暂时不可用，我先基于已有知识回答。"),
        ]
    )

    def broken_search(query: str, count: int | None = None) -> list[dict]:
        return [{"error": "TimeoutError: search timed out"}]

    result = run_agent(
        client,
        Settings(api_key="sk-test"),
        "帮我查一下",
        [],
        search_fn=broken_search,
    )

    assert result.reply.startswith("搜索暂时不可用")
    assert result.steps == [{"type": "search", "query": "DeepSeek 新模型", "count": 0}]
    assert result.sources == []


def test_agent_stops_at_max_steps_and_forces_answer():
    """模型一直要工具时，循环达到上限就强制收口，不会无限跑。"""
    client, fake = make_client(
        [ScriptedMessage(tool_calls=[TOOL_CALL])],
        final=ScriptedMessage(content="停止调用工具后的最终回答"),
    )

    result = run_agent(
        client,
        Settings(api_key="sk-test", agent_max_steps=2),
        "循环测试",
        [],
        search_fn=lambda query, count=None: [
            {"title": "T", "url": "https://t.com", "summary": "S"}
        ],
    )

    assert result.reply == "停止调用工具后的最终回答"
    assert len(result.steps) == 2  # 跑了 2 轮工具
    # 收口请求里追加了"不要再调用工具"的指令，并且没有传 tools
    final_call = fake.completions.calls[-1]
    assert "tools" not in final_call
    assert any("不要再调用工具" in m["content"] for m in final_call["messages"] if m.get("content"))


def test_agent_api_returns_steps_and_saves_history(api, monkeypatch):
    """/agent 返回 steps/sources，并把整轮写入历史。"""
    client, _ = make_client(
        [
            ScriptedMessage(tool_calls=[TOOL_CALL]),
            ScriptedMessage(content="这是带来源的回答。"),
        ]
    )
    from chatbot.app.deps import get_client as real_get_client

    from chatbot.app import main as main_module

    main_module.app.dependency_overrides[real_get_client] = lambda: client
    monkeypatch.setattr(
        "chatbot.app.agent.search_web",
        lambda query, count=None: [{"title": "T", "url": "https://t.com", "summary": "S"}],
    )

    response = api.post("/agent", json={"session_id": "a1", "message": "查一下"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "这是带来源的回答。"
    assert body["steps"] == [{"type": "search", "query": "DeepSeek 新模型", "count": 1}]
    assert body["sources"] == [{"title": "T", "url": "https://t.com"}]

    history = api.get("/sessions/a1/messages").json()["messages"]
    assert [m["role"] for m in history] == ["user", "assistant"]


def test_agent_api_failure_keeps_history_clean(api, fake_openai):
    """模型报错时返回 502，且不留下只有提问的半轮历史。"""

    def boom(**_kwargs):
        raise RuntimeError("upstream down")

    fake_openai.completions.create = boom

    response = api.post("/agent", json={"session_id": "a2", "message": "查一下"})

    assert response.status_code == 502
    assert api.get("/sessions/a2/messages").json()["messages"] == []


def test_agent_can_call_current_time_tool():
    """模型可以调用 get_current_time；工具结果回传模型，步骤记录为 time 类型。"""
    client, fake = make_client(
        [
            ScriptedMessage(tool_calls=[TIME_TOOL_CALL]),
            ScriptedMessage(content="今天是 2026 年 12 月 30 日，星期三。"),
        ]
    )

    result = run_agent(
        client,
        Settings(api_key="sk-test"),
        "今天是几号？",
        [],
        time_fn=lambda: dict(FIXED_TIME),
    )

    assert result.reply == "今天是 2026 年 12 月 30 日，星期三。"
    assert result.steps == [
        {
            "type": "time",
            "time": FIXED_TIME["datetime"],
            "weekday": FIXED_TIME["weekday"],
            "timezone": FIXED_TIME["timezone"],
        }
    ]
    assert result.sources == []
    assert [tool["function"]["name"] for tool in fake.completions.calls[0]["tools"]] == [
        "search_web",
        "get_current_time",
    ]
    tool_messages = [m for m in fake.completions.calls[1]["messages"] if m["role"] == "tool"]
    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_time_1"
    assert json.loads(tool_messages[0]["content"]) == FIXED_TIME


def test_agent_prompt_contains_current_time_context():
    """Agent 请求的 system prompt 也带当前日期时间，避免模型凭记忆猜。"""
    client, fake = make_client([ScriptedMessage(content="好的")])

    run_agent(client, Settings(api_key="sk-test"), "你好", [])

    system = fake.completions.calls[0]["messages"][0]["content"]
    assert "当前日期时间：" in system
    assert "不要凭训练记忆猜测" in system


def test_agent_api_returns_time_step(api, monkeypatch):
    """/agent 返回 time 类型的步骤（不混入 search 字段），并正常写入历史。"""
    client, _ = make_client(
        [
            ScriptedMessage(tool_calls=[TIME_TOOL_CALL]),
            ScriptedMessage(content="今天是 2026 年 12 月 30 日，星期三。"),
        ]
    )
    from chatbot.app.deps import get_client as real_get_client

    from chatbot.app import main as main_module

    main_module.app.dependency_overrides[real_get_client] = lambda: client
    monkeypatch.setattr("chatbot.app.agent.current_time_payload", lambda: dict(FIXED_TIME))

    response = api.post("/agent", json={"session_id": "t1", "message": "今天是几号？"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "今天是 2026 年 12 月 30 日，星期三。"
    assert body["steps"] == [
        {
            "type": "time",
            "time": FIXED_TIME["datetime"],
            "weekday": FIXED_TIME["weekday"],
            "timezone": FIXED_TIME["timezone"],
        }
    ]
    assert body["sources"] == []
    history = api.get("/sessions/t1/messages").json()["messages"]
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"] == "今天是几号？"
