# OpenClaw + 禅道集成系统

一个简易的接口对接程序，让OpenClaw的多Agent子代理通过API在禅道上管理产品、项目、计划、任务和执行。

## 功能特性

- **多Agent协作**: 支持6种角色Agent（项目经理、产品经理、前端工程师、后端工程师、UI设计师、测试工程师）
- **并行任务执行**: 基于Celery实现Agent任务的并行处理
- **RESTful API**: 提供完整的RESTful API接口供OpenClaw调用
- **禅道集成**: 完整封装禅道RESTful API v2
- **独立账号体系**: 每个Agent使用独立禅道账号，操作可追溯
- **Docker部署**: 一键启动完整服务栈

## 项目结构

```
openclaw-zentao-integration/
├── config/                      # 配置文件
│   ├── settings.yaml            # 系统配置
│   └── agent_roles.yaml         # Agent角色配置
├── src/                         # 源代码
│   ├── main.py                  # 程序入口
│   ├── api/                     # 禅道API对接层
│   │   ├── client.py            # API客户端
│   │   ├── auth.py              # 认证模块
│   │   └── exceptions.py        # 异常定义
│   ├── web/                     # FastAPI Web服务
│   │   ├── app.py               # 应用入口
│   │   ├── routes/              # API路由
│   │   └── schemas.py           # 数据模型
│   ├── core/                    # 核心层
│   │   ├── base_agent.py        # Agent基类
│   │   ├── orchestrator.py      # Agent编排器
│   │   └── context_manager.py   # 上下文管理器
│   ├── agents/                  # Agent角色
│   │   ├── project_manager.py   # 项目经理
│   │   ├── product_manager.py   # 产品经理
│   │   ├── frontend_engineer.py # 前端工程师
│   │   ├── backend_engineer.py  # 后端工程师
│   │   ├── ui_designer.py       # UI设计师
│   │   └── test_engineer.py     # 测试工程师
│   ├── tasks/                   # Celery异步任务
│   │   ├── celery_app.py        # Celery配置
│   │   └── agent_tasks.py       # Agent任务
│   └── services/                # 业务服务层
├── docker-compose.yml           # Docker编排
├── Dockerfile                   # 镜像构建
└── requirements.txt             # Python依赖
```

## 快速开始

### 环境要求

- Python 3.10+
- Docker & Docker Compose
- 禅道 16.5+（支持RESTful API v1）

### 1. 克隆项目

```bash
git clone <repo_url> zentao-api
cd zentao-api
```

### 2. 配置环境变量

复制 `.env.example` 到 `.env` 并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# 禅道服务器配置
ZENTAO_ACCOUNT=your_account
ZENTAO_PASSWORD=your_password
ZENTAO_SERVER_URL=https://your-zentao-server.com

# Redis配置
REDIS_URL=redis://localhost:6379/0

# API服务配置
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
```

### 3. 使用Docker启动

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 4. 手动启动（开发模式）

```bash
# 安装依赖
pip install -r requirements.txt

# 启动Redis（使用Docker）
docker run -d -p 6379:6379 redis:7-alpine

# 启动API服务
python src/main.py

# 另一个终端启动Celery Worker
celery -A src.tasks.celery_app worker --loglevel=info
```

### 5. 验证安装

访问 API 文档：http://localhost:8000/docs

健康检查：
```bash
curl http://localhost:8000/health
```

## API 使用示例

### 获取所有Agent

```bash
curl http://localhost:8000/api/v1/agents
```

### Agent执行任务（通过Agent接口）

```bash
# 项目经理创建项目
curl -X POST http://localhost:8000/api/v1/agents/project_manager/execute \
  -H "Content-Type: application/json" \
  -d '{
    "action": "create_project",
    "params": {
      "name": "电商系统一期",
      "model": "scrum",
      "begin": "2026-02-14",
      "end": "2026-05-14",
      "products": [1]
    }
  }'
```

### 直接调用禅道API

```bash
# 登录获取Token（使用你的禅道账号）
curl -X POST http://localhost:8000/api/v1/zentao/auth/login \
  -H "Content-Type: application/json" \
  -d '{"account": "your_account", "password": "your_password"}'

