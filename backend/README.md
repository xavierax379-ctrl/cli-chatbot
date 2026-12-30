# Chatbot API

把命令行聊天机器人改造成 FastAPI 服务：多会话连续对话、流式输出、SQLite 持久化、会话手动命名、回答收藏、当前日期时间上下文，外加一个内置网页界面和一个学习功能（英语单词讲解）。

## 功能

- 多会话连续对话：调用方可以提供 `session_id`，也可以用 `POST /sessions` 生成；同一 ID 带历史，不同 ID 互不串话
- 流式输出：`/chat/stream` 边生成边返回纯文本
- 会话管理：列出（最近更新在前）、新建、重命名、删除会话，查看消息记录
- **会话命名**：`PATCH /sessions/{id}` 修改名称（最多 50 字，留空即清除自定义名称并回退显示 ID）；名称保存在 `sessions.title`，重命名不改变会话排序，旧 `chat.db` 启动时自动补列
- **回答收藏**：只能收藏助手的回答；收藏后可查看所属会话、原问题和回答，可取消收藏；列表按最近收藏时间倒序
- **当前日期时间**：每次模型请求都会把服务器本地日期、时间、星期和时区动态追加到 system prompt；Agent 另有 `get_current_time` 工具核对精确时间，避免模型凭训练记忆猜日期
- 会话（含名称）、消息与收藏持久化到 SQLite（`chat.db`），服务重启后数据仍在
- 数据库访问使用 SQLAlchemy 2.x ORM（模型见 `models.py`），一轮对话的用户消息与回复在同一事务写入
- 历史消息支持按关键词搜索（`GET /sessions/{id}/messages?keyword=...`）
- 内置网页聊天界面，浏览器打开 http://127.0.0.1:8000 即可使用
- 学习功能：`/study/word` 讲解英语单词（词性、释义、搭配、例句）
- 配置集中在 `config.py`，用 `.env` 覆盖；API Key 用 `SecretStr` 保存，不会出现在日志和响应里
- 84 个离线单元测试，不联网、不需要真实 API Key

## 目录结构

    .
    ├── src/chatbot/
    │   ├── app/
    │   │   ├── main.py          # FastAPI 应用与路由，末尾挂载静态目录
    │   │   ├── schemas.py       # 请求 / 响应模型（含校验）
    │   │   ├── store.py         # 会话/消息/收藏存储：ORM 读写全部在这里
    │   │   ├── models.py        # SQLAlchemy 模型：Session / Message / Favorite
    │   │   ├── database.py      # 引擎与 Session 工厂（create_all，不删表；旧库补 title 列）
    │   │   ├── study.py         # 学习功能：单词讲解
    │   │   ├── deps.py          # 依赖注入：配置、存储、模型客户端
    │   │   └── static/
    │   │       └── index.html   # 纯 HTML 聊天页面（内联 CSS / JS）
    │   ├── config.py            # 全部可变配置
    │   ├── clock.py             # 当前日期时间上下文：system prompt 注入 / get_current_time 工具
    │   ├── llm.py               # 大模型调用封装（流式 / 非流式）
    │   └── cli.py               # 命令行版（上一版作业，仍可运行）
    ├── tests/                   # 84 个离线测试
    ├── pyproject.toml
    ├── requirements.txt
    └── requirements-dev.txt

## 快速开始

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    cp .env.example .env               # Windows: copy .env.example .env
    # 编辑 .env，填入 CHATBOT_API_KEY

启动服务：

    uvicorn chatbot.app.main:app --reload

- 聊天页面：http://127.0.0.1:8000
- 交互式文档（可直接点着测）：http://127.0.0.1:8000/docs

命令行版仍在：`python -m chatbot.cli`

## 配置

