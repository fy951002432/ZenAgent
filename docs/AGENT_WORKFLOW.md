# Agent 调用流程文档

> 本文档详细说明 OpenClaw 多Agent系统的调用流程和工作机制

---

## 目录

1. [系统概述](#1-系统概述)
2. [Agent角色说明](#2-agent角色说明)
3. [调用流程详解](#3-调用流程详解)
4. [任务处理流程](#4-任务处理流程)
5. [并行执行机制](#5-并行执行机制)
6. [上下文管理](#6-上下文管理)
7. [错误处理](#7-错误处理)
8. [使用示例](#8-使用示例)

---

## 1. 系统概述

OpenClaw-禅道集成系统采用多Agent协作架构，通过6个专业化Agent角色协同完成项目管理任务。

### 核心组件

```
┌─────────────────────────────────────────────────────────────┐
│                      OpenClaw 系统                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐    ┌──────────────────┐    ┌───────────┐  │
│  │   FastAPI   │───▶│  AgentOrchestrator│───▶│  Agents   │  │
│  │   Web层     │    │     编排器        │    │  Agent群  │  │
│  └─────────────┘    └──────────────────┘    └───────────┘  │
│         │                    │                     │        │
│         │                    │                     │        │
│         ▼                    ▼                     ▼        │
│  ┌─────────────┐    ┌──────────────────┐    ┌───────────┐  │
│  │   Schemas   │    │  ContextManager  │    │ ZenTaoAPI │  │
│  │   数据模型   │    │    上下文管理     │    │   Client  │  │
│  └─────────────┘    └──────────────────┘    └───────────┘  │
│                                                     │        │
└─────────────────────────────────────────────────────│────────┘
                                                      │
                                                      ▼
                                              ┌───────────────┐
                                              │  禅道服务器    │
                                              │  ZenTao API   │
                                              └───────────────┘
```

---

## 2. Agent角色说明

### 2.1 Agent角色列表

| Agent | 角色标识 | 职责 | 主要能力 |
|-------|----------|------|----------|
| 项目经理 | `project_manager` | 项目规划、执行管理、任务分配 | create_project, create_execution, create_task, assign_task |
| 产品经理 | `product_manager` | 产品规划、需求管理、计划管理 | create_product, create_story, create_plan |
| 前端工程师 | `frontend_engineer` | 前端开发、UI实现 | update_task, create_bug, resolve_bug |
| 后端工程师 | `backend_engineer` | 后端开发、API实现 | update_task, create_bug, resolve_bug |
| UI设计师 | `ui_designer` | UI设计、设计评审 | create_task (design), upload_doc |
| 测试工程师 | `test_engineer` | 测试执行、Bug提交 | create_bug, create_testcase, execute_test |

### 2.2 Agent能力矩阵

```
                    项目经理  产品经理  前端工程师  后端工程师  UI设计师  测试工程师
create_project        ✓
update_project        ✓
create_execution      ✓
create_task           ✓                                        ✓
update_task           ✓         ✓         ✓          ✓         ✓         ✓
assign_task           ✓
start_task            ✓         ✓         ✓          ✓         ✓         ✓
finish_task           ✓         ✓         ✓          ✓         ✓         ✓
create_product                  ✓
create_story                    ✓
create_plan                     ✓
create_bug                                ✓          ✓                   ✓
resolve_bug                               ✓          ✓
create_testcase                                                          ✓
execute_test                                                             ✓
```

### 2.3 Agent权限说明

每个Agent拥有特定的权限集，格式为 `resource:action`：

```python
# 项目经理权限
permissions = [
    "project:create", "project:update", "project:read",
    "execution:create", "execution:update", "execution:read",
    "task:create", "task:update", "task:read", "task:assign"
]

# 产品经理权限
permissions = [
    "product:create", "product:update", "product:read",
    "story:create", "story:update", "story:read",
    "plan:create", "plan:update", "plan:read"
]

# 测试工程师权限
permissions = [
    "bug:create", "bug:update", "bug:read",
    "testcase:create", "testcase:update", "testcase:read",
    "testtask:create", "testtask:execute"
]
```

---

## 3. 调用流程详解

### 3.1 单Agent调用流程

```
┌──────────┐     ┌──────────┐     ┌────────────┐     ┌───────┐     ┌────────┐
│  Client  │     │ FastAPI  │     │Orchestrator│     │ Agent │     │ ZenTao │
└────┬─────┘     └────┬─────┘     └─────┬──────┘     └───┬───┘     └───┬────┘
     │                │                 │                │             │
     │ POST /agents/  │                 │                │             │
     │ project_manager│                 │                │             │
     │ /execute       │                 │                │             │
     │───────────────▶│                 │                │             │
     │                │                 │                │             │
     │                │ process(request)│                │             │
     │                │────────────────▶│                │             │
     │                │                 │                │             │
     │                │                 │ get_agent()    │             │
     │                │                 │───────────────▶│             │
     │                │                 │                │             │
     │                │                 │ can_execute?   │             │
     │                │                 │───────────────▶│             │
     │                │                 │◀───────────────│             │
     │                │                 │                │             │
     │                │                 │ execute(task)  │             │
     │                │                 │───────────────▶│             │
     │                │                 │                │             │
     │                │                 │                │ API Request │
     │                │                 │                │────────────▶│
     │                │                 │                │◀────────────│
     │                │                 │                │             │
     │                │                 │◀───────────────│             │
     │                │◀────────────────│                │             │
     │◀───────────────│                 │                │             │
     │                │                 │                │             │
```

### 3.2 调用步骤说明

**Step 1: 客户端发起请求**
```bash
POST /api/v1/agents/project_manager/execute
Content-Type: application/json

{
  "action": "create_project",
  "params": {
    "name": "新项目",
    "model": "scrum",
    "begin": "2026-02-13",
    "end": "2026-05-13",
    "products": [1]
  }
}
```

**Step 2: FastAPI路由处理**
```python
# src/web/routes/agents.py
@router.post("/{agent_name}/execute")
async def execute_agent(agent_name: str, request: AgentExecuteRequest):
    agent = orchestrator.get_agent(agent_name)
    if not agent.can_execute_action(request.action):
        raise HTTPException(400, "Agent does not support this action")

    task_request = {
        "action": request.action,
        "params": request.params,
        "agents": [agent_name]
    }
    result = orchestrator.process(task_request)
    return result
```

**Step 3: 编排器分发任务**
```python
# src/core/orchestrator.py
def process(self, request):
    agent_names = self._determine_agents(request)
    results = self._execute_sequential(agent_names, request)
    return {"success": True, "results": results}
```

**Step 4: Agent执行任务**
```python
# src/agents/project_manager.py
def process_task(self, task):
    action = task.get("action")
    params = task.get("params", {})

    if action == "create_project":
        project = self.api_client.create_project(**params)
        return {"success": True, "data": project}
```

**Step 5: 调用禅道API**
```python
# src/api/client.py
def create_project(self, name, model="scrum", **kwargs):
    self.ensure_authenticated()
    data = {"name": name, "model": model, **kwargs}
    return self.request("POST", "/projects", data=data)
```

---

## 4. 任务处理流程

### 4.1 Agent状态机

```
                    ┌─────────┐
                    │  IDLE   │◀──────────────────┐
                    └────┬────┘                   │
                         │                        │
                    execute()                     │
                         │                        │
                         ▼                        │
                    ┌─────────┐              成功完成
                    │  BUSY   │───────────────────┤
                    └────┬────┘                   │
                         │                        │
                    发生异常                       │
                         │                        │
                         ▼                        │
                    ┌─────────┐              恢复  │
                    │  ERROR  │───────────────────┘
                    └─────────┘
```

### 4.2 任务生命周期

```python
class BaseAgent:
    def execute(self, task):
        # 1. 状态变更为BUSY
        self.state = AgentState.BUSY
        self.current_task = task
        task["start_time"] = datetime.now().isoformat()

        try:
            # 2. 执行具体任务
            result = self.process_task(task)
            result["success"] = True

            # 3. 状态恢复为IDLE
            self.state = AgentState.IDLE

            # 4. 记录任务历史
            self._record_task(task, result)
            return result

        except Exception as e:
            # 5. 异常处理
            self.state = AgentState.ERROR
            error_result = {"success": False, "error": str(e)}
            self._record_task(task, error_result)
            return error_result

        finally:
            self.current_task = None
```

### 4.3 任务历史记录

每个Agent维护最近100条任务执行记录：

```python
{
    "task": {
        "action": "create_project",
        "params": {"name": "新项目", ...},
        "start_time": "2026-02-13T10:30:00"
    },
    "result": {
        "success": true,
        "data": {"id": 1, "name": "新项目", ...}
    },
    "timestamp": "2026-02-13T10:30:05",
    "agent": "项目经理",
    "role": "project_manager"
}
```

---

## 5. 并行执行机制

### 5.1 并行执行流程

```
┌──────────┐     ┌────────────┐     ┌─────────────────────────────────┐
│  Client  │     │Orchestrator│     │         ThreadPoolExecutor       │
└────┬─────┘     └─────┬──────┘     │  ┌───────┐ ┌───────┐ ┌───────┐  │
     │                 │            │  │Agent1 │ │Agent2 │ │Agent3 │  │
     │                 │            │  └───┬───┘ └───┬───┘ └───┬───┘  │
     │ parallel_execute│            │      │         │         │      │
     │────────────────▶│            │      │         │         │      │
     │                 │            │      │         │         │      │
     │                 │ submit()   │      │         │         │      │
     │                 │───────────▶│      │         │         │      │
     │                 │            │      │         │         │      │
     │                 │            │  execute()  execute()  execute() │
     │                 │            │      │         │         │      │
     │                 │            │      ▼         ▼         ▼      │
     │                 │            │   [并行执行禅道API调用]          │
     │                 │            │      │         │         │      │
     │                 │ as_completed()    │         │         │      │
     │                 │◀──────────────────┴─────────┴─────────┘      │
     │                 │            │                                  │
     │◀────────────────│            │                                  │
     │                 │            └──────────────────────────────────┘
```

### 5.2 并行执行代码

```python
def _execute_parallel(self, agent_names, request):
    results = {}
    futures = {}

    task_data = {
        "action": request.get("action"),
        "params": request.get("params", {}),
        "context": request.get("context", {})
    }

    # 提交所有任务到线程池
    for agent_name in agent_names:
        agent = self.agents.get(agent_name)
        future = self.executor.submit(
            self._execute_agent_wrapper,
            agent,
            task_data
        )
        futures[future] = agent_name

    # 收集结果
    for future in as_completed(futures):
        agent_name = futures[future]
        try:
            result = future.result()
            results[agent_name] = result
        except Exception as e:
            results[agent_name] = {"success": False, "error": str(e)}

    return results
```

### 5.3 并行执行示例

```bash
POST /api/v1/agents/execute-parallel
Content-Type: application/json

{
  "tasks": [
    {
      "agents": ["product_manager"],
      "action": "create_story",
      "params": {"productID": 1, "title": "用户登录", "spec": "描述"}
    },
    {
      "agents": ["product_manager"],
      "action": "create_story",
      "params": {"productID": 1, "title": "用户注册", "spec": "描述"}
    },
    {
      "agents": ["ui_designer"],
      "action": "create_task",
      "params": {"executionID": 1, "name": "登录页设计", "type": "design"}
    }
  ],
  "timeout": 300
}
```

---

## 6. 上下文管理

### 6.1 上下文层级

```
┌─────────────────────────────────────────────────────────┐
│                    全局上下文                            │
│              (ContextManager)                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  agent:project_manager:info                      │   │
│  │  agent:product_manager:info                      │   │
│  │  _last_execution_time                            │   │
│  └─────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────┤
│                    Agent上下文                          │
│              (Agent.context)                            │
│  ┌─────────────────────────────────────────────────┐   │
│  │  last_project_id: 1                              │   │
│  │  last_execution_id: 2                            │   │
│  │  current_sprint: "Sprint 1"                      │   │
│  └─────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────┤
│                    任务上下文                           │
│              (task.context)                             │
│  ┌─────────────────────────────────────────────────┐   │
│  │  priority: "high"                                │   │
│  │  requester: "pm"                                 │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### 6.2 上下文操作API

```bash
# 设置上下文
POST /api/v1/agents/project_manager/context
{
  "key": "current_project_id",
  "value": 1
}

# 获取上下文
GET /api/v1/agents/project_manager/context/current_project_id
```

### 6.3 顺序执行时的上下文传递

```python
def _execute_sequential(self, agent_names, request):
    results = {}
    shared_context = {}  # 共享上下文

    for agent_name in agent_names:
        agent = self.agents.get(agent_name)

        # 合并共享上下文
        task = {
            "action": request.get("action"),
            "params": request.get("params", {}),
            "context": {**shared_context, **request.get("context", {})}
        }

        result = agent.execute(task)
        results[agent_name] = result

        # 更新共享上下文
        if result.get("success") and isinstance(result.get("data"), dict):
            shared_context.update(result["data"])

    return results
```

---

## 7. 错误处理

### 7.1 错误类型

| 错误类型 | 说明 | HTTP状态码 |
|----------|------|------------|
| AuthenticationError | 认证失败 | 401 |
| TokenExpiredError | Token过期 | 401 |
| ResourceNotFoundError | 资源不存在 | 404 |
| ValidationError | 参数验证失败 | 400/422 |
| PermissionDeniedError | 权限不足 | 403 |
| ServerError | 服务器错误 | 500 |
| NetworkError | 网络错误 | 500 |

### 7.2 错误处理流程

```python
def process_task(self, task):
    action = task.get("action")
    params = task.get("params", {})

    try:
        if action == "create_project":
            result = self._create_project(params)
        else:
            result = {"success": False, "error": f"Unknown action: {action}"}
        return result

    except AuthenticationError as e:
        return {"success": False, "error": f"认证失败: {str(e)}"}
    except ResourceNotFoundError as e:
        return {"success": False, "error": f"资源不存在: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
```

### 7.3 自动重试机制

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((RequestException, NetworkError))
)
def request(self, method, endpoint, data=None, params=None):
    # Token过期自动重新认证
    if response.status_code == 401 and retry_auth:
        self.token_manager.clear_token()
        self.authenticate()
        # 重试请求
        response = self.session.request(...)

    return self._handle_response(response)
```

---

## 8. 使用示例

### 8.1 完整项目创建流程

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. 登录获取Token
auth_resp = requests.post(f"{BASE_URL}/zentao/auth/login", json={
    "account": "pm",
    "password": "your_password"
})
token = auth_resp.json()["token"]

# 2. 产品经理创建产品
product_resp = requests.post(f"{BASE_URL}/agents/product_manager/execute", json={
    "action": "create_product",
    "params": {
        "name": "电商系统",
        "type": "normal",
        "desc": "全渠道电商平台"
    }
})
product_id = product_resp.json()["results"]["product_manager"]["data"]["id"]

# 3. 项目经理创建项目
project_resp = requests.post(f"{BASE_URL}/agents/project_manager/execute", json={
    "action": "create_project",
    "params": {
        "name": "电商系统一期",
        "model": "scrum",
        "begin": "2026-02-13",
        "end": "2026-05-13",
        "products": [product_id]
    }
})
project_id = project_resp.json()["results"]["project_manager"]["data"]["id"]

# 4. 项目经理创建执行/迭代
execution_resp = requests.post(f"{BASE_URL}/agents/project_manager/execute", json={
    "action": "create_execution",
    "params": {
        "project": project_id,
        "name": "Sprint 1",
        "begin": "2026-02-13",
        "end": "2026-02-27"
    }
})
execution_id = execution_resp.json()["results"]["project_manager"]["data"]["id"]

# 5. 产品经理创建需求
story_resp = requests.post(f"{BASE_URL}/agents/product_manager/execute", json={
    "action": "create_story",
    "params": {
        "productID": product_id,
        "title": "用户登录功能",
        "spec": "用户可以通过账号密码登录系统"
    }
})

# 6. 项目经理创建任务并分配
task_resp = requests.post(f"{BASE_URL}/agents/project_manager/execute", json={
    "action": "create_task",
    "params": {
        "executionID": execution_id,
        "name": "实现登录接口",
        "type": "devel",
        "assignedTo": "dev1",
        "estimate": 8
    }
})
```

### 8.2 并行创建多个需求

```python
# 并行创建多个需求
parallel_resp = requests.post(f"{BASE_URL}/agents/execute-parallel", json={
    "tasks": [
        {
            "agents": ["product_manager"],
            "action": "create_story",
            "params": {"productID": 1, "title": "用户登录", "spec": "登录功能描述"}
        },
        {
            "agents": ["product_manager"],
            "action": "create_story",
            "params": {"productID": 1, "title": "用户注册", "spec": "注册功能描述"}
        },
        {
            "agents": ["product_manager"],
            "action": "create_story",
            "params": {"productID": 1, "title": "密码找回", "spec": "找回功能描述"}
        }
    ],
    "timeout": 300
})
```

### 8.3 任务生命周期管理

```python
# 1. 创建任务
task = requests.post(f"{BASE_URL}/agents/project_manager/execute", json={
    "action": "create_task",
    "params": {"executionID": 1, "name": "开发任务", "estimate": 8}
}).json()["results"]["project_manager"]["data"]

task_id = task["id"]

# 2. 启动任务
requests.put(f"{BASE_URL}/zentao/tasks/{task_id}/start", json={
    "realStarted": "2026-02-14",
    "token": token
})

# 3. 完成任务
requests.put(f"{BASE_URL}/zentao/tasks/{task_id}/finish", json={
    "currentConsumed": 6,
    "consumed": 6,
    "token": token
})

# 4. 关闭任务
requests.put(f"{BASE_URL}/zentao/tasks/{task_id}/close", json={
    "comment": "任务已验收",
    "token": token
})
```
