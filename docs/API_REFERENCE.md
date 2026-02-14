# API 接口文档

> 版本: 2.0
> 基础URL: `http://localhost:8000/api/v1`
> 认证方式: Token (在请求中传入 `token` 参数)

---

## 目录

1. [认证接口](#1-认证接口)
2. [产品管理](#2-产品管理)
3. [项目管理](#3-项目管理)
4. [执行/迭代管理](#4-执行迭代管理)
5. [任务管理](#5-任务管理)
6. [需求管理](#6-需求管理)
7. [Bug管理](#7-bug管理)
8. [计划管理](#8-计划管理)
9. [Agent管理](#9-agent管理)

---

## 1. 认证接口

### 1.1 登录获取Token

**POST** `/zentao/auth/login`

获取API Token，后续所有请求需要携带此Token。

**请求体:**
```json
{
  "account": "pm",
  "password": "your_password"
}
```

**响应:**
```json
{
  "success": true,
  "account": "pm",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**错误码:**
| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 401 | 认证失败 |

---

## 2. 产品管理

### 2.1 获取产品列表

**GET** `/zentao/products`

**查询参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码，默认1 |
| limit | int | 否 | 每页数量，默认20 |
| token | string | 是 | API Token |

**响应:**
```json
{
  "products": [
    {
      "id": 1,
      "name": "电商系统",
      "type": "normal",
      "status": "normal"
    }
  ],
  "total": 1,
  "page": 1,
  "limit": 20
}
```

### 2.2 创建产品

**POST** `/zentao/products`

**请求体:**
```json
{
  "name": "电商系统",
  "type": "normal",
  "desc": "全渠道电商平台",
  "PO": "pm",
  "QD": "test",
  "RD": "dev",
  "acl": "open",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 产品名称 |
| type | string | 否 | 类型: normal/branch/platform |
| desc | string | 否 | 产品描述 |
| PO | string | 否 | 产品负责人 |
| QD | string | 否 | 测试负责人 |
| RD | string | 否 | 发布负责人 |
| acl | string | 否 | 访问控制: open/private |
| token | string | 是 | API Token |

### 2.3 获取产品详情

**GET** `/zentao/products/{product_id}`

**路径参数:**
| 参数 | 类型 | 说明 |
|------|------|------|
| product_id | int | 产品ID |

**查询参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| token | string | 是 | API Token |

### 2.4 获取产品需求列表

**GET** `/zentao/products/{product_id}/stories`

### 2.5 获取产品Bug列表

**GET** `/zentao/products/{product_id}/bugs`

### 2.6 获取产品计划列表

**GET** `/zentao/products/{product_id}/plans`

---

## 3. 项目管理

### 3.1 获取项目列表

**GET** `/zentao/projects`

**查询参数:**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码 |
| limit | int | 否 | 每页数量 |
| token | string | 是 | API Token |

### 3.2 创建项目

**POST** `/zentao/projects`

**请求体:**
```json
{
  "name": "电商系统一期",
  "model": "scrum",
  "begin": "2026-02-13",
  "end": "2026-05-13",
  "products": [1],
  "PM": "pm",
  "desc": "项目描述",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| name | string | 是 | 项目名称 |
| model | string | 是 | 项目模型: scrum/waterfall/kanban |
| begin | string | 是 | 开始日期 (YYYY-MM-DD) |
| end | string | 是 | 结束日期 (YYYY-MM-DD) |
| products | array | 是 | 关联产品ID列表 |
| PM | string | 否 | 项目经理 |
| desc | string | 否 | 项目描述 |
| token | string | 是 | API Token |

### 3.3 获取项目详情

**GET** `/zentao/projects/{project_id}`

### 3.4 获取项目执行列表

**GET** `/zentao/projects/{project_id}/executions`

---

## 4. 执行/迭代管理

### 4.1 创建执行

**POST** `/zentao/executions`

**请求体:**
```json
{
  "project": 1,
  "name": "Sprint 1",
  "begin": "2026-02-13",
  "end": "2026-02-27",
  "lifetime": "short",
  "days": 10,
  "PM": "pm",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| project | int | 是 | 项目ID |
| name | string | 是 | 执行名称 |
| begin | string | 是 | 开始日期 |
| end | string | 是 | 结束日期 |
| lifetime | string | 否 | 周期: short/long/ops |
| days | int | 否 | 可用工作日 |
| PM | string | 否 | 执行负责人 |
| token | string | 是 | API Token |

### 4.2 获取执行详情

**GET** `/zentao/executions/{execution_id}`

### 4.3 获取执行任务列表

**GET** `/zentao/executions/{execution_id}/tasks`

---

## 5. 任务管理

### 5.1 创建任务

**POST** `/zentao/tasks`

**请求体:**
```json
{
  "executionID": 1,
  "name": "实现用户登录功能",
  "type": "devel",
  "assignedTo": "dev1",
  "estimate": 8,
  "pri": 2,
  "estStarted": "2026-02-14",
  "deadline": "2026-02-16",
  "story": 1,
  "desc": "任务描述",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| executionID | int | 是 | 执行ID |
| name | string | 是 | 任务名称 |
| type | string | 否 | 类型: devel/test/design/discuss/ui/affair/misc |
| assignedTo | string | 否 | 指派给（用户账号） |
| estimate | float | 否 | 预估工时（小时） |
| pri | int | 否 | 优先级 (1-4) |
| estStarted | string | 否 | 预计开始日期 |
| deadline | string | 否 | 截止日期 |
| story | int | 否 | 关联需求ID |
| desc | string | 否 | 任务描述 |
| token | string | 是 | API Token |

### 5.2 获取任务详情

**GET** `/zentao/tasks/{task_id}`

### 5.3 更新任务

**PUT** `/zentao/tasks/{task_id}`

**请求体:**
```json
{
  "name": "更新后的任务名称",
  "assignedTo": "dev2",
  "estimate": 16,
  "token": "your_token"
}
```

### 5.4 启动任务

**PUT** `/zentao/tasks/{task_id}/start`

**请求体:**
```json
{
  "realStarted": "2026-02-14",
  "assignedTo": "dev1",
  "left": 8,
  "comment": "开始开发",
  "token": "your_token"
}
```

### 5.5 完成任务

**PUT** `/zentao/tasks/{task_id}/finish`

**请求体:**
```json
{
  "currentConsumed": 6,
  "consumed": 6,
  "realStarted": "2026-02-14",
  "finishedDate": "2026-02-15",
  "comment": "开发完成",
  "token": "your_token"
}
```

### 5.6 关闭任务

**PUT** `/zentao/tasks/{task_id}/close`

**请求体:**
```json
{
  "comment": "任务已验收",
  "token": "your_token"
}
```

### 5.7 激活任务

**PUT** `/zentao/tasks/{task_id}/activate`

**请求体:**
```json
{
  "left": 4,
  "assignedTo": "dev1",
  "comment": "需要继续开发",
  "token": "your_token"
}
```

---

## 6. 需求管理

### 6.1 创建需求

**POST** `/zentao/stories`

**请求体:**
```json
{
  "productID": 1,
  "title": "用户登录功能",
  "pri": 2,
  "category": "feature",
  "spec": "用户可以通过账号密码登录系统",
  "verify": "1. 输入正确账号密码可登录\n2. 输入错误提示错误信息",
  "estimate": 16,
  "assignedTo": "dev1",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| productID | int | 是 | 产品ID |
| title | string | 是 | 需求标题 |
| pri | int | 否 | 优先级 (1-4) |
| category | string | 否 | 类型: feature/interface/performance/safe/experience/improve/other |
| spec | string | 是 | 需求描述 |
| verify | string | 否 | 验收标准 |
| estimate | float | 否 | 预估工时 |
| assignedTo | string | 否 | 指派给 |
| token | string | 是 | API Token |

### 6.2 获取需求详情

**GET** `/zentao/stories/{story_id}`

---

## 7. Bug管理

### 7.1 创建Bug

**POST** `/zentao/bugs`

**请求体:**
```json
{
  "productID": 1,
  "title": "登录页面样式错乱",
  "openedBuild": ["trunk"],
  "severity": 2,
  "pri": 2,
  "type": "codeerror",
  "steps": "1. 打开登录页面\n2. 查看页面布局\n[结果] 按钮位置偏移",
  "assignedTo": "dev1",
  "token": "your_token"
}
```

**字段说明:**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| productID | int | 是 | 产品ID |
| title | string | 是 | Bug标题 |
| openedBuild | array | 否 | 影响版本列表，默认["trunk"] |
| severity | int | 否 | 严重程度 (1致命/2严重/3一般/4轻微) |
| pri | int | 否 | 优先级 (1-4) |
| type | string | 否 | 类型: codeerror/config/install/security/performance/standard/automation/designdefect/others |
| steps | string | 否 | 复现步骤 |
| assignedTo | string | 否 | 指派给 |
| token | string | 是 | API Token |

### 7.2 获取Bug详情

**GET** `/zentao/bugs/{bug_id}`

### 7.3 解决Bug

**PUT** `/zentao/bugs/{bug_id}/resolve`

**请求体:**
```json
{
  "resolution": "fixed",
  "resolvedBuild": "trunk",
  "resolvedDate": "2026-02-15",
  "assignedTo": "test1",
  "comment": "已修复样式问题",
  "token": "your_token"
}
```

**resolution 可选值:**
| 值 | 说明 |
|------|------|
| fixed | 已解决 |
| notrepro | 无法重现 |
| bydesign | 设计如此 |
| duplicate | 重复Bug |
| external | 外部原因 |
| postponed | 延期处理 |
| willnotfix | 不予解决 |
| tostory | 转为需求 |

### 7.4 关闭Bug

**PUT** `/zentao/bugs/{bug_id}/close`

### 7.5 激活Bug

**PUT** `/zentao/bugs/{bug_id}/activate`

---

## 8. 计划管理

### 8.1 创建计划

**POST** `/zentao/plans`

**请求体:**
```json
{
  "productID": 1,
  "title": "v1.0版本计划",
  "begin": "2026-02-13",
  "end": "2026-03-13",
  "desc": "第一个版本的发布计划",
  "token": "your_token"
}
```

### 8.2 获取计划详情

**GET** `/zentao/plans/{plan_id}`

---

## 9. Agent管理

### 9.1 获取所有Agent

**GET** `/agents`

**响应:**
```json
{
  "agents": {
    "project_manager": {
      "name": "项目经理",
      "role": "project_manager",
      "state": "idle",
      "capabilities": ["create_project", "create_execution", "create_task", ...],
      "permissions": ["project:create", "execution:create", ...],
      "tasks_executed": 5
    },
    "product_manager": {...},
    "frontend_engineer": {...},
    "backend_engineer": {...},
    "ui_designer": {...},
    "test_engineer": {...}
  },
  "total": 6
}
```

### 9.2 获取Agent详情

**GET** `/agents/{agent_name}`

**路径参数:**
| 参数 | 说明 |
|------|------|
| agent_name | Agent标识: project_manager/product_manager/frontend_engineer/backend_engineer/ui_designer/test_engineer |

### 9.3 获取Agent状态

**GET** `/agents/{agent_name}/status`

**响应:**
```json
{
  "name": "项目经理",
  "role": "project_manager",
  "state": "idle",
  "current_task": null
}
```

### 9.4 获取Agent能力列表

**GET** `/agents/{agent_name}/capabilities`

**响应:**
```json
{
  "agent": "project_manager",
  "capabilities": [
    "create_project",
    "update_project",
    "get_project",
    "get_projects",
    "create_execution",
    "create_task",
    "update_task",
    "start_task",
    "finish_task",
    "assign_task"
  ]
}
```

### 9.5 执行Agent任务

**POST** `/agents/{agent_name}/execute`

**请求体:**
```json
{
  "action": "create_project",
  "params": {
    "name": "新项目",
    "model": "scrum",
    "begin": "2026-02-13",
    "end": "2026-05-13",
    "products": [1]
  },
  "context": {
    "priority": "high"
  }
}
```

**响应:**
```json
{
  "success": true,
  "action": "create_project",
  "results": {
    "project_manager": {
      "success": true,
      "data": {
        "id": 1,
        "name": "新项目",
        ...
      }
    }
  },
  "timestamp": "2026-02-13T10:30:00Z"
}
```

### 9.6 并行执行多个Agent

**POST** `/agents/execute-parallel`

**请求体:**
```json
{
  "tasks": [
    {
      "agents": ["product_manager"],
      "action": "create_story",
      "params": {
        "productID": 1,
        "title": "用户登录功能",
        "spec": "需求描述"
      }
    },
    {
      "agents": ["ui_designer"],
      "action": "create_task",
      "params": {
        "executionID": 1,
        "name": "登录页设计",
        "type": "design"
      }
    }
  ],
  "timeout": 300
}
```

### 9.7 设置Agent上下文

**POST** `/agents/{agent_name}/context`

**请求体:**
```json
{
  "key": "current_project_id",
  "value": 1
}
```

### 9.8 获取Agent上下文

**GET** `/agents/{agent_name}/context/{key}`

### 9.9 获取Agent执行历史

**GET** `/agents/{agent_name}/history?limit=10`

---

## 错误码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 认证失败 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

## 通用错误响应格式

```json
{
  "success": false,
  "error": "错误描述信息"
}
```
