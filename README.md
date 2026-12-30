# Chatbot Agent（Vue 3 + FastAPI）

一个全栈聊天应用：后端是 FastAPI 服务（多会话、流式输出、SQLite 持久化），
并且支持 **Agent 模式**——模型可以自己调用 `search_web` 联网搜索、调用 `get_current_time` 查询当前时间，返回答案的同时给出工具步骤和引用来源；
也可以给会话手动命名，把关键回答加入「我的收藏」，之后从收藏页回到原会话查看对应回答；
前端是 Vue 3 + Vue Router + Pinia 写的聊天界面，构建后由后端在 8000 端口托管。

## 功能

- **普通对话**：`/chat`（一次性）与 `/chat/stream`（流式，前端逐字渲染）
- **Agent 模式**：`/agent` 带 `search_web`、`get_current_time` 两个工具循环，最多 5 轮，响应含 `steps`（搜索/时间步骤）与 `sources`（来源链接）；工具过程默认折叠为一行摘要（如「已搜索 N 次 · M 条来源」或「已查时间 N 次」），可展开查看步骤和来源、再收起，展开时限高滚动，不再遮挡聊天区
- **当前日期时间**：每次模型请求都会把服务器本地日期、时间、星期和时区动态注入 system prompt；Agent 还可以调用 `get_current_time` 工具核对精确时间，避免模型凭训练记忆猜日期
- **会话管理**：列表、新建、切换、删除；新建会话立即保存，删除会连同消息一起删除；历史消息持久化到 SQLite（SQLAlchemy ORM）
- **会话命名**：会话可手动起名（最多 50 字，留空恢复显示会话 ID）；在左侧会话栏点 ✎、聊天页标题旁点「重命名」、或在「会话」管理页点「重命名」都可以修改；名称保存在 `sessions.title`，旧 `chat.db` 启动时自动补列，不改动原有消息
- **历史搜索**：`GET /sessions/{id}/messages?keyword=` 按关键词过滤
- **回答收藏**：每条助手回答可点「☆ 收藏 / ★ 已收藏」；左侧会话栏左下角「我的收藏」进入收藏页（`/bookmarks`），展示原会话、原问题、回答与收藏时间，可「查看原会话」定位并高亮该回答，也可取消收藏；收藏与消息、会话关联并持久化到 `favorites` 表
- **前端页面**：`/chat/:sessionId?`、`/history`（会话管理）、`/bookmarks`（我的收藏）、404 页；窄屏可用
- **离线测试**：84 个用例，不联网、不需要真实 API Key

## 目录结构

    .
    ├── backend/                 # FastAPI 服务
    │   ├── src/chatbot/
    │   │   ├── app/             # main（路由）/ agent / tools / store / models / schemas / deps
    │   │   ├── clock.py         # 当前日期时间上下文（system prompt / get_current_time）
    │   │   ├── config.py        # 全部可变配置
    │   │   └── llm.py           # 模型调用封装
    │   ├── tests/               # 84 个离线测试
    │   ├── pyproject.toml
    │   └── README.md            # 后端详细文档（接口、数据库、Agent 说明）
    └── frontend/                # Vue 3 前端
        ├── src/
        │   ├── api/             # base.js（接口前缀）/ client.js（统一请求）/ stream.js（流式读取）
        │   ├── stores/          # chat.js（Pinia：会话、消息、收藏、steps/sources）
        │   ├── router/          # 路由表
        │   ├── components/      # SessionList / MessageList / MessageItem / MessageInput / AgentSteps / InlineRename
        │   └── views/           # ChatView / SessionsView / FavoritesView / NotFoundView
        └── vite.config.js       # @ 别名 + /api 代理

## 后端

**所有后端命令都在 `backend/` 目录下执行。**

    cd backend
    python -m venv .venv
    .venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements-dev.txt
    copy .env.example .env              # 填写 CHATBOT_API_KEY 等服务商信息
    uvicorn chatbot.app.main:app --reload

