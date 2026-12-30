"""Agent 循环：让模型自己决定是否调用 search_web 或 get_current_time。

流程：
    用户问题 → 模型（带工具定义）
      → 有 tool_calls：执行搜索/时间查询，把结果作为 role="tool" 追加，再问模型
      → 没有 tool_calls：得到最终回答
      → 最多 agent_max_steps 轮，超限后强制收口（不再给工具）
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from chatbot.app.tools import search_web
from chatbot.clock import current_time_payload
from chatbot.config import Settings
from chatbot.llm import ChatClient, build_messages

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "当需要最新信息、事实核查或用户要求联网搜索时，搜索互联网。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "description": "返回结果数量，默认 3"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": (
                "获取服务器当前的日期、时间、星期和时区。"
                "当用户询问今天几号、现在几点、星期几等当前时间问题时调用，不要凭记忆猜测。"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]

SearchFn = Callable[..., list[dict]]
TimeFn = Callable[[], dict]


@dataclass
class AgentResult:
    """一轮 Agent 的结果：最终回复 + 工具调用过程 + 来源。"""

    reply: str
    steps: list[dict] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)


def _message_payload(message: Any) -> dict:
    """把 SDK 返回的 message 转成可以继续回传的 dict（测试里也可能是 dict）。"""
    if isinstance(message, dict):
        payload: dict = {
            "role": message.get("role", "assistant"),
            "content": message.get("content"),
        }
        if message.get("tool_calls"):
            payload["tool_calls"] = message["tool_calls"]
        return payload

    if hasattr(message, "model_dump"):
        payload = message.model_dump(exclude_none=True)
        payload.setdefault("role", "assistant")
        return payload

    payload = {"role": "assistant", "content": getattr(message, "content", None)}
    tool_calls = getattr(message, "tool_calls", None)
    if tool_calls:
        payload["tool_calls"] = tool_calls
    return payload


def _collect_sources(results: list[dict], sources: dict[str, dict]) -> None:
    """把带 url 的结果收集到 sources，同一个 URL 只留一条。"""
    for item in results:
        url = item.get("url")
        if url:
            sources.setdefault(url, {"title": item.get("title", ""), "url": url})


def run_agent(
    client: ChatClient,
    settings: Settings,
    question: str,
    history: list[Any],
    *,
    search_fn: SearchFn | None = None,
    time_fn: TimeFn | None = None,
    max_steps: int | None = None,
) -> AgentResult:
    """跑一轮 Agent，返回回复、步骤与来源。"""
    search = search_fn or search_web
    current_time = time_fn or current_time_payload
    limit = max_steps or settings.agent_max_steps

    messages: list[dict] = build_messages(settings, history)
    messages.append({"role": "user", "content": question})

    steps: list[dict] = []
    sources: dict[str, dict] = {}

    for _ in range(limit):
        message = _message_payload(client.chat_with_tools(messages, TOOLS))
        messages.append(message)

        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            return AgentResult(
                reply=(message.get("content") or "").strip(),
                steps=steps,
                sources=list(sources.values()),
            )

        for call in tool_calls:
            function = call.get("function", {}) or {}
            name = function.get("name", "")
            raw_args = function.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except (json.JSONDecodeError, TypeError):
                args = {}

            if name == "search_web":
                query = args.get("query", "")
                results = search(query, count=args.get("count"))
                steps.append(
                    {
                        "type": "search",
                        "query": query,
                        "count": len([item for item in results if item.get("url")]),
                    }
                )
                _collect_sources(results, sources)
                tool_content = json.dumps(results, ensure_ascii=False)
            elif name == "get_current_time":
                clock = current_time()
                steps.append(
                    {
                        "type": "time",
                        "time": clock.get("datetime", ""),
                        "weekday": clock.get("weekday", ""),
                        "timezone": clock.get("timezone", ""),
                    }
                )
                tool_content = json.dumps(clock, ensure_ascii=False)
            else:
                tool_content = json.dumps({"error": f"未知工具：{name}"}, ensure_ascii=False)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id", ""),
                    "content": tool_content,
                }
            )

    # 超过轮数上限：强制模型基于已有结果直接回答，不再给工具
    messages.append(
        {
            "role": "user",
            "content": "请基于已有搜索结果直接回答，不要再调用工具。",
        }
    )
    return AgentResult(
        reply=client.complete(messages).strip(),
        steps=steps,
        sources=list(sources.values()),
    )