所有可变参数都在 `config.py`，可用 `.env` 或环境变量覆盖（前缀 `CHATBOT_`）。`.env` 已写入 `.gitignore`。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CHATBOT_API_KEY` | 空 | 接口密钥，`SecretStr` 保存，打印只显示 `**********` |
| `CHATBOT_BASE_URL` | `https://api.openai.com/v1` | OpenAI 兼容接口地址 |
| `CHATBOT_MODEL` | `gpt-4o-mini` | 模型名 |
| `CHATBOT_TEMPERATURE` | `0.7` | 0~2，越界抛 `ValidationError` |
| `CHATBOT_MAX_TOKENS` | `1024` | 单次回复上限 |
| `CHATBOT_SYSTEM_PROMPT` | 中文助手提示词 | 对话用的 system prompt |
| `CHATBOT_STUDY_SYSTEM_PROMPT` | 英语老师提示词 | 单词讲解用的 system prompt |
| `CHATBOT_HISTORY_LIMIT` | `20` | 每次请求最多携带多少条历史 |
| `CHATBOT_DB_PATH` | `chat.db` | SQLite 数据库文件路径；`:memory:` 表示内存库（测试用） |

## 网页界面

启动服务后直接访问 http://127.0.0.1:8000（不是 `/docs`，就是根路径），会打开 Vue 3 聊天界面（源码在同仓库的 `frontend/`，构建产物在 `frontend/dist`）：

    uvicorn chatbot.app.main:app --reload

页面功能：

- 输入框发消息，回复通过 `/chat/stream` **逐字渲染**（不是等全部生成完才显示）
- 勾选 Agent 模式后走 `/agent`，默认只显示一行搜索摘要（已搜索次数与来源条数）；点「展开」查看搜索步骤与可点击来源，展开区限高滚动，可点「收起」恢复；新一轮 Agent 搜索会自动折叠
- 左侧列出所有会话，点击可切换；当前会话的历史消息自动加载；有自定义名称时显示名称，否则回退显示会话 ID
- 会话可手动命名（最多 50 字，留空恢复默认 ID）：左侧每个会话右侧的 ✎、聊天页标题旁的「重命名」、顶部「会话」管理页的「重命名」都可以修改
- 「＋ 新建会话」调用 `POST /sessions` 立即持久化；删除会话调用 `DELETE /sessions/{id}`，会话和消息一起删除
- 刷新页面后新会话仍在、删除的会话不会恢复；当前会话 ID 保存在 URL（`/chat/:sessionId?`）里
- 顶部「会话」页可以查看、打开、新建、重命名、删除所有会话，并同时显示名称与 ID
- 每条助手回答下方有「☆ 收藏 / ★ 已收藏」按钮；左侧栏左下角「我的收藏」显示收藏数量，点击进入收藏页
- 收藏页（前端路由 `/bookmarks`）按最近收藏时间倒序展示原会话（名称 + ID）、原问题、回答与收藏时间；点「查看原会话 →」会回到 `/chat/<session>?message=<id>` 并滚动高亮该回答，也可以直接取消收藏

前端开发与生产构建见仓库根目录 `README.md`。后端检测到 `frontend/dist` 时会托管它并做 SPA fallback；没有构建产物时回退到旧的单页 `app/static/index.html`。前端只调用 HTTP 接口，不直接接触数据库，也不含任何密钥——key 只在服务端 `.env` 里。

## 数据库

会话与消息存在 SQLite 文件 `chat.db` 中（由 `CHATBOT_DB_PATH` 指定），服务启动时自动建表：

```mermaid
erDiagram
    SESSIONS {
        TEXT id PK
        TEXT title
        TEXT created_at
        TEXT updated_at
    }
    MESSAGES {
        INTEGER id PK
        TEXT session_id FK
        TEXT role
        TEXT content
        TEXT created_at
    }
    FAVORITES {
        INTEGER id PK
        INTEGER message_id FK
        TEXT session_id FK
        TEXT created_at
    }
    SESSIONS ||--o{ MESSAGES : "拥有"
    SESSIONS ||--o{ FAVORITES : "拥有"
    MESSAGES ||--o| FAVORITES : "被收藏"
```

