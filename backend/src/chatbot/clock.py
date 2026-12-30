"""当前日期时间上下文。

聊天和 Agent 每次请求都会把服务器本地时间注入 system prompt；
Agent 还可以通过 get_current_time 工具获取同一时钟的精确值。
"""

from __future__ import annotations

from datetime import datetime

_WEEKDAYS = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")


def _normalize(now: datetime | None) -> datetime:
    """返回带时区的 datetime；传 None 时取服务器本地当前时间。"""
    if now is None:
        return datetime.now().astimezone()
    if now.tzinfo is None:
        return now.astimezone()
    return now


def _offset_text(current: datetime) -> str:
    """把时区偏移格式化为 UTC+08:00 / UTC-05:00 这种稳定文本。"""
    offset = current.utcoffset()
    if offset is None:
        return "UTC"
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    hours, remainder = divmod(total, 3600)
    minutes = remainder // 60
    return f"UTC{sign}{hours:02d}:{minutes:02d}"


def format_datetime(now: datetime | None = None) -> str:
    """格式化为：2026-12-30 19:30:05（星期三，UTC+08:00）。"""
    current = _normalize(now)
    return f"{current:%Y-%m-%d %H:%M:%S}（{_WEEKDAYS[current.weekday()]}，{_offset_text(current)}）"


def current_time_context(now: datetime | None = None) -> str:
    """生成注入 system prompt 的当前时间说明。"""
    return (
        f"当前日期时间：{format_datetime(now)}（服务器本地时间）。"
        "回答涉及当前日期、时间或星期的问题时，请以此为准，不要凭训练记忆猜测。"
    )


def current_time_payload(now: datetime | None = None) -> dict[str, str]:
    """get_current_time 工具的结构化返回值。"""
    current = _normalize(now)
    return {
        "datetime": current.strftime("%Y-%m-%d %H:%M:%S"),
        "date": current.strftime("%Y-%m-%d"),
        "time": current.strftime("%H:%M:%S"),
        "weekday": _WEEKDAYS[current.weekday()],
        "timezone": _offset_text(current),
    }
