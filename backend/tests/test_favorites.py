"""回答收藏接口测试：收藏、取消、幂等、顺序、只允许助手回答、会话级联。"""

from __future__ import annotations


def chat(api, session_id: str, message: str):
    return api.post("/chat", json={"session_id": session_id, "message": message})


def messages(api, session_id: str):
    return api.get(f"/sessions/{session_id}/messages").json()["messages"]


def add_favorite(api, message_id: int):
    return api.post("/favorites", json={"message_id": message_id})


def test_favorite_assistant_answer_and_list(api):
    """收藏成功返回会话、原问题、回答；消息列表带上 favorite 标记。"""
    chat(api, "s1", "第一问")
    chat(api, "s1", "第二问")
    items = messages(api, "s1")
    assert [m["role"] for m in items] == ["user", "assistant", "user", "assistant"]
    assert all(m["favorite"] is False for m in items)

    answer = items[3]
    resp = add_favorite(api, answer["id"])

    assert resp.status_code == 201
    body = resp.json()
    assert body["message_id"] == answer["id"]
    assert body["session_id"] == "s1"
    assert body["question"] == "第二问"
    assert body["answer"] == "这是模型返回的假回复"
    assert body["created_at"]

    favorites = api.get("/favorites").json()["favorites"]
    assert len(favorites) == 1
    assert favorites[0]["message_id"] == answer["id"]
    assert favorites[0]["question"] == "第二问"

    refreshed = messages(api, "s1")
    assert [m["favorite"] for m in refreshed] == [False, False, False, True]


def test_favorite_is_idempotent(api):
    """重复收藏同一条回答不会产生重复记录：首次 201，再次 200。"""
    chat(api, "s1", "hi")
    answer = messages(api, "s1")[1]

    first = add_favorite(api, answer["id"])
    second = add_favorite(api, answer["id"])

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["message_id"] == answer["id"]
    assert len(api.get("/favorites").json()["favorites"]) == 1


def test_unfavorite_removes_favorite(api):
    """取消收藏后列表和消息上的收藏状态都恢复；重复取消也安全。"""
    chat(api, "s1", "hi")
    answer = messages(api, "s1")[1]
    add_favorite(api, answer["id"])

    assert api.delete(f"/favorites/{answer['id']}").status_code == 204

    assert api.get("/favorites").json()["favorites"] == []
    assert messages(api, "s1")[1]["favorite"] is False
    assert api.delete(f"/favorites/{answer['id']}").status_code == 204


def test_only_assistant_answer_can_be_favorited(api):
    """用户消息不允许收藏，且不会留下记录。"""
    chat(api, "s1", "hi")
    user_message = messages(api, "s1")[0]

    resp = add_favorite(api, user_message["id"])

    assert resp.status_code == 400
    assert resp.json()["detail"] == "只能收藏助手的回答"
    assert api.get("/favorites").json()["favorites"] == []


def test_favorite_unknown_message_returns_404(api):
    """收藏不存在的消息返回 404。"""
    resp = add_favorite(api, 99999)
    assert resp.status_code == 404
    assert resp.json()["detail"] == "消息不存在"


def test_favorite_payload_validation(api):
    """缺少 message_id 或不是正整数时在入口被 422 拦下。"""
    assert api.post("/favorites", json={}).status_code == 422
    assert api.post("/favorites", json={"message_id": 0}).status_code == 422
    assert api.post("/favorites", json={"message_id": "abc"}).status_code == 422


def test_favorites_are_newest_first(api):
    """收藏列表按最近收藏在前；同一秒内按收藏记录倒序。"""
    chat(api, "s1", "one")
    chat(api, "s1", "two")
    items = messages(api, "s1")
    first_answer, second_answer = items[1], items[3]

    add_favorite(api, first_answer["id"])
    add_favorite(api, second_answer["id"])

    favorites = api.get("/favorites").json()["favorites"]
    assert [f["message_id"] for f in favorites] == [second_answer["id"], first_answer["id"]]


def test_deleting_session_removes_its_favorites(api):
    """删除会话时，它的收藏一起删掉；其他会话的收藏不受影响。"""
    chat(api, "s1", "hi")
    chat(api, "s2", "hi")
    answer1 = messages(api, "s1")[1]
    answer2 = messages(api, "s2")[1]
    add_favorite(api, answer1["id"])
    add_favorite(api, answer2["id"])
    assert len(api.get("/favorites").json()["favorites"]) == 2

    assert api.delete("/sessions/s1").status_code == 204

    favorites = api.get("/favorites").json()["favorites"]
    assert [f["message_id"] for f in favorites] == [answer2["id"]]
    assert messages(api, "s2")[1]["favorite"] is True
    assert api.get("/sessions/s1/messages").status_code == 404


def test_agent_answer_can_be_favorited(api):
    """Agent 的最终回答与普通对话共用历史，也可以收藏并找到原问题。"""
    resp = api.post("/agent", json={"session_id": "a1", "message": "帮我查一下"})
    assert resp.status_code == 200
    items = messages(api, "a1")
    assert [m["role"] for m in items] == ["user", "assistant"]

    fav = add_favorite(api, items[1]["id"])

    assert fav.status_code == 201
    assert fav.json()["question"] == "帮我查一下"
    assert fav.json()["answer"] == resp.json()["reply"]