- 一个会话（`SESSIONS`）对应零到多条消息（`MESSAGES`）；`MESSAGES.session_id` 是指向 `SESSIONS.id` 的外键
- 一条消息最多对应一条收藏（`FAVORITES.message_id` 唯一）；`FAVORITES.session_id` 也指向 `SESSIONS.id`，方便按会话关联；收藏不复制回答正文，读取时通过消息关联取得
- 外键带 `ON DELETE CASCADE`：删除会话时其消息一并删除，不会留下孤儿记录
- 收藏同样级联：删除会话时其消息与收藏一起删除；`store.clear()` 清空消息时收藏也一并清掉
- 连接时执行 `PRAGMA foreign_keys = ON`（SQLite 默认不检查外键），否则级联删除不会生效
- `MESSAGES.role` 有 `CHECK (role IN ('user','assistant'))` 约束，防止写入非法角色
- 索引 `(session_id, id)` 覆盖"按会话取消息并按顺序返回"的查询
- 收藏表索引 `(session_id)`，用于按会话查找；收藏列表按 `created_at DESC, id DESC` 排序
- 建表语句由 `src/chatbot/app/models.py` 的 ORM 模型定义，`Base.metadata.create_all()` 首次运行时建表，与上图字段一一对应
- **旧库补列**：`create_all()` 只新建缺失的表，不会给已有表加列；`database._ensure_sessions_title()` 会在启动时检查 `sessions` 并执行一次 `ALTER TABLE sessions ADD COLUMN title TEXT NOT NULL DEFAULT ''`，旧会话的标题为空字符串、原有数据和消息不变，重复启动幂等

`chat.db` 属于运行时产物，已写入 `.gitignore`（`*.db`），不会提交到仓库。

## 数据模型（ORM）

`models.py` 用 SQLAlchemy 2.x 声明式模型描述三张表；`sessions` / `messages` 的既有列与第四次作业的建表语句一致，
因此可以直接读取已有的 `chat.db`。新增的 `favorites` 表由 `create_all()` 自动补建，`sessions.title` 列由 `database._ensure_sessions_title()` 自动补列，都不需要手工迁移数据。

| ORM 模型 | 数据库表 | 主要列 |
| --- | --- | --- |
| `models.Session` | `sessions` | `id`（PK, TEXT）、`title`（TEXT, NOT NULL, 默认 `''`）、`created_at`、`updated_at` |
| `models.Message` | `messages` | `id`（PK, INTEGER）、`session_id`（FK → `sessions.id`）、`role`、`content`、`created_at` |
| `models.Favorite` | `favorites` | `id`（PK, INTEGER）、`message_id`（唯一 FK → `messages.id`）、`session_id`（FK → `sessions.id`）、`created_at` |

模型关系：`Session.messages` 与 `Message.session` 双向关联，`cascade="all, delete-orphan"`，
删除会话时 ORM 会一并删除它的消息；`order_by="Message.id"` 让 `session.messages` 天然按对话顺序。
`Message.favorite` 与 `Favorite.message` 是一对一关系（`uselist=False`），删除消息时收藏随 `delete-orphan` 一起删除。

`database.build_engine()` 里的 `create_all` 只创建**缺失**的表（`checkfirst` 默认开启），
不会 DROP 或清空已有数据，所以升级到 ORM 后旧聊天记录仍然可读；已有 `chat.db` 首次启动新版本时会自动补建 `favorites` 表并补齐 `sessions.title` 列。

### 一条 ORM 查询与它对应的 SQL

「按关键词查历史消息」用 ORM 表达式写成：

```python
stmt = (
    select(Message)
    .where(Message.session_id == session_id)
    .where(Message.content.contains(keyword, autoescape=True))
    .order_by(Message.id)
)
rows = db.execute(stmt).scalars().all()
```

SQLAlchemy 会把它编译成等价的 SQL（表别名和列顺序按模型定义生成）：

```sql
SELECT messages.id, messages.session_id, messages.role, messages.content, messages.created_at
FROM messages
WHERE messages.session_id = ?
  AND (messages.content LIKE '%' || ? || '%' ESCAPE '/')
ORDER BY messages.id
```

两种写法的关系：

