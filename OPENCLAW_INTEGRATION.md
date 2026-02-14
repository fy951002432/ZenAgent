# OpenClaw + 禅道集成系统 - 交互指南（v2.0）

本文档说明 OpenClaw 的 Agent 子代理如何通过本系统的 API 与禅道进行交互。

## 服务器信息

| 服务 | 地址 | 用途 |
|------|------|------|
| 禅道 | https://your-zentao-server.com | 项目管理平台 |
| 集成API | http://localhost:8000 | Agent API服务 |

> **注意**: 请将上述地址替换为你的实际服务器地址。

## 目录

- [1. 快速开始](#1-快速开始)
- [2. Agent 账号配置](#2-agent-账号配置)
- [3. 认证流程](#3-认证流程)
- [4. Agent 接口参考](#4-agent-接口参考)
- [5. 禅道 API 端点参考](#5-禅道-api-端点参考)
- [6. 各角色操作指南](#6-各角色操作指南)
- [7. 工作流示例](#7-工作流示例)
- [8. 错误处理](#8-错误处理)

---

## 1. 快速开始

### 1.1 确认服务状态

```bash
curl http://localhost:8000/health
```

### 1.2 API 文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 1.3 基础URL

```
API_BASE = http://localhost:8000
Agent接口前缀: /api/v1/agents
禅道API前缀: /api/v1/zentao
```

---

## 2. Agent 账号配置

每个 Agent 使用独立的禅道账号，确保操作可追溯。需要在禅道中预先创建这些账号：

| Agent | 角色标识 | 禅道用户名 | 说明 |
|-------|----------|------------|------|
| 项目经理 | project_manager | your_pm_account | 项目管理权限 |
| 产品经理 | product_manager | your_pm_sub_account | 产品管理权限 |
| 前端工程师 | frontend_engineer | your_frontend_account | 任务执行权限 |
| 后端工程师 | backend_engineer | your_backend_account | 任务执行权限 |
| UI设计师 | ui_designer | your_designer_account | 设计任务权限 |
| 测试工程师 | test_engineer | your_qa_account | Bug管理权限 |

> **配置方法**: 参考 [CONFIGURATION.md](CONFIGURATION.md) 配置各 Agent 的账号密码。

---

## 3. 认证流程

### 3.1 登录获取Token

```python
import requests

API_BASE = "http://localhost:8000"

# 登录（使用你的禅道账号）
resp = requests.post(
    f"{API_BASE}/api/v1/zentao/auth/login",
    json={"account": "your_account", "password": "your_password"}
)
token = resp.json()["token"]
```

### 3.2 使用Token调用API

```python
# GET请求：token通过query参数传递
requests.get(f"{API_BASE}/api/v1/zentao/projects", params={"token": token})

# POST/PUT请求：token通过body传递
requests.post(f"{API_BASE}/api/v1/zentao/tasks", json={
    "executionID": 1, "name": "任务", "token": token
})
```

### 3.3 Token失效处理

Token有效期约2小时。失效时API返回401，需重新登录获取新Token。

### 3.4 交互流程图

```
Agent → POST /auth/login → 获取Token
     → 携带Token调用业务API → 正常响应
     → 401响应(Token失效) → 重新POST /auth/login → 获取新Token → 重试请求
```

---

## 4. Agent 接口参考

所有端点前缀: `/api/v1/agents`

### 4.1 Agent 管理接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 获取所有Agent列表 |
| `/{agent_name}` | GET | 获取Agent详情 |
| `/{agent_name}/status` | GET | 获取Agent状态 |
| `/{agent_name}/capabilities` | GET | 获取Agent能力列表 |
| `/{agent_name}/history` | GET | 获取Agent执行历史 |
| `/{agent_name}/context` | POST | 设置Agent上下文 |
| `/{agent_name}/context/{key}` | GET | 获取Agent上下文值 |

### 4.2 Agent 执行接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/{agent_name}/execute` | POST | 执行单个Agent任务 |
| `/execute-parallel` | POST | 并行执行多个Agent任务 |

### 4.3 各Agent能力详情

#### 项目经理 (project_manager) - 15个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| create_project | 创建项目 | name, model, begin, end, products |
| update_project | 更新项目 | project_id, ... |
| get_project | 获取项目详情 | project_id |
| get_projects | 获取项目列表 | page, limit |
| create_execution | 创建执行/迭代 | project, name, begin, end |
| update_execution | 更新执行 | execution_id, ... |
| get_execution | 获取执行详情 | execution_id |
| get_executions | 获取执行列表 | project_id |
| create_task | 创建任务 | executionID, name, type |
| update_task | 更新任务 | task_id, ... |
| get_task | 获取任务详情 | task_id |
| get_tasks | 获取任务列表 | execution_id |
| start_task | 启动任务 | task_id |
| finish_task | 完成任务 | task_id, currentConsumed |
| assign_task | 分配任务 | task_id, assignedTo |

#### 产品经理 (product_manager) - 12个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| create_product | 创建产品 | name, type |
| update_product | 更新产品 | product_id, ... |
| get_product | 获取产品详情 | product_id |
| get_products | 获取产品列表 | page, limit |
| create_story | 创建需求 | productID, title |
| update_story | 更新需求 | story_id, ... |
| get_story | 获取需求详情 | story_id |
| get_stories | 获取需求列表 | product_id |
| create_plan | 创建计划 | productID, title, begin, end |
| update_plan | 更新计划 | plan_id, ... |
| get_plan | 获取计划详情 | plan_id |
| get_plans | 获取计划列表 | product_id |

#### 前端工程师 (frontend_engineer) - 8个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| update_task | 更新任务 | task_id, ... |
| get_task | 获取任务详情 | task_id |
| start_task | 启动任务 | task_id |
| finish_task | 完成任务 | task_id, currentConsumed |
| create_bug | 创建Bug | productID, title, openedBuild |
| resolve_bug | 解决Bug | bug_id, resolution |
| get_bugs | 获取Bug列表 | product_id |
| report_progress | 报告进度 | task_id, progress |

#### 后端工程师 (backend_engineer) - 9个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| update_task | 更新任务 | task_id, ... |
| get_task | 获取任务详情 | task_id |
| start_task | 启动任务 | task_id |
| finish_task | 完成任务 | task_id, currentConsumed |
| create_bug | 创建Bug | productID, title, openedBuild |
| resolve_bug | 解决Bug | bug_id, resolution |
| get_bugs | 获取Bug列表 | product_id |
| report_progress | 报告进度 | task_id, progress |
| implement_api | 实现API | task_id, api_spec |

#### UI设计师 (ui_designer) - 7个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| create_design_task | 创建设计任务 | executionID, name |
| update_design_task | 更新设计任务 | task_id, ... |
| get_design_task | 获取设计任务 | task_id |
| submit_design_review | 提交设计评审 | task_id, review_data |
| update_design_status | 更新设计状态 | task_id, status |
| upload_design_asset | 上传设计资源 | task_id, asset_data |
| link_design_to_story | 关联需求 | task_id, story_id |

#### 测试工程师 (test_engineer) - 8个能力

| Action | 说明 | 主要参数 |
|--------|------|----------|
| create_bug | 创建Bug | productID, title, openedBuild |
| resolve_bug | 解决Bug | bug_id, resolution |
| verify_bug | 验证Bug | bug_id, comment |
| get_bugs | 获取Bug列表 | product_id |
| create_test_task | 创建测试任务 | executionID, name |
| update_test_task | 更新测试任务 | task_id, ... |
| execute_test_case | 执行测试用例 | case_id, result |
| generate_test_report | 生成测试报告 | execution_id |

### 4.4 Agent执行示例

#### 单Agent执行

```python
# 项目经理创建项目
resp = requests.post(f"{API_BASE}/api/v1/agents/project_manager/execute", json={
    "action": "create_project",
    "params": {
        "name": "电商平台V2.0",
        "model": "scrum",
        "begin": "2026-02-14",
        "end": "2026-05-14",
        "products": [1]
    }
})

# 返回格式
{
    "success": true,
    "action": "create_project",
    "results": {
        "project_manager": {
            "success": true,
            "data": {"id": 100, "name": "电商平台V2.0"}
        }
    },
    "timestamp": "2026-02-14T12:00:00Z"
}
```

#### 并行执行多Agent

```python
resp = requests.post(f"{API_BASE}/api/v1/agents/execute-parallel", json={
    "tasks": [
        {
            "agents": ["product_manager"],
            "action": "create_story",
            "params": {"productID": 1, "title": "用户登录功能"}
        },
        {
            "agents": ["ui_designer"],
            "action": "create_design_task",
            "params": {"executionID": 1, "name": "登录页设计"}
        }
    ],
    "timeout": 30
})
```

---

## 5. 禅道 API 端点参考

所有端点前缀: `/api/v1/zentao`

### 5.1 认证

| 端点 | 方法 | 说明 |
|------|------|------|
| `/auth/login` | POST | 登录获取Token |

### 5.2 产品管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/products` | GET | 获取产品列表 |
| `/products` | POST | 创建产品 |
| `/products/{id}` | GET | 获取产品详情 |
| `/products/{id}/stories` | GET | 获取产品需求列表 |
| `/products/{id}/bugs` | GET | 获取产品Bug列表 |
| `/products/{id}/plans` | GET | 获取产品计划列表 |

### 5.3 项目管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/projects` | GET | 获取项目列表 |
| `/projects` | POST | 创建项目 |
| `/projects/{id}` | GET | 获取项目详情 |
| `/projects/{id}/executions` | GET | 获取项目执行列表 |

### 5.4 执行/迭代管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/executions` | POST | 创建执行 |
| `/executions/{id}` | GET | 获取执行详情 |
| `/executions/{id}/tasks` | GET | 获取执行任务列表 |

### 5.5 任务管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/tasks` | POST | 创建任务 |
| `/tasks/{id}` | GET | 获取任务详情 |
| `/tasks/{id}` | PUT | 更新任务 |
| `/tasks/{id}/start` | PUT | 启动任务 |
| `/tasks/{id}/finish` | PUT | 完成任务 |
| `/tasks/{id}/close` | PUT | 关闭任务 |
| `/tasks/{id}/activate` | PUT | 激活任务 |

### 5.6 需求管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/stories` | POST | 创建需求 |
| `/stories/{id}` | GET | 获取需求详情 |

### 5.7 Bug管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/bugs` | POST | 创建Bug |
| `/bugs/{id}` | GET | 获取Bug详情 |
| `/bugs/{id}/resolve` | PUT | 解决Bug |
| `/bugs/{id}/close` | PUT | 关闭Bug |
| `/bugs/{id}/activate` | PUT | 激活Bug |

### 5.8 计划管理

| 端点 | 方法 | 说明 |
|------|------|------|
| `/plans` | POST | 创建产品计划 |
| `/plans/{id}` | GET | 获取计划详情 |

---

## 6. 各角色操作指南

### 6.1 项目经理 (project_manager)

主要操作：创建/管理项目、迭代、任务分配

```python
token = login("your_pm_account", "your_pm_password")

# 创建项目（begin/end必填）
requests.post(f"{API_BASE}/api/v1/zentao/projects", json={
    "name": "电商平台V2.0", "model": "scrum",
    "begin": "2026-02-14", "end": "2026-05-14",
    "products": [1], "token": token
})

# 创建执行（begin/end必填）
requests.post(f"{API_BASE}/api/v1/zentao/executions", json={
    "project": 1, "name": "Sprint 1",
    "begin": "2026-02-14", "end": "2026-02-28", "token": token
})

# 创建任务并分配（使用executionID）
requests.post(f"{API_BASE}/api/v1/zentao/tasks", json={
    "executionID": 1, "name": "开发登录页面",
    "type": "devel", "assignedTo": "frontend",
    "pri": 2, "token": token
})
```

### 6.2 产品经理 (product_manager)

主要操作：创建/管理产品、需求、计划

```python
token = login("your_pm_sub_account", "your_pm_sub_password")

# 创建产品
requests.post(f"{API_BASE}/api/v1/zentao/products", json={
    "name": "智能客服系统", "desc": "AI驱动的客服平台", "token": token
})

# 创建需求（使用productID）
requests.post(f"{API_BASE}/api/v1/zentao/stories", json={
    "productID": 1, "title": "用户登录功能",
    "spec": "支持账号密码登录", "pri": 2, "token": token
})

# 创建计划（使用productID）
requests.post(f"{API_BASE}/api/v1/zentao/plans", json={
    "productID": 1, "title": "V1.0版本计划",
    "begin": "2026-02-01", "end": "2026-03-31", "token": token
})
```

### 6.3 前端/后端工程师 (frontend_engineer / backend_engineer)

主要操作：启动/完成任务、提交/解决Bug

```python
token = login("your_frontend_account", "your_frontend_password")

# 启动任务（PUT方法）
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/start", json={"token": token})

# 完成任务（PUT方法）
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/finish", json={
    "token": token, "currentConsumed": 8, "comment": "开发完成"
})

# 提交Bug（使用productID，openedBuild为数组）
requests.post(f"{API_BASE}/api/v1/zentao/bugs", json={
    "productID": 1, "title": "API返回格式不一致",
    "severity": 3, "openedBuild": ["trunk"],
    "steps": "调用登录API时返回字段与约定不符", "token": token
})

# 解决Bug（PUT方法）
requests.put(f"{API_BASE}/api/v1/zentao/bugs/1/resolve", json={
    "resolution": "fixed", "comment": "已修复", "token": token
})
```

### 6.4 UI设计师 (ui_designer)

主要操作：创建/完成设计任务

```python
token = login("your_designer_account", "your_designer_password")

# 创建设计任务（使用executionID）
requests.post(f"{API_BASE}/api/v1/zentao/tasks", json={
    "executionID": 1, "name": "登录页面UI设计",
    "type": "design", "token": token
})

# 启动/完成任务
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/start", json={"token": token})
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/finish", json={
    "token": token, "currentConsumed": 8, "comment": "设计稿完成"
})
```

### 6.5 测试工程师 (test_engineer)

主要操作：创建/管理Bug、测试任务

```python
token = login("your_qa_account", "your_qa_password")

# 创建Bug（使用productID，openedBuild为数组）
requests.post(f"{API_BASE}/api/v1/zentao/bugs", json={
    "productID": 1, "title": "登录验证无响应",
    "severity": 2, "pri": 2, "type": "codeerror",
    "openedBuild": ["trunk"],
    "steps": "1. 打开登录页面\n2. 输入错误密码\n3. 无反应",
    "assignedTo": "frontend", "token": token
})

# 关闭Bug（验证通过后）
requests.put(f"{API_BASE}/api/v1/zentao/bugs/1/close", json={
    "token": token, "comment": "验证通过"
})

# 创建测试任务
requests.post(f"{API_BASE}/api/v1/zentao/tasks", json={
    "executionID": 1, "name": "登录功能测试",
    "type": "test", "token": token
})
```

---

## 7. 工作流示例

### 7.1 完整项目启动流程

```python
API_BASE = "http://localhost:8000"

# 1. 各角色登录（使用你的账号）
pm_token = login("your_pm_account", "your_pm_password")
pm_sub_token = login("your_pm_sub_account", "your_pm_sub_password")

# 2. 产品经理创建产品
product = requests.post(f"{API_BASE}/api/v1/zentao/products",
    json={"name": "电商平台", "token": pm_sub_token}).json()

# 3. 项目经理创建项目
project = requests.post(f"{API_BASE}/api/v1/zentao/projects",
    json={"name": "电商V1.0", "model": "scrum",
          "begin": "2026-02-14", "end": "2026-05-14",
          "products": [product["id"]],
          "token": pm_token}).json()

# 4. 创建迭代
sprint = requests.post(f"{API_BASE}/api/v1/zentao/executions",
    json={"project": project["id"], "name": "Sprint 1",
          "begin": "2026-02-14", "end": "2026-02-28",
          "token": pm_token}).json()

# 5. 产品经理创建需求
requests.post(f"{API_BASE}/api/v1/zentao/stories",
    json={"productID": product["id"], "title": "用户登录",
          "token": pm_sub_token})

# 6. 项目经理创建任务并分配
requests.post(f"{API_BASE}/api/v1/zentao/tasks",
    json={"executionID": sprint["id"], "name": "开发登录页面",
          "assignedTo": "frontend", "token": pm_token})
```

### 7.2 任务协作流程

```python
# 1. 前端工程师启动任务
fe_token = login("your_frontend_account", "your_frontend_password")
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/start", json={"token": fe_token})

# 2. 完成任务
requests.put(f"{API_BASE}/api/v1/zentao/tasks/1/finish",
    json={"token": fe_token, "currentConsumed": 8, "comment": "开发完成"})

# 3. 测试工程师发现Bug
qa_token = login("your_qa_account", "your_qa_password")
requests.post(f"{API_BASE}/api/v1/zentao/bugs",
    json={"productID": 1, "title": "登录验证问题",
          "severity": 2, "openedBuild": ["trunk"],
          "assignedTo": "frontend", "token": qa_token})

# 4. 前端修复Bug
requests.put(f"{API_BASE}/api/v1/zentao/bugs/1/resolve",
    json={"resolution": "fixed", "comment": "已修复", "token": fe_token})

# 5. 测试验证后关闭Bug
requests.put(f"{API_BASE}/api/v1/zentao/bugs/1/close",
    json={"token": qa_token, "comment": "验证通过"})
```

---

## 8. 错误处理

### 8.1 常见错误码

| 状态码 | 含义 | 处理方式 |
|--------|------|----------|
| 400 | 参数验证失败 | 检查必填字段和格式 |
| 401 | Token失效/认证失败 | 重新调用 /auth/login 获取新Token |
| 403 | 权限不足 | 检查Agent权限 |
| 404 | 资源不存在 | 检查ID是否正确 |
| 500 | 服务器错误 | 联系管理员 |

### 8.2 常见错误及解决

| 错误信息 | 原因 | 解决方案 |
|----------|------|----------|
| "实际开始不能为空" | 任务未启动就完成 | 先调用 PUT /tasks/{id}/start |
| "所属项目不能为空" | 项目ID无效 | 通过 GET /projects 获取有效ID |
| "执行ID不存在" | 执行ID无效 | 通过 GET /projects/{id}/executions 获取 |

### 8.3 API请求参数速查

#### 创建项目 (POST /projects)

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | ✅ | 项目名称 |
| model | string | ✅ | 项目模型 (scrum/waterfall/kanban) |
| begin | string | ✅ | 开始日期 (YYYY-MM-DD) |
| end | string | ✅ | 结束日期 (YYYY-MM-DD) |
| products | array | ❌ | 关联产品ID列表 |
| PM | string | ❌ | 项目经理 |
| token | string | ✅ | API Token |

#### 创建任务 (POST /tasks)

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| executionID | int | ✅ | 执行ID |
| name | string | ✅ | 任务名称 |
| type | string | ❌ | 任务类型 (devel/test/design/discuss/ui/affair/misc) |
| assignedTo | string | ❌ | 指派给 |
| pri | int | ❌ | 优先级 (1-4) |
| estimate | float | ❌ | 预估工时 |
| token | string | ✅ | API Token |

#### 创建需求 (POST /stories)

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| productID | int | ✅ | 产品ID |
| title | string | ✅ | 需求标题 |
| pri | int | ❌ | 优先级 (1-4) |
| category | string | ❌ | 类型 (feature/interface/performance/safe/experience/improve/other) |
| spec | string | ❌ | 需求描述 |
| verify | string | ❌ | 验收标准 |
| token | string | ✅ | API Token |

#### 创建Bug (POST /bugs)

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| productID | int | ✅ | 产品ID |
| title | string | ✅ | Bug标题 |
| openedBuild | array | ✅ | 影响版本列表，如 ["trunk"] |
| severity | int | ❌ | 严重程度 (1-4) |
| pri | int | ❌ | 优先级 (1-4) |
| type | string | ❌ | Bug类型 |
| steps | string | ❌ | 复现步骤 |
| assignedTo | string | ❌ | 指派给 |
| token | string | ✅ | API Token |

#### 解决Bug (PUT /bugs/{id}/resolve)

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| resolution | string | ✅ | 解决方案 (fixed/notrepro/bydesign/duplicate/external/postponed/willnotfix/tostory) |
| resolvedBuild | string | ❌ | 解决版本 |
| comment | string | ❌ | 备注 |
| token | string | ✅ | API Token |

---

**文档版本**: 2.0
**禅道API版本**: v2
**最后更新**: 2026-02-14
