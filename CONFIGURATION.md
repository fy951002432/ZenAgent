# 配置指南

本文档说明如何配置 OpenClaw + 禅道集成系统。

## 目录

- [1. 前置条件](#1-前置条件)
- [2. 禅道准备](#2-禅道准备)
- [3. 环境变量配置](#3-环境变量配置)
- [4. YAML 配置文件](#4-yaml-配置文件)
- [5. Agent 账号配置](#5-agent-账号配置)
- [6. 验证配置](#6-验证配置)

---

## 1. 前置条件

在配置之前，请确保：

- 禅道服务器 >= 16.5（支持 RESTful API v2）
- 禅道已开启 API 访问权限
- Python 3.10+ 或 Docker 环境
- Redis 服务（用于 Celery 消息队列）

---

## 2. 禅道准备

### 2.1 开启 API 访问

在禅道后台管理中：

1. 进入 **后台** → **系统设置** → **API**
2. 开启 **RESTful API** 功能
3. 记录 API 地址（通常为 `https://your-zentao.com/api.php/v2`）

### 2.2 创建 Agent 账号

为每个 Agent 在禅道中创建独立的用户账号：

| Agent | 建议用户名 | 建议权限 |
|-------|-----------|----------|
| 项目经理 | pm | 项目管理、执行管理、任务管理 |
| 产品经理 | pm_sub | 产品管理、需求管理、计划管理 |
| 前端工程师 | frontend | 任务执行、Bug提交 |
| 后端工程师 | backend | 任务执行、Bug提交 |
| UI设计师 | designer | 设计任务管理 |
| 测试工程师 | qa | Bug管理、测试任务 |

**创建步骤：**

1. 进入 **后台** → **人员管理** → **用户**
2. 点击 **添加用户**
3. 填写用户名、密码、真实姓名
4. 分配对应权限角色
5. 重复以上步骤创建所有 6 个账号

---

## 3. 环境变量配置

### 3.1 复制示例文件

```bash
cp .env.example .env
```

### 3.2 编辑 .env 文件

```bash
# 禅道服务器配置
ZENTAO_SERVER_URL=https://your-zentao-server.com
ZENTAO_ACCOUNT=your_account
ZENTAO_PASSWORD=your_password

# Redis配置（用于Celery）
REDIS_URL=redis://localhost:6379/0

# API服务配置
API_HOST=0.0.0.0
API_PORT=8000

# 日志配置
LOG_LEVEL=INFO
```

### 3.3 配置项说明

| 变量 | 必填 | 说明 |
|------|------|------|
| `ZENTAO_SERVER_URL` | ✅ | 禅道服务器地址，如 `https://zentao.example.com` |
| `ZENTAO_ACCOUNT` | ✅ | 默认禅道账号（用于 API 调用） |
| `ZENTAO_PASSWORD` | ✅ | 默认禅道账号密码 |
| `REDIS_URL` | ✅ | Redis 连接地址 |
| `API_HOST` | ❌ | API 服务绑定地址，默认 `0.0.0.0` |
| `API_PORT` | ❌ | API 服务端口，默认 `8000` |
| `LOG_LEVEL` | ❌ | 日志级别，可选 `DEBUG/INFO/WARNING/ERROR` |

---

## 4. YAML 配置文件

### 4.1 复制示例文件

```bash
cp config/settings.example.yaml config/settings.yaml
```

### 4.2 编辑 config/settings.yaml

```yaml
zentao:
  server_url: "https://your-zentao-server.com"
  api_version: "v2"
  timeout: 30
  retry:
    max_attempts: 3
    backoff_factor: 0.5

authentication:
  method: "token"
  account: "${ZENTAO_ACCOUNT}"    # 从环境变量读取
  password: "${ZENTAO_PASSWORD}"  # 从环境变量读取

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: "logs/zentao_integration.log"

agents:
  default_timeout: 300
  max_concurrent_tasks: 5
  credentials:
    project_manager:
      account: "your_pm_account"
      password: "your_pm_password"
    # ... 其他 Agent 配置

api:
  host: "0.0.0.0"
  port: 8000
  reload: true    # 开发模式，生产环境设为 false
  workers: 4

celery:
  broker_url: "redis://localhost:6379/0"
  result_backend: "redis://localhost:6379/0"
  worker_concurrency: 4
```

### 4.3 配置项说明

#### zentao 节点

| 配置项 | 说明 |
|--------|------|
| `server_url` | 禅道服务器地址 |
| `api_version` | API 版本，目前为 `v2` |
| `timeout` | API 请求超时时间（秒） |
| `retry.max_attempts` | 失败重试次数 |
| `retry.backoff_factor` | 重试退避因子 |

#### agents 节点

| 配置项 | 说明 |
|--------|------|
| `default_timeout` | Agent 任务默认超时时间（秒） |
| `max_concurrent_tasks` | 最大并发任务数 |
| `credentials` | 各 Agent 的账号密码 |

#### api 节点

| 配置项 | 说明 |
|--------|------|
| `host` | API 服务绑定地址 |
| `port` | API 服务端口 |
| `reload` | 是否启用热重载（开发模式） |
| `workers` | Worker 进程数 |

---

## 5. Agent 账号配置

### 5.1 配置格式

在 `config/settings.yaml` 的 `agents.credentials` 节点配置各 Agent 账号：

```yaml
agents:
  credentials:
    project_manager:
      account: "pm"              # 禅道用户名
      password: "your_password"  # 禅道密码
    product_manager:
      account: "pm_sub"
      password: "your_password"
    frontend_engineer:
      account: "frontend"
      password: "your_password"
    backend_engineer:
      account: "backend"
      password: "your_password"
    ui_designer:
      account: "designer"
      password: "your_password"
    test_engineer:
      account: "qa"
      password: "your_password"
```

### 5.2 Agent 与禅道账号对应关系

| Agent 标识 | 禅道用户 | 用途 |
|------------|----------|------|
| `project_manager` | pm 账号 | 项目/执行/任务管理 |
| `product_manager` | pm_sub 账号 | 产品/需求/计划管理 |
| `frontend_engineer` | frontend 账号 | 前端任务执行 |
| `backend_engineer` | backend 账号 | 后端任务执行 |
| `ui_designer` | designer 账号 | UI 设计任务 |
| `test_engineer` | qa 账号 | 测试与 Bug 管理 |

### 5.3 安全建议

1. **使用强密码**: 每个 Agent 账号使用不同的强密码
2. **最小权限原则**: 只授予 Agent 必要的权限
3. **定期更换密码**: 建议定期更换 Agent 账号密码
4. **不要提交配置**: 确保 `config/settings.yaml` 在 `.gitignore` 中

---

## 6. 验证配置

### 6.1 启动服务

```bash
# 开发模式
python src/main.py

# 或使用 Docker
docker-compose up -d
```

### 6.2 检查健康状态

```bash
curl http://localhost:8000/health
```

预期响应：
```json
{
  "status": "healthy",
  "agents_count": 6
}
```

### 6.3 测试认证

```bash
# 测试登录
curl -X POST http://localhost:8000/api/v1/zentao/auth/login \
  -H "Content-Type: application/json" \
  -d '{"account": "your_account", "password": "your_password"}'
```

预期响应：
```json
{
  "success": true,
  "account": "your_account",
  "token": "..."
}
```

### 6.4 测试 Agent

```bash
# 测试项目经理 Agent
curl -X POST http://localhost:8000/api/v1/agents/project_manager/execute \
  -H "Content-Type: application/json" \
  -d '{"action": "get_projects", "params": {"page": 1, "limit": 5}}'
```

---

## 故障排除

### 认证失败 (401)

- 检查账号密码是否正确
- 检查账号是否有 API 访问权限
- 检查禅道 API 是否已开启

### 连接失败

- 检查 `ZENTAO_SERVER_URL` 是否正确
- 检查网络是否能访问禅道服务器
- 检查防火墙设置

### Agent 执行失败

- 检查 Agent 对应的禅道账号是否配置正确
- 检查账号是否有对应操作权限
- 查看日志获取详细错误信息

---

**最后更新**: 2026-02-14