- **ORM 是"用 Python 对象和表达式描述查询"**，SQL 由 SQLAlchemy 编译生成；执行时一样走 SQLite 的查询计划，性能没有区别。
- 表名、列名由模型统一维护，改名只需要改模型，不会漏掉某个手写 SQL。
- 参数仍以绑定变量（`?`）传入，天然防注入；`contains(..., autoescape=True)` 还会把 `%`、`_` 转义成字面量，避免用户搜索 `%` 时命中全部消息——手写 `LIKE` 很容易漏掉这一点。

## 接口

### POST /chat — 一问一答（非流式）

    curl -X POST http://127.0.0.1:8000/chat \
      -H "Content-Type: application/json" \
      -d '{"session_id": "u1", "message": "我叫小明，请记住"}'

    {"session_id": "u1", "reply": "好的，小明，我记住了。"}

同一 `session_id` 再来一次，会带上之前的对话：

    curl -X POST http://127.0.0.1:8000/chat \
      -H "Content-Type: application/json" \
      -d '{"session_id": "u1", "message": "我叫什么名字？"}'

    {"session_id": "u1", "reply": "你叫小明。"}

换个 `session_id`（比如 `u2`）问同样的问题，它答不出——会话之间互不影响。

### POST /chat/stream — 流式问答

请求体与 `/chat` 相同，响应是逐块返回的纯文本（`text/plain`）。`curl` 要加 `-N` 关闭缓冲，才能看到一段段输出：

    curl -N -X POST http://127.0.0.1:8000/chat/stream \
      -H "Content-Type: application/json" \
      -d '{"session_id": "u1", "message": "用三句话介绍杭州"}'

流结束后，完整回复同样会写入该会话的历史记录，可以用下面的接口查到。

### GET /sessions — 会话列表

    curl http://127.0.0.1:8000/sessions

    {"sessions": ["u1", "u2"]}

按最近更新时间倒序返回（刚新建或刚聊过的会话在前，同一秒内按 ID 排序）。新建但还没发过消息的会话同样会出现在列表里。

默认响应保持旧结构；传 `with_titles=1` 时追加 `titles` 映射（前端使用这个形式来显示手动名称）：

    curl "http://127.0.0.1:8000/sessions?with_titles=1"

    {"sessions": ["u2", "u1"], "titles": {"u2": "旅行计划", "u1": ""}}

`titles` 的键覆盖 `sessions` 中的每个会话，未命名时为 `""`；不传 `with_titles` 时响应中不出现 `titles` 字段，旧调用方不受影响。

注意：`/sessions` 是 API 路径，直接用浏览器打开会看到 JSON；前端的会话管理页在 `/history`，避免刷新时和这个接口冲突。

### POST /sessions — 新建会话

    curl -X POST http://127.0.0.1:8000/sessions

    {"session_id": "u607d6f80ed70"}

返回 `201 Created`，新会话立即写入数据库。之后用这个 `session_id` 调 `/chat`、`/chat/stream` 或 `/agent`；即使一直没发消息，刷新页面或重启服务后它仍在列表里。

### PATCH /sessions/{session_id} — 手动命名会话

    curl -X PATCH http://127.0.0.1:8000/sessions/u1 \
      -H "Content-Type: application/json" \
      -d '{"title": "产品调研"}'

    {"session_id": "u1", "title": "产品调研"}

- `title` 必填，首尾空白会先去掉，最长 50 字；保存后立即可在 `/sessions?with_titles=1` 与 `/favorites` 中看到新名称。
- `title` 传空字符串或只有空白表示清除自定义名称，之后前端回退显示会话 ID。
- 只改名称，不改消息、不改收藏，也不更新 `updated_at`（因此不会仅因改名跳到会话列表最前）。
- 会话不存在返回 `404`（`{"detail": "会话不存在"}`）；缺少 `title`、非字符串或超过 50 字返回 `422`。

### GET /sessions/{session_id}/messages — 消息记录

    curl http://127.0.0.1:8000/sessions/u1/messages

    {"session_id": "u1",
     "messages": [
       {"id": 1, "role": "user", "content": "我叫小明，请记住", "favorite": false},
       {"id": 2, "role": "assistant", "content": "好的，小明，我记住了。", "favorite": false}
     ]}

