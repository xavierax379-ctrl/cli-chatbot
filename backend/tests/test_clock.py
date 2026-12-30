"""当前日期时间上下文测试：固定时钟，不依赖测试运行的真实日期。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from chatbot.clock import current_time_context, current_time_payload, format_datetime

FIXED = datetime(2026, 12, 30, 19, 30, 5, tzinfo=timezone(timedelta(hours=8)))


def test_format_datetime_with_local_offset():
    assert format_datetime(FIXED) == "2026-12-30 19:30:05（星期三，UTC+08:00）"


def test_format_datetime_handles_negative_offset_and_weekday():
    west = datetime(2027, 1, 3, 8, 5, 0, tzinfo=timezone(timedelta(hours=-5)))
    assert format_datetime(west) == "2027-01-03 08:05:00（星期日，UTC-05:00）"


def test_current_time_context_marks_time_as_authoritative():
    text = current_time_context(FIXED)

    assert "当前日期时间：2026-12-30 19:30:05（星期三，UTC+08:00）" in text
    assert "服务器本地时间" in text
    assert "不要凭训练记忆猜测" in text


def test_current_time_payload_is_structured():
    assert current_time_payload(FIXED) == {
        "datetime": "2026-12-30 19:30:05",
        "date": "2026-12-30",
        "time": "19:30:05",
        "weekday": "星期三",
        "timezone": "UTC+08:00",
    }