- 服务：http://127.0.0.1:8000
- 接口文档：http://127.0.0.1:8000/docs
- 测试：`pytest`（84 个用例，离线）

## 前端

### 开发模式（热更新，端口 5173）

    cd frontend
    npm install
    npm run dev

打开 http://localhost:5173 。开发态默认走 `/api`，由 Vite 代理到 `http://127.0.0.1:8000`，
所以需要同时运行后端。只有前后端分开部署时才需要设置 `VITE_API_BASE`（见 `frontend/.env.example`）。

### 生产模式（由后端托管，端口 8000）

    cd frontend
    npm run build          # 产物在 frontend/dist

然后启动后端，打开 http://127.0.0.1:8000 就是新界面：

- 生产构建默认**同源请求**（直接访问 `/chat`、`/sessions` 等），不需要设置 `VITE_API_BASE`；
- 后端起服务时会检测 `frontend/dist`，存在就托管它；
- 前端用 history 模式，后端对未知路径做 **SPA fallback**（返回 `index.html`），刷新 `/chat/u1` 不会 404；
- 兜底路由注册在所有 API 路由之后，不会吞掉 `/chat`、`/sessions`。

> 改了前端代码后，**要重新 `npm run build`** 才能在 8000 看到变化；开发时用 5173 更方便。

## 使用说明

1. 打开页面，默认进入 `/chat`；左侧是会话列表，点「＋ 新建会话」会立即保存一个新会话（刷新后仍在）。点会话右侧的 ✎，或在聊天页标题旁点「重命名」，即可手动命名；刷新后名称仍在
2. 输入框发送消息：默认走 `/chat/stream`，回复逐字出现；发送中按钮变成「停止」（AbortController）
3. 勾选 **Agent 模式** 后走 `/agent`：系统会自动注入当前日期时间，模型可能调用 `search_web` 搜索或 `get_current_time` 查时间；页面在输入框上方显示折叠摘要（如「已搜索 N 次 · M 条来源」或「已查时间 N 次」），点「展开」查看关键词、结果条数、时间结果和可点击来源，点「收起」恢复；展开区限高并内部滚动，新一轮 Agent 请求会自动折叠
4. 顶部「会话」页可以查看、重命名、删除所有会话；删除会话会连同消息和收藏一起删除，刷新后不会恢复
5. 助手回答下方点「☆ 收藏」即可收藏（再点一次取消）；从左侧栏左下角「我的收藏」进入收藏页，点「查看原会话 →」会回到对应会话并高亮那条回答；刷新后收藏仍在，删除原会话时它的收藏也会一并删除

## 配置（backend/.env）

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CHATBOT_API_KEY` | 空 | 模型与搜索接口的密钥，`SecretStr` 保存，不会出现在日志和响应里 |
| `CHATBOT_BASE_URL` | OpenAI 官方地址 | OpenAI 兼容接口地址 |
| `CHATBOT_MODEL` | `gpt-4o-mini` | 模型名 |
| `CHATBOT_SEARCH_URL` | DeepSeek 搜索接口 | 搜索工具用；换成其他搜索 API 时同步改 `tools.py` |
| `CHATBOT_AGENT_MAX_STEPS` | `5` | Agent 最多循环几轮，防止无限调用工具 |
| `CHATBOT_DB_PATH` | `chat.db` | SQLite 数据库文件 |

`.env`、`*.db`、`node_modules/`、`dist/` 都在 `.gitignore` 中，不会提交。

## 测试

    cd backend
    pytest

84 个用例全部离线：API 用 `TestClient` + 假模型客户端；Agent 用脚本化模型（先 tool_calls 再回答）；
数据库用 `tmp_path` 下的独立 SQLite 文件；会话命名见 `backend/tests/test_session_names.py`，旧库补列与名称持久化见 `test_db.py`；
收藏接口和级联、幂等、重启持久化见 `backend/tests/test_favorites.py` 与 `test_db.py`；
当前日期注入、时间格式化和 `get_current_time` 工具见 `test_clock.py`、`test_llm.py` 与 `test_agent.py`。