按对话顺序返回。每条包含 `id`（收藏与定位用）、`role`（`user` / `assistant`）、`content`，以及 `favorite`（是否已被收藏，前端用来渲染「★ 已收藏」）；前端可以直接渲染成气泡，新增的助手回答要靠 `id` 才能收藏。

支持用 `keyword` 只查包含该关键词的消息（不传则返回完整历史）：

    curl "http://127.0.0.1:8000/sessions/u1/messages?keyword=小明"

    {"session_id": "u1",
     "messages": [
       {"id": 1, "role": "user", "content": "我叫小明，请记住", "favorite": false}
     ]}

过滤只作用于当前会话，返回结果仍保持原对话顺序；实现用的是 SQLAlchemy 的
`select(...).where(Message.content.contains(keyword, autoescape=True))`。

### DELETE /sessions/{session_id} — 删除会话

    curl -X DELETE http://127.0.0.1:8000/sessions/u1

返回 `204 No Content`。该会话及其全部消息一起删除，刷新后不会再出现在列表里；之后再查询它的消息返回 `404`。注意：这是删除操作，不是清空消息。

### GET /favorites — 收藏列表

    curl http://127.0.0.1:8000/favorites

    {"favorites": [
      {"message_id": 2, "session_id": "u1", "session_title": "产品调研",
       "question": "我叫小明，请记住", "answer": "好的，小明，我记住了。",
       "created_at": "2026-12-29 02:30:00"}
    ]}

按最近收藏时间倒序（`created_at DESC, id DESC`）。每项包含：

- `message_id`：被收藏的助手消息 ID；
- `session_id`：所属会话；
- `session_title`：所属会话当前的自定义名称（未命名为空字符串，前端回退显示 `session_id`）；重命名会话后这里会自动返回新名称；
- `question`：该助手回答之前最近的一条用户消息（找不到时为空字符串）；
- `answer`：助手回答正文；
- `created_at`：收藏时间（UTC 文本）。

`question` 是读取时按消息顺序回溯得到的，不单独存表；如果原会话或消息已被删除，对应收藏也会级联删除。

### POST /favorites — 收藏回答

    curl -X POST http://127.0.0.1:8000/favorites \
      -H "Content-Type: application/json" \
      -d '{"message_id": 2}'

首次收藏返回 `201 Created` 与该项收藏；重复收藏同一条消息返回 `200 OK`（幂等，不会重复插入）。
请求体 `message_id` 必须是已存在的**助手**消息：消息不存在返回 `404`（“消息不存在”），
对用户消息收藏返回 `400`（“只能收藏助手的回答”），缺少、为 0 或类型不对返回 `422`。

### DELETE /favorites/{message_id} — 取消收藏

    curl -X DELETE http://127.0.0.1:8000/favorites/2

返回 `204 No Content`。重复取消同一条收藏也返回 `204`，不报错；不会删除消息或会话本身。

### POST /study/word — 学习功能：单词讲解

    curl -X POST http://127.0.0.1:8000/study/word \
      -H "Content-Type: application/json" \
      -d '{"word": "serendipity"}'

    {"word": "serendipity",
     "explanation": "名词：意外发现美好事物的运气……"}

讲解包含词性与释义、常见搭配、一个例句及翻译。这个接口**不接入对话会话**，不读写历史，也不会影响 `/chat` 的上下文。

### GET /health — 探活

    curl http://127.0.0.1:8000/health

    {"status": "ok"}

## 错误码

| 状态码 | 场景 |
| --- | --- |
| `400` | 尝试收藏用户消息（只有助手回答可以收藏） |
| `404` | 查询/删除/重命名不存在的会话；收藏不存在的消息 |
| `422` | 消息为空 / 只有空白字符，或 `session_id` 为空；收藏时 `message_id` 缺失、不是正整数；重命名时 `title` 缺失、非字符串或超过 50 字 |
| `502` | 上游模型调用失败（网络、鉴权、限流等），响应里只给出异常类型，不含密钥 |

## 测试

    pytest

