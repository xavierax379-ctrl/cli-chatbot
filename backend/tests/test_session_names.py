"""会话手动命名接口测试：名称持久化、默认响应兼容、校验、排序与收藏联动。"""

from __future__ import annotations


def chat(api, session_id: str, message: str):
    return api.post("/chat", json={"session_id": session_id, "message": message})


def rename(api, session_id: str, title):
    return api.patch(f"/sessions/{session_id}", json={"title": title})


def titles(api):
    body = api.get("/sessions", params={"with_titles": "1"}).json()
    return body["titles"]


def test_list_sessions_default_shape_is_unchanged(api):
    """不带 with_titles 时仍只返回 ID 列表，不破坏旧调用方。"""
    chat(api, "s1", "hi")

    resp = api.get("/sessions")

    assert resp.status_code == 200
    assert resp.json() == {"sessions": ["s1"]}
    assert "titles" not in resp.json()


def test_list_sessions_with_titles(api):
    """with_titles=1 时附带每个会话的名称；未命名的会话为空字符串。"""
    chat(api, "s1", "hi")
    chat(api, "s2", "hi")
    rename(api, "s1", "旅行计划")

    body = api.get("/sessions", params={"with_titles": "1"}).json()

    assert set(body["sessions"]) == {"s1", "s2"}
    assert body["titles"] == {"s1": "旅行计划", "s2": ""}


def test_rename_trims_title_and_keeps_messages(api):
    """重命名会去掉首尾空白，返回新名称，不改动消息内容。"""
    chat(api, "s1", "请记住这个问题")

    resp = rename(api, "s1", "  我的项目  ")

    assert resp.status_code == 200
    assert resp.json() == {"session_id": "s1", "title": "我的项目"}
    assert titles(api)["s1"] == "我的项目"
    messages = api.get("/sessions/s1/messages").json()["messages"]
    assert [m["content"] for m in messages] == ["请记住这个问题", "这是模型返回的假回复"]
    assert [m["favorite"] for m in messages] == [False, False]


def test_rename_only_changes_target_session(api):
    """只有目标会话改名，其他会话保持原名/未命名，消息不串。"""
    chat(api, "a", "A 的问题")
    chat(api, "b", "B 的问题")

    rename(api, "a", "A 的计划")

    assert titles(api) == {"a": "A 的计划", "b": ""}
    assert api.get("/sessions/b/messages").json()["messages"][0]["content"] == "B 的问题"


def test_rename_empty_clears_custom_title(api):
    """名称留空（含只有空白）表示清除自定义名称，恢复默认显示。"""
    chat(api, "s1", "hi")
    rename(api, "s1", "临时名称")

    resp = rename(api, "s1", "   ")

    assert resp.status_code == 200
    assert resp.json()["title"] == ""
    assert titles(api)["s1"] == ""


def test_rename_unknown_session_returns_404(api):
    """重命名不存在的会话返回 404，不会顺手创建它。"""
    resp = rename(api, "nobody", "新名字")

    assert resp.status_code == 404
    assert resp.json()["detail"] == "会话不存在"
    assert api.get("/sessions").json() == {"sessions": []}


def test_rename_title_validation(api):
    """缺少名称、null、非字符串、超过 50 字都返回 422，且原名称不变。"""
    chat(api, "s1", "hi")
    rename(api, "s1", "原名")

    assert api.patch("/sessions/s1", json={}).status_code == 422
    assert rename(api, "s1", None).status_code == 422
    assert rename(api, "s1", 123).status_code == 422
    assert rename(api, "s1", "长" * 51).status_code == 422

    assert titles(api)["s1"] == "原名"


def test_rename_title_accepts_trimmed_50_chars(api):
    """恰好 50 个字可以保存；首尾空白先去掉再计数。"""
    chat(api, "s1", "hi")
    name = "名" * 50

    resp = rename(api, "s1", f"  {name}  ")

    assert resp.status_code == 200
    assert resp.json()["title"] == name
    assert titles(api)["s1"] == name


def test_rename_updates_favorite_session_title(api):
    """收藏项展示的会话名称跟随重命名更新，原有收藏不丢。"""
    chat(api, "s1", "帮我总结")
    answer = api.get("/sessions/s1/messages").json()["messages"][1]
    fav = api.post("/favorites", json={"message_id": answer["id"]})
    assert fav.status_code == 201
    assert fav.json()["session_title"] == ""
    assert api.get("/favorites").json()["favorites"][0]["session_title"] == ""

    rename(api, "s1", "论文调研")

    favorites = api.get("/favorites").json()["favorites"]
    assert len(favorites) == 1
    assert favorites[0]["session_id"] == "s1"
    assert favorites[0]["session_title"] == "论文调研"
    assert favorites[0]["answer"] == "这是模型返回的假回复"