# 创建产品
curl -X POST http://localhost:8000/api/v1/zentao/products \
  -H "Content-Type: application/json" \
  -d '{"name": "电商系统", "token": "YOUR_TOKEN"}'

# 创建项目（begin/end必填）
curl -X POST http://localhost:8000/api/v1/zentao/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "电商V1.0",
    "model": "scrum",
    "begin": "2026-02-14",
    "end": "2026-05-14",
    "products": [1],
    "token": "YOUR_TOKEN"
  }'
```

### 并行执行多个Agent

```bash
curl -X POST http://localhost:8000/api/v1/agents/execute-parallel \
  -H "Content-Type: application/json" \
  -d '{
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
    ]
  }'
```

## Agent角色说明

| Agent角色 | 禅道账号 | 能力数 | 主要能力 | 操作权限 |
|-----------|----------|--------|----------|----------|
| **项目经理** | pm | 15 | 项目/执行/任务的创建、更新、查询、分配 | project, execution, task 全部操作 |
| **产品经理** | pm_sub | 12 | 产品/需求/计划的创建、更新、查询 | product, story, plan 全部操作 |
| **前端工程师** | frontend | 8 | 任务更新/启动/完成、Bug创建/解决、进度报告 | task:update/read, bug:create/resolve |
| **后端工程师** | backend | 9 | 任务更新/启动/完成、Bug创建/解决、API实现、进度报告 | task:update/read, bug:create/resolve |
| **UI设计师** | ui_designer | 7 | 设计任务创建/更新、设计评审、资源上传、关联需求 | task:create/update, doc:upload, story:link |
| **测试工程师** | qa | 8 | Bug创建/解决/验证、测试任务/用例管理、测试报告 | bug:*, testtask:*, testcase:* |

## 配置说明

详细的配置指南请参考 [CONFIGURATION.md](CONFIGURATION.md)。

### settings.yaml

复制示例配置并修改：

```bash
cp config/settings.example.yaml config/settings.yaml
```

配置文件结构：

```yaml
zentao:
  server_url: "https://your-zentao-server.com"
  api_version: "v2"

# 各Agent独立账号配置（需要在禅道中创建对应账号）
agents:
  credentials:
    project_manager:
      account: "your_pm_account"
      password: "your_pm_password"
    # ... 其他Agent配置
```

### agent_roles.yaml

定义每个Agent的能力和权限，可根据需要自定义。

## 开发指南

### 添加新的Agent

1. 继承 `BaseAgent` 类
2. 实现 `get_capabilities()` 和 `get_permissions()` 方法
3. 实现 `process_task()` 方法处理任务

示例：

```python
from src.core.base_agent import BaseAgent
from src.api.client import ZenTaoAPIClient

class CustomAgent(BaseAgent):
    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__("自定义Agent", "custom_agent", api_client)

    def get_capabilities(self):
        return ["custom_action"]

    def get_permissions(self):
        return ["resource:action"]

    def process_task(self, task):
        action = task.get("action")
        if action == "custom_action":
            return self._do_custom_action(task["params"])
```

### 扩展API端点

1. 在 `src/web/routes/` 添加路由文件
2. 在 `src/web/schemas.py` 定义数据模型
3. 在 `src/web/app.py` 注册路由

## 部署

### Docker部署

```bash
docker-compose up -d
```

### 生产环境配置

1. 修改 `docker-compose.yml` 中的环境变量
2. 配置反向代理（Nginx）
3. 设置HTTPS证书
4. 配置日志持久化

## 故障排除

### 禅道连接失败

检查 `ZENTAO_SERVER_URL` 是否正确，禅道版本是否 >= 16.5

### Token认证失败

检查账号密码是否正确，账号是否有API访问权限

### Celery任务不执行

检查Redis是否正常运行，查看Worker日志

## 许可证

MIT License

## 参考资源

- [禅道RESTful API文档](https://www.zentao.net/book/api/956.html)
- [OpenClaw项目](https://github.com/openclaw)
- [FastAPI文档](https://fastapi.tiangolo.com/)
- [Celery文档](https://docs.celeryq.dev/)

---

**文档版本**: 2.0 | **禅道API版本**: v2 | **最后更新**: 2026-02-14