84 个用例，全部离线：API 测试用 `TestClient` 发请求，`tests/fake_model.py` 替换模型客户端；
数据库测试用 `tmp_path` 下的独立 `.db` 文件，不碰开发机的 `chat.db` 与 `.env`。

- `tests/test_db.py`（15 个）：建表、一轮对话成对写入、会话隔离、新建空会话持久化、删除会话级联删消息与收藏、列表按最近更新排序、清空消息时收藏一并清除、不存在的会话抛错、重开连接后数据与收藏仍在、**事务回滚（失败不留半轮）**、关键词查询与通配符转义、收藏重开后仍在且随会话级联删除、名称重开仍在且不改排序、旧库自动补 `title` 列并保留旧消息
- `tests/test_session_names.py`（9 个）：默认 `/sessions` 响应兼容、`with_titles=1` 名称映射、重命名去空白且消息不变、只改目标会话、空名称清除、未知会话 404、名称校验（缺失/null/非字符串/超长 422）、去空白后恰好 50 字可保存、重命名后收藏项显示新会话名称
- `tests/test_favorites.py`（9 个）：收藏成功返回会话/原问题/回答且消息带 `favorite` 标记、重复收藏幂等（201→200）、取消收藏与重复取消、拒绝用户消息（400）、未知消息（404）、请求体校验（422）、按最近收藏倒序、删除会话级联删除该会话收藏、Agent 回答也能收藏并带上原问题
- `tests/test_api_chat.py`：同会话连续对话、跨会话隔离、空消息被拒、模型异常回滚、单词讲解接口
- `tests/test_api_sessions.py`：会话列表、新建（持久化 / 唯一 ID）、删除（消息级联 / 只删目标 / 404）、消息顺序、**keyword 过滤（命中 / 全部 / 无匹配 / 跨会话隔离）**
- `tests/test_agent.py`（8 个）：Agent 循环、搜索失败降级、`max_steps` 收口、接口返回 `steps`/`sources`、失败不留半轮、`get_current_time` 工具调用与工具结果回传、Agent prompt 中的当前时间上下文、`/agent` 返回 `type="time"` 步骤
- `tests/test_clock.py`（4 个）：固定时钟格式化（含正/负时区偏移与星期）、当前时间上下文文案、结构化时间 payload
- `tests/test_api_stream.py`：模型收到 `stream=True`、流式内容正确、完整回复写入历史
- `tests/test_web.py`：首页返回 index.html、静态挂载不影响接口、页面不含密钥
- `tests/test_config.py`、`tests/test_llm.py`（7 个）：配置校验、模型调用参数、system prompt 注入当前日期时间（含自定义提示词）

## 设计说明

- **会话存储集中在一个模块**：`app/store.py` 是唯一读写会话的地方，路由只调用它的方法。以后换成 MySQL/PostgreSQL，只需要改这个类里的 ORM 查询，路由代码不用动。
- **一轮对话一个事务**：`store.append_turn()` 把用户消息和机器人回复放在同一个 `db.begin()` 里写入，任一条失败就整体回滚，不会出现"只有提问、没有回答"的半轮历史（`tests/test_db.py::test_failed_turn_leaves_no_partial_history`）。
- **依赖注入便于测试**：`app/deps.py` 提供 `get_store` / `get_client`，测试里用 `app.dependency_overrides` 整包替换成假实现，所以测试完全不联网。
- **流式结束才写历史**：`/chat/stream` 在生成器里边发边累加，正常结束才把整轮写入会话；中途失败则什么都不写，保证 user / assistant 成对。
- **静态托管放在路由之后**：`frontend/dist` 存在时挂载 `/assets` 并注册 SPA fallback，否则回退到旧的 `app/static`；兜底路由必须写在所有接口之后，否则 `/chat` 等会被吞掉（`tests/test_web.py` 有此断言）。
- **会话生命周期**：`create()` 立即写入 `sessions` 行；`delete()` 删除会话并级联删除消息；`clear()` 保留为只清消息的底层能力；`list_sessions()` 按 `updated_at` 倒序。
- **会话名称**：`rename()` 校验会话存在后只更新 `sessions.title`，保留 `updated_at` 不变；`list_sessions()` 仍返回 ID 列表，`session_titles()` 单独提供名称映射，因此旧接口默认响应不变；`_favorite_item()` 读取会话名称填入 `session_title`，改名后收藏页自动更新。
- **收藏一致性**：`add_favorite()` 先校验消息存在且 `role == "assistant"`，再写入 `favorites`；唯一约束保证一条消息最多一条收藏，重复调用返回已有记录而不报错；`remove_favorite()` 对不存在的收藏保持幂等；收藏列表读取时通过 `message_id` 关联消息，并回溯该消息之前最近的一条用户消息作为 `question`。
- **当前日期时间**：`llm.build_messages()` 在每次请求时把 `clock.current_time_context()` 追加到 system prompt 末尾，动态值不写死、不缓存；Agent 的 `get_current_time` 工具复用同一个 `clock.current_time_payload()`，返回 `datetime/date/time/weekday/timezone`。测试通过传入固定 `datetime` 或注入 `time_fn` 保证不依赖真实日期。
- **数据库路径来自配置**：`get_store()` 用 `lru_cache` 懒加载，路径取 `CHATBOT_DB_PATH`，既不会在 import 时建库文件，也不会退化成内存库。

