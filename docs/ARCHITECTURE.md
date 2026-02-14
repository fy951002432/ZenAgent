# 系统架构与交互流程文档

> 本文档详细说明 OpenClaw-禅道集成系统的整体架构和各组件之间的交互流程

---

## 目录

1. [系统架构概览](#1-系统架构概览)
2. [核心组件说明](#2-核心组件说明)
3. [数据流向](#3-数据流向)
4. [API交互流程](#4-api交互流程)
5. [Agent与服务交互](#5-agent与服务交互)
6. [认证机制](#6-认证机制)
7. [部署架构](#7-部署架构)

---

## 1. 系统架构概览

### 1.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              OpenClaw 系统                                   │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                           Web Layer (FastAPI)                         │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │  │
│  │  │ /api/v1/    │  │ /api/v1/    │  │ /api/v1/    │  │ /api/v1/    │  │  │
│  │  │   agents    │  │   zentao    │  │  products   │  │   tasks     │  │  │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  │  │
│  └─────────┼────────────────┼────────────────┼────────────────┼─────────┘  │
│            │                │                │                │            │
│            ▼                ▼                ▼                ▼            │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        Core Layer (核心层)                            │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐       │  │
│  │  │ AgentOrchestrator│  │ ContextManager  │  │   BaseAgent     │       │  │
│  │  │     编排器       │  │   上下文管理     │  │    Agent基类    │       │  │
│  │  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘       │  │
│  └───────────┼───────────────────┼───────────────────┼──────────────────┘  │
│              │                   │                   │                     │
│              ▼                   ▼                   ▼                     │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        Agent Layer (Agent层)                          │  │
│  │                                                                       │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │  │
│  │  │ 项目经理  │ │ 产品经理  │ │前端工程师 │ │后端工程师 │ │ 测试工程师│   │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘   │  │
│  └───────┼────────────┼────────────┼────────────┼────────────┼──────────┘  │
│          │            │            │            │            │             │
│          └────────────┴────────────┼────────────┴────────────┘             │
│                                    │                                       │
│                                    ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        API Layer (API层)                              │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐       │  │
│  │  │ ZenTaoAPIClient │  │  TokenManager   │  │   Exceptions    │       │  │
│  │  │   API客户端      │  │   Token管理     │  │    异常定义     │       │  │
│  │  └────────┬────────┘  └────────┬────────┘  └─────────────────┘       │  │
│  └───────────┼───────────────────┼──────────────────────────────────────┘  │
│              │                   │                                         │
└──────────────┼───────────────────┼─────────────────────────────────────────┘
               │                   │
               ▼                   ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                           禅道服务器 (ZenTao)                                 │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                      RESTful API v2 (/api.php/v2)                      │  │
│  │                                                                        │  │
│  │  /users/login  /products  /projects  /executions  /tasks  /bugs       │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                           数据库 (MySQL)                               │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| Web层 | FastAPI | 高性能异步Web框架 |
| 数据验证 | Pydantic | 数据模型和验证 |
| HTTP客户端 | Requests/HTTPX | 同步/异步HTTP请求 |
| 任务队列 | Celery + Redis | 异步任务处理 |
| 日志 | Loguru | 结构化日志 |
| 重试机制 | Tenacity | 请求重试 |

---

## 2. 核心组件说明

### 2.1 Web Layer (Web层)

```
src/web/
├── app.py          # FastAPI应用工厂
├── schemas.py      # Pydantic数据模型
└── routes/
    ├── agents.py   # Agent管理路由
    ├── zentao.py   # 禅道API直接路由
    ├── products.py # 产品管理路由
    └── tasks.py    # 任务管理路由
```

**职责:**
- 接收HTTP请求
- 参数验证和转换
- 路由分发
- 响应格式化

### 2.2 Core Layer (核心层)

```
src/core/
├── base_agent.py       # Agent抽象基类
├── orchestrator.py     # Agent编排器
└── context_manager.py  # 上下文管理器
```

**AgentOrchestrator (编排器)**
- 解析请求意图
- 确定执行Agent
- 任务分发和调度
- 并行执行管理
- 结果聚合

**ContextManager (上下文管理器)**
- 全局状态管理
- Agent间数据共享
- 会话上下文维护

**BaseAgent (Agent基类)**
- 定义Agent接口规范
- 状态管理
- 任务执行包装
- 历史记录

### 2.3 Agent Layer (Agent层)

```
src/agents/
├── project_manager.py   # 项目经理Agent
├── product_manager.py   # 产品经理Agent
├── frontend_engineer.py # 前端工程师Agent
├── backend_engineer.py  # 后端工程师Agent
├── ui_designer.py       # UI设计师Agent
└── test_engineer.py     # 测试工程师Agent
```

**Agent职责分工:**

| Agent | 核心职责 | 操作对象 |
|-------|----------|----------|
| ProjectManager | 项目规划、执行管理 | Project, Execution, Task |
| ProductManager | 产品规划、需求管理 | Product, Story, Plan |
| FrontendEngineer | 前端开发任务 | Task, Bug |
| BackendEngineer | 后端开发任务 | Task, Bug |
| UIDesigner | UI设计任务 | Task, Doc |
| TestEngineer | 测试执行、Bug管理 | Bug, TestCase, TestTask |

### 2.4 API Layer (API层)

```
src/api/
├── client.py           # 禅道API客户端
├── client_factory.py   # 客户端工厂
├── auth.py             # 认证管理
└── exceptions.py       # 异常定义
```

**ZenTaoAPIClient**
- 封装禅道RESTful API
- Token自动管理
- 请求重试机制
- 统一错误处理

---

## 3. 数据流向

### 3.1 请求处理流程

```
┌──────────┐
│  Client  │
└────┬─────┘
     │ HTTP Request
     ▼
┌──────────────────────────────────────────────────────────────┐
│                        FastAPI Router                         │
│  1. 路由匹配                                                   │
│  2. 参数解析 (Pydantic Schema)                                │
│  3. 依赖注入 (Orchestrator)                                   │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      AgentOrchestrator                        │
│  1. 确定目标Agent                                             │
│  2. 构建任务请求                                              │
│  3. 选择执行模式 (顺序/并行)                                   │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                          Agent                                │
│  1. 状态变更 (IDLE → BUSY)                                    │
│  2. 执行process_task()                                        │
│  3. 调用API Client                                            │
│  4. 记录任务历史                                              │
│  5. 状态恢复 (BUSY → IDLE)                                    │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      ZenTaoAPIClient                          │
│  1. 确保已认证                                                │
│  2. 构建HTTP请求                                              │
│  3. 发送请求到禅道                                            │
│  4. 处理响应/错误                                             │
│  5. Token过期自动重试                                         │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                        禅道服务器                              │
│  1. 验证Token                                                 │
│  2. 执行业务逻辑                                              │
│  3. 返回结果                                                  │
└──────────────────────────────────────────────────────────────┘
```

### 3.2 数据模型转换

```
HTTP Request Body (JSON)
        │
        ▼
┌─────────────────┐
│ Pydantic Schema │  ← 参数验证和类型转换
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Task Dict     │  ← 内部任务格式
│ {action, params}│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  API Request    │  ← 禅道API格式
│ {name, model...}│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ZenTao Response │  ← 禅道返回数据
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Result Dict    │  ← 统一结果格式
│{success, data}  │
└────────┬────────┘
         │
         ▼
HTTP Response Body (JSON)
```

---

## 4. API交互流程

### 4.1 直接API调用 (通过 /zentao 路由)

```
Client                    FastAPI                   ZenTaoAPIClient              ZenTao
  │                          │                            │                        │
  │ POST /zentao/products    │                            │                        │
  │ {name, token}            │                            │                        │
  │─────────────────────────▶│                            │                        │
  │                          │                            │                        │
  │                          │ get_client_from_token()    │                        │
  │                          │───────────────────────────▶│                        │
  │                          │                            │                        │
  │                          │                            │ POST /api.php/v2/products
  │                          │                            │───────────────────────▶│
  │                          │                            │                        │
  │                          │                            │◀───────────────────────│
  │                          │◀───────────────────────────│                        │
  │◀─────────────────────────│                            │                        │
  │                          │                            │                        │
```

### 4.2 Agent调用 (通过 /agents 路由)

```
Client                FastAPI              Orchestrator           Agent            ZenTaoAPI
  │                      │                      │                   │                  │
  │ POST /agents/        │                      │                   │                  │
  │ project_manager/     │                      │                   │                  │
  │ execute              │                      │                   │                  │
  │─────────────────────▶│                      │                   │                  │
  │                      │                      │                   │                  │
  │                      │ process(request)    │                   │                  │
  │                      │─────────────────────▶│                   │                  │
  │                      │                      │                   │                  │
  │                      │                      │ execute(task)     │                  │
  │                      │                      │──────────────────▶│                  │
  │                      │                      │                   │                  │
  │                      │                      │                   │ create_project() │
  │                      │                      │                   │─────────────────▶│
  │                      │                      │                   │                  │
  │                      │                      │                   │◀─────────────────│
  │                      │                      │◀──────────────────│                  │
  │                      │◀─────────────────────│                   │                  │
  │◀─────────────────────│                      │                   │                  │
  │                      │                      │                   │                  │
```

---

## 5. Agent与服务交互

### 5.1 Agent调用API的内部流程

```python
# 1. Agent接收任务
class ProjectManagerAgent(BaseAgent):
    def process_task(self, task):
        action = task.get("action")
        params = task.get("params", {})

        if action == "create_project":
            return self._create_project(params)

    # 2. 调用具体方法
    def _create_project(self, params):
        try:
            # 3. 通过API Client调用禅道
            project = self.api_client.create_project(**params)

            # 4. 更新Agent上下文
            self.update_context("last_project_id", project.get("id"))

            # 5. 返回结果
            return {"success": True, "data": project}
        except Exception as e:
            return {"success": False, "error": str(e)}
```

### 5.2 API Client内部流程

```python
class ZenTaoAPIClient:
    def create_project(self, name, model="scrum", **kwargs):
        # 1. 确保已认证
        self.ensure_authenticated()

        # 2. 构建请求数据
        data = {"name": name, "model": model, **kwargs}

        # 3. 发送请求 (带重试机制)
        return self.request("POST", "/projects", data=data)

    @retry(stop=stop_after_attempt(3))
    def request(self, method, endpoint, data=None):
        url = f"{self.base_url}/api.php/v2{endpoint}"

        # 4. 添加Token到Header
        self.session.headers['Token'] = self.token_manager.token

        # 5. 发送HTTP请求
        response = self.session.request(method, url, json=data)

        # 6. 处理401自动重新认证
        if response.status_code == 401:
            self.authenticate()
            response = self.session.request(method, url, json=data)

        # 7. 处理响应
        return self._handle_response(response)
```

### 5.3 Agent间协作流程

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          典型协作场景                                    │
│                                                                         │
│  产品经理                项目经理                 开发工程师              │
│     │                      │                        │                   │
│     │ 1. 创建产品          │                        │                   │
│     │─────────────────────▶│                        │                   │
│     │                      │                        │                   │
│     │ 2. 创建需求          │                        │                   │
│     │─────────────────────▶│                        │                   │
│     │                      │                        │                   │
│     │                      │ 3. 创建项目            │                   │
│     │                      │───────────────────────▶│                   │
│     │                      │                        │                   │
│     │                      │ 4. 创建执行/迭代       │                   │
│     │                      │───────────────────────▶│                   │
│     │                      │                        │                   │
│     │                      │ 5. 创建任务并分配      │                   │
│     │                      │───────────────────────▶│                   │
│     │                      │                        │                   │
│     │                      │                        │ 6. 开始任务       │
│     │                      │                        │──────────────────▶│
│     │                      │                        │                   │
│     │                      │                        │ 7. 完成任务       │
│     │                      │                        │──────────────────▶│
│     │                      │                        │                   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 6. 认证机制

### 6.1 Token认证流程

```
┌──────────┐     ┌──────────┐     ┌──────────────┐     ┌──────────┐
│  Client  │     │ FastAPI  │     │ TokenManager │     │  ZenTao  │
└────┬─────┘     └────┬─────┘     └──────┬───────┘     └────┬─────┘
     │                │                  │                  │
     │ POST /auth/login                  │                  │
     │ {account, password}               │                  │
     │───────────────▶│                  │                  │
     │                │                  │                  │
     │                │ authenticate()   │                  │
     │                │─────────────────▶│                  │
     │                │                  │                  │
     │                │                  │ POST /users/login│
     │                │                  │─────────────────▶│
     │                │                  │                  │
     │                │                  │◀─────────────────│
     │                │                  │ {token: "xxx"}   │
     │                │                  │                  │
     │                │                  │ store_token()    │
     │                │◀─────────────────│                  │
     │◀───────────────│                  │                  │
     │ {token: "xxx"} │                  │                  │
     │                │                  │                  │
```

### 6.2 Token自动刷新

```python
def request(self, method, endpoint, data=None, retry_auth=True):
    # 发送请求
    response = self.session.request(method, url, json=data)

    # Token过期自动重新认证
    if response.status_code == 401 and retry_auth:
        logger.warning("Token expired, re-authenticating...")

        # 清除旧Token
        self.token_manager.clear_token()

        # 重新认证
        self.authenticate()

        # 更新Header
        self.session.headers['Token'] = self.token_manager.token

        # 重试请求
        response = self.session.request(method, url, json=data)

    return self._handle_response(response)
```

### 6.3 动态认证模式

系统支持两种认证方式：

**方式1: 全局Token (推荐)**
```bash
# 先登录获取Token
POST /api/v1/zentao/auth/login
{"account": "pm", "password": "xxx"}

# 后续请求携带Token
GET /api/v1/zentao/products?token=xxx
```

**方式2: 请求级认证**
```bash
# 每个请求携带账号密码
POST /api/v1/zentao/products
{
  "name": "产品名",
  "auth": {"account": "pm", "password": "xxx"}
}
```

---

## 7. 部署架构

### 7.1 单机部署

```
┌─────────────────────────────────────────────────────────────┐
│                        服务器                                │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    Docker Compose                    │   │
│  │                                                      │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌───────────┐  │   │
│  │  │   API服务    │  │ Celery Worker│  │   Redis   │  │   │
│  │  │  (FastAPI)   │  │  (异步任务)   │  │  (消息队列)│  │   │
│  │  │   :8000      │  │              │  │   :6379   │  │   │
│  │  └──────────────┘  └──────────────┘  └───────────┘  │   │
│  │                                                      │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │   禅道服务器     │
                    │  (外部服务)      │
                    └─────────────────┘
```

### 7.2 Docker Compose配置

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ZENTAO_SERVER_URL=${ZENTAO_SERVER_URL}
      - ZENTAO_ACCOUNT=${ZENTAO_ACCOUNT}
      - ZENTAO_PASSWORD=${ZENTAO_PASSWORD}
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis

  celery-worker:
    build: .
    command: celery -A src.tasks.celery_app worker --loglevel=info
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

### 7.3 生产环境部署

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           负载均衡器 (Nginx)                             │
│                              :80 / :443                                 │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                 ┌───────────────┼───────────────┐
                 │               │               │
                 ▼               ▼               ▼
          ┌───────────┐   ┌───────────┐   ┌───────────┐
          │ API实例1  │   │ API实例2  │   │ API实例3  │
          │  :8000    │   │  :8000    │   │  :8000    │
          └─────┬─────┘   └─────┬─────┘   └─────┬─────┘
                │               │               │
                └───────────────┼───────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │    Redis Cluster      │
                    │    (消息队列/缓存)     │
                    └───────────────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │   Celery Workers      │
                    │   (多实例并行处理)     │
                    └───────────────────────┘
```

### 7.4 启动命令

**开发环境:**
```bash
# 启动本地服务器
python run_local_server.py
# 服务运行在 http://127.0.0.1:8001
```

**生产环境:**
```bash
# 使用Gunicorn + Uvicorn
gunicorn src.asgi:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000

# 或使用Docker
docker-compose up -d
```

---

## 附录: 关键文件索引

| 文件 | 说明 |
|------|------|
| `src/main.py` | 程序入口 |
| `src/asgi.py` | ASGI入口 (生产环境) |
| `src/web/app.py` | FastAPI应用工厂 |
| `src/web/routes/zentao.py` | 禅道API路由 |
| `src/web/routes/agents.py` | Agent管理路由 |
| `src/core/orchestrator.py` | Agent编排器 |
| `src/core/base_agent.py` | Agent基类 |
| `src/api/client.py` | 禅道API客户端 |
| `src/api/auth.py` | 认证管理 |
| `config/settings.yaml` | 系统配置 |
| `config/agent_roles.yaml` | Agent角色配置 |
