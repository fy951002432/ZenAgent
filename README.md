# OpenClaw + 禅道集成系统

> 让 AI Agent 团队在禅道上"透明化"协作的中间件

## 项目初衷

### 问题背景

当多个 AI Agent（如 OpenClaw 的子代理团队）协同工作时，我们面临一个核心问题：

**AI 的工作过程是一个"黑盒"** —— 你不知道它在做什么、做到哪一步了、产出了什么。

### 解决思路

这个项目通过将 AI Agent 与禅道项目管理平台打通，实现：

1. **任务可视化**：每个 Agent 的工作都以任务形式记录在禅道
2. **进度可追踪**：任务的创建、启动、完成状态实时同步
3. **产出可审计**：Bug、需求、文档都有迹可循
4. **协作可协调**：不同角色 Agent 之间的工作依赖清晰可见

**简单说：把 AI Agent 团队的"黑盒"工作流程，变成禅道上的"白盒"项目管理。**

---

## 核心目录结构

```
zentao-api/
├── openclaw/                    # OpenClaw 子代理设定
│   ├── pm_agent.md              # 项目经理 Agent 角色定义
│   ├── pm_sub_agent.md          # 产品经理 Agent 角色定义
│   ├── frontend_agent.md        # 前端工程师 Agent 角色定义
│   ├── backend_agent.md         # 后端工程师 Agent 角色定义
│   ├── ui_designer_agent.md     # UI设计师 Agent 角色定义
│   └── qa_agent.md              # 测试工程师 Agent 角色定义
│
├── zentao/                      # 禅道开放 API 文档
│   └── ...                      # API 接口说明与调用示例
│
├── src/                         # 核心源码
│   ├── agents/                  # Agent 实现（6个角色）
│   ├── web/                     # FastAPI Web 服务
│   │   └── routes/              # API 路由定义
│   ├── api/                     # 禅道 API 客户端
│   ├── core/                    # 核心组件（基类、编排器）
│   └── tasks/                   # Celery 异步任务
│
├── config/                      # 配置文件
│   ├── settings.example.yaml    # 配置模板（复制后使用）
│   └── agent_roles.yaml         # Agent 权限定义
│
├── docs/                        # 项目文档
│   ├── API_REFERENCE.md         # API 参考文档
│   └── AGENT_WORKFLOW.md        # Agent 工作流说明
│
├── CONFIGURATION.md             # 配置指南（新人必读）
├── OPENCLAW_INTEGRATION.md      # 集成交互详细文档
└── docker-compose.yml           # Docker 部署配置
```

### 关键文件说明

| 文件/目录 | 作用 |
|-----------|------|
| `openclaw/` | 定义 6 个 Agent 子代理的角色、职责、工作协议 |
| `zentao/` | 禅道 RESTful API v2 的接口文档和调用示例 |
| `src/agents/` | Agent 的 Python 实现，封装禅道操作 |
| `src/web/routes/` | 对外暴露的 RESTful API 端点 |
| `CONFIGURATION.md` | 详细的配置指南，新人上手必读 |

---

## 6 个 Agent 角色

| 角色 | 职责 | 禅道操作 |
|------|------|----------|
| **项目经理** | 项目规划、任务分配、进度监控 | 项目/执行/任务的 CRUD |
| **产品经理** | 需求管理、产品规划 | 产品/需求/计划的 CRUD |
| **前端工程师** | 前端开发、Bug 修复 | 任务执行、Bug 提交/解决 |
| **后端工程师** | 后端开发、API 实现 | 任务执行、Bug 提交/解决 |
| **UI设计师** | UI 设计、设计评审 | 设计任务管理 |
| **测试工程师** | 测试执行、质量保障 | Bug 管理、测试任务 |

每个 Agent 使用**独立的禅道账号**，操作记录可追溯到具体"人"。

---

## 快速部署

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone <repo_url> zentao-api
cd zentao-api

# 2. 配置环境变量
cp .env.example .env
vim .env  # 填入你的禅道服务器地址和账号

# 3. 配置 Agent 账号
cp config/settings.example.yaml config/settings.yaml
vim config/settings.yaml  # 配置各 Agent 的禅道账号

# 4. 一键启动
docker-compose up -d

# 5. 验证
curl http://localhost:8000/health
```

### 方式二：本地开发

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动 Redis
docker run -d -p 6379:6379 redis:7-alpine

# 3. 配置环境变量（同上）
cp .env.example .env
cp config/settings.example.yaml config/settings.yaml

# 4. 启动 API 服务
python src/main.py

# 5. 启动 Celery Worker（另一个终端）
celery -A src.tasks.celery_app worker --loglevel=info
```

### 详细配置说明

请参阅 [CONFIGURATION.md](CONFIGURATION.md)，包含：
- 禅道账号创建步骤
- 环境变量说明
- Agent 账号配置
- 常见问题排查

---

## 技术栈

### 后端
- **FastAPI** - 高性能异步 Web 框架
- **Celery** - 分布式任务队列
- **Redis** - 消息队列和缓存
- **Pydantic** - 数据验证

### 部署
- **Docker & Docker Compose** - 容器化部署
- **Uvicorn** - ASGI 服务器

### 外部依赖
- **禅道** >= 16.5（支持 RESTful API v2）

---

## 开发过程

这个项目是 **AI 自主开发** 的实验性项目：

- **开发工具**：全程使用 [Claude Code](https://github.com/anthropics/claude-code) CLI 工具
- **AI 模型**：Claude Opus 4.6 + GLM-5 协作
- **开发时长**：约 2-3 天
- **开发模式**：AI 主导编码、测试、调试，人类主要负责需求沟通和方向把控

这也从侧面验证了：**AI Agent 团队确实可以协作完成中等复杂度的软件项目**——但需要好的工具链和流程管控（这也是本项目想解决的问题）。

---

## 未来展望

### 项目定位

这是一个**过渡性方案**，目标是：
1. 帮助有类似需求的团队快速搭建 AI Agent + 项目管理的集成能力
2. 验证"AI 工作流程透明化"的可行性
3. 为社区提供一个可参考、可二次开发的起点

### 与禅道官方的关系

在与禅道官方团队（QQ 群）沟通中了解到，**禅道本身也有计划做类似的事情**：
- 更完善的 API 能力
- 与 AI 工具的原生集成
- 针对 AI Agent 场景的优化

### 欢迎贡献

如果你也在探索 AI Agent + 项目管理的方向，欢迎：
- 提 Issue 反馈问题
- 提 PR 贡献代码
- 分享你的使用场景和改进建议

---

## 文档导航

| 文档 | 内容 |
|------|------|
| [CONFIGURATION.md](CONFIGURATION.md) | 详细配置指南 |
| [OPENCLAW_INTEGRATION.md](OPENCLAW_INTEGRATION.md) | Agent 与 API 交互文档 |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | API 接口参考 |
| [openclaw/](openclaw/) | Agent 角色定义 |
| [zentao/](zentao/) | 禅道 API 文档 |

---

## 许可证

MIT License

---

## 参考资源

- [禅道 RESTful API 文档](https://www.zentao.net/book/api/956.html)
- [OpenClaw 项目](https://github.com/openclaw)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Celery 文档](https://docs.celeryq.dev/)
- [Claude Code](https://github.com/anthropics/claude-code)