## 在 Windows PowerShell 里调用

`curl` 的引号在 PowerShell 里容易被吃掉，建议用原生命令：

    $body = @{ session_id = "u1"; message = "你好" } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/chat `
      -ContentType "application/json; charset=utf-8" -Body $body

## Agent 模式（POST /agent）

模型可以自己决定是否联网搜索或查询当前时间：请求体与 `/chat` 相同，响应额外带工具调用过程和来源。

    curl -X POST http://127.0.0.1:8000/agent \
      -H "Content-Type: application/json" \
      -d '{"session_id": "u1", "message": "最近 DeepSeek 有什么新模型？"}'

    {"session_id": "u1",
     "reply": "根据搜索结果，……",
     "steps": [{"type": "search", "query": "DeepSeek 新模型", "count": 3}],
     "sources": [{"title": "…", "url": "https://…"}]}

当前时间查询示例：

    {"session_id": "u1",
     "reply": "现在是 19:32，2026 年 12 月 30 日星期三。",
     "steps": [{"type": "time", "time": "2026-12-30 19:32:28",
                "weekday": "星期三", "timezone": "UTC+08:00"}],
     "sources": []}

`steps` 现在支持两种结构：

- 搜索步骤：`{"type": "search", "query": "...", "count": N}`；
- 时间步骤：`{"type": "time", "time": "YYYY-MM-DD HH:MM:SS", "weekday": "星期三", "timezone": "UTC+08:00"}`。

接口响应启用 `response_model_exclude_none=True`，所以搜索步骤不会出现空的 `time` 字段，时间步骤也不会出现空的 `query/count` 字段。

循环逻辑：带 `search_web` 与 `get_current_time` 工具请求模型 → 有 `tool_calls` 就执行对应工具、把结果作为 `role: "tool"` 追加 →
再次请求，直到模型不再调用工具；最多 `CHATBOT_AGENT_MAX_STEPS` 轮，超限后强制"基于已有结果直接回答"。

搜索失败不会 500：`search_web` 返回 `{"error": ...}` 交给模型，由模型决定如何解释；
同一 URL 只保留一条 `sources`，每条摘要截断 500 字。

当前日期时间由 `llm.build_messages()` 在每次调用时注入 system prompt（例如“当前日期时间：2026-12-30 19:32:28（星期三，UTC+08:00）（服务器本地时间）”），模型即使不调用工具也能正确回答今天日期；需要精确时间或用户明确要求时，Agent 可调用 `get_current_time`，工具返回结构化时间字段，模型再据此作答。时间来自服务器本地时钟（当前环境为 UTC+08:00），测试通过固定时钟和 `time_fn` 注入保证稳定。

Agent 与普通对话共用同一个会话存储：一轮结束后，`用户消息 + 最终回复` 由 `append_turn` 在同一事务写入，
所以 `/sessions/{id}/messages` 能看到 Agent 的对话历史。
