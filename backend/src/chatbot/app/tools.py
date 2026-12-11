"""搜索工具：调用 DeepSeek 的搜索接口。

约定：**失败不抛异常**，而是返回 [{"error": ...}]。
Agent 循环会把这段结果作为工具返回值交给模型，由模型决定如何解释，
这样一次搜索失败不会让整个请求变成 500。
"""

from __future__ import annotations

import httpx

from chatbot.config import get_settings


def search_web(query: str, count: int | None = None) -> list[dict]:
    """搜索互联网，返回 [{title, url, summary}]；失败时返回 [{"error": "..."}]。"""
    settings = get_settings()
    payload = {
        "query": query,
        "count": count or settings.search_count,
        "need_content": False,
    }

    try:
        response = httpx.post(
            settings.search_url,
            headers={"Authorization": f"Bearer {settings.api_key.get_secret_value()}"},
            json=payload,
            timeout=settings.search_timeout,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
    except Exception as exc:  # 网络 / 鉴权 / 超时 / JSON 解析
        return [{"error": f"{type(exc).__name__}: {exc}"}]

    cleaned: list[dict] = []
    for item in results:
        cleaned.append(
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                # 摘要截断，避免上下文过长
                "summary": (item.get("summary") or "")[:500],
            }
        )
    return cleaned
