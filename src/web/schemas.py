"""
Pydantic数据模型定义

定义API请求和响应的数据结构
适配禅道API v2.0
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from enum import Enum


# ========== 认证模型 ==========

class ZenTaoAuth(BaseModel):
    """禅道认证信息 - 账号密码方式"""
    account: str = Field(..., description="禅道账号")
    password: str = Field(..., description="禅道密码")


class ZenTaoTokenAuth(BaseModel):
    """禅道Token认证 - Token方式（推荐）"""
    token: str = Field(..., description="禅道API Token")


class AuthResponse(BaseModel):
    """认证响应"""
    success: bool = Field(..., description="是否成功")
    account: str = Field(..., description="账号")
    token: str = Field(..., description="API Token（后续请求使用此token）")


class AgentRole(str, Enum):
    """Agent角色枚举"""
    PROJECT_MANAGER = "project_manager"
    PRODUCT_MANAGER = "product_manager"
    FRONTEND_ENGINEER = "frontend_engineer"
    BACKEND_ENGINEER = "backend_engineer"
    UI_DESIGNER = "ui_designer"
    TEST_ENGINEER = "test_engineer"


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentState(str, Enum):
    """Agent状态枚举"""
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


# ========== 请求模型 ==========

class AgentExecuteRequest(BaseModel):
    """Agent执行请求"""
    action: str = Field(..., description="动作类型")
    params: Dict[str, Any] = Field(default_factory=dict, description="动作参数")
    context: Optional[Dict[str, Any]] = Field(None, description="额外上下文数据")


class AgentParallelExecuteRequest(BaseModel):
    """并行执行多个Agent请求"""
    tasks: List[Dict[str, Any]] = Field(..., description="任务列表")
    timeout: Optional[int] = Field(300, description="超时时间（秒）")


class ProductCreateRequest(BaseModel):
    """创建产品请求（v2.0）"""
    name: str = Field(..., description="产品名称")
    program: Optional[int] = Field(None, description="项目集ID")
    type: Optional[str] = Field("normal", description="产品类型 (normal/branch/platform)")
    desc: Optional[str] = Field(None, description="产品描述")
    PO: Optional[str] = Field(None, description="产品负责人")
    QD: Optional[str] = Field(None, description="测试负责人")
    RD: Optional[str] = Field(None, description="发布负责人")
    acl: Optional[str] = Field("open", description="访问控制 (open/private)")
    token: Optional[str] = Field(None, description="禅道API Token")


class ProjectCreateRequest(BaseModel):
    """创建项目请求（v2.0）"""
    name: str = Field(..., description="项目名称")
    model: str = Field("scrum", description="项目模型 (scrum/waterfall/kanban/agileplus/waterfallplus)")
    begin: str = Field(..., description="开始日期 (YYYY-MM-DD)")
    end: str = Field(..., description="结束日期 (YYYY-MM-DD)")
    products: Optional[List[int]] = Field(None, description="关联产品ID列表")
    parent: Optional[int] = Field(None, description="父项目集ID")
    PM: Optional[str] = Field(None, description="项目经理")
    desc: Optional[str] = Field(None, description="项目描述")
    token: Optional[str] = Field(None, description="禅道API Token")


class ExecutionCreateRequest(BaseModel):
    """创建执行请求（v2.0）"""
    project: int = Field(..., description="项目ID")
    name: str = Field(..., description="执行名称")
    begin: str = Field(..., description="开始日期 (YYYY-MM-DD)")
    end: str = Field(..., description="结束日期 (YYYY-MM-DD)")
    lifetime: Optional[str] = Field(None, description="周期 (short/long/ops)")
    days: Optional[int] = Field(None, description="可用工作日")
    products: Optional[List[int]] = Field(None, description="关联产品ID列表")
    PO: Optional[str] = Field(None, description="产品负责人")
    PM: Optional[str] = Field(None, description="执行负责人")
    QD: Optional[str] = Field(None, description="测试负责人")
    RD: Optional[str] = Field(None, description="发布负责人")
    desc: Optional[str] = Field(None, description="执行描述")
    token: Optional[str] = Field(None, description="禅道API Token")


class TaskCreateRequest(BaseModel):
    """创建任务请求（v2.0 使用 executionID）"""
    executionID: int = Field(..., description="执行ID")
    name: str = Field(..., description="任务名称")
    type: Optional[str] = Field("devel", description="任务类型 (devel/test/design/discuss/ui/affair/misc)")
    assignedTo: Optional[str] = Field(None, description="指派给（用户账号）")
    estimate: Optional[float] = Field(None, description="预估工时（小时）")
    pri: Optional[int] = Field(3, description="优先级 (1-4)")
    estStarted: Optional[str] = Field(None, description="预计开始日期 (YYYY-MM-DD)")
    deadline: Optional[str] = Field(None, description="截止日期 (YYYY-MM-DD)")
    story: Optional[int] = Field(None, description="关联需求ID")
    desc: Optional[str] = Field(None, description="任务描述")
    token: Optional[str] = Field(None, description="禅道API Token")


class TaskUpdateRequest(BaseModel):
    """更新任务请求"""
    name: Optional[str] = Field(None, description="任务名称")
    status: Optional[str] = Field(None, description="任务状态")
    assignedTo: Optional[str] = Field(None, description="指派给")
    estimate: Optional[float] = Field(None, description="预估工时")
    consumed: Optional[float] = Field(None, description="已消耗工时")
    left: Optional[float] = Field(None, description="剩余工时")
    desc: Optional[str] = Field(None, description="任务描述")
    token: Optional[str] = Field(None, description="禅道API Token")


class TaskStartRequest(BaseModel):
    """启动任务请求（v2.0）"""
    token: str = Field(..., description="禅道API Token")
    realStarted: Optional[str] = Field(None, description="实际开始日期 (YYYY-MM-DD)")
    assignedTo: Optional[str] = Field(None, description="指派给")
    consumed: Optional[float] = Field(None, description="已消耗工时")
    left: Optional[float] = Field(None, description="剩余工时")
    comment: Optional[str] = Field(None, description="备注")


class TaskFinishRequest(BaseModel):
    """完成任务请求（v2.0）"""
    token: str = Field(..., description="禅道API Token")
    currentConsumed: Optional[float] = Field(None, description="本次消耗工时")
    consumed: Optional[float] = Field(None, description="总消耗工时")
    realStarted: Optional[str] = Field(None, description="实际开始日期")
    finishedDate: Optional[str] = Field(None, description="完成日期")
    assignedTo: Optional[str] = Field(None, description="指派给")
    comment: Optional[str] = Field(None, description="备注")


class TaskActionRequest(BaseModel):
    """任务通用操作请求（关闭/激活等）"""
    token: str = Field(..., description="禅道API Token")
    comment: Optional[str] = Field(None, description="操作备注")
    left: Optional[float] = Field(None, description="剩余工时（激活时使用）")
    assignedTo: Optional[str] = Field(None, description="指派给")


class StoryCreateRequest(BaseModel):
    """创建需求请求（v2.0 使用 productID）"""
    productID: int = Field(..., description="产品ID")
    title: str = Field(..., description="需求标题")
    pri: Optional[int] = Field(3, description="优先级 (1-4)")
    category: Optional[str] = Field("feature", description="需求类型 (feature/interface/performance/safe/experience/improve/other)")
    spec: Optional[str] = Field(None, description="需求描述")
    verify: Optional[str] = Field(None, description="验收标准")
    estimate: Optional[float] = Field(None, description="预估工时")
    assignedTo: Optional[str] = Field(None, description="指派给")
    source: Optional[str] = Field(None, description="需求来源")
    token: Optional[str] = Field(None, description="禅道API Token")


class BugCreateRequest(BaseModel):
    """创建Bug请求（v2.0 使用 productID，openedBuild为数组）"""
    productID: int = Field(..., description="产品ID")
    title: str = Field(..., description="Bug标题")
    openedBuild: Optional[List[str]] = Field(["trunk"], description="影响版本列表")
    severity: Optional[int] = Field(3, description="严重程度 (1-4: 1致命/2严重/3一般/4轻微)")
    pri: Optional[int] = Field(3, description="优先级 (1-4)")
    type: Optional[str] = Field("codeerror", description="Bug类型 (codeerror/config/install/security/performance/standard/automation/designdefect/others)")
    steps: Optional[str] = Field(None, description="复现步骤")
    assignedTo: Optional[str] = Field(None, description="指派给（用户账号）")
    project: Optional[int] = Field(None, description="项目ID")
    execution: Optional[int] = Field(None, description="执行ID")
    story: Optional[int] = Field(None, description="关联需求ID")
    token: Optional[str] = Field(None, description="禅道API Token")


class BugResolveRequest(BaseModel):
    """解决Bug请求（v2.0）"""
    resolution: str = Field("fixed", description="解决方案 (fixed/notrepro/bydesign/duplicate/external/postponed/willnotfix/tostory)")
    resolvedBuild: Optional[str] = Field("trunk", description="解决版本")
    resolvedDate: Optional[str] = Field(None, description="解决日期")
    assignedTo: Optional[str] = Field(None, description="指派给")
    comment: Optional[str] = Field(None, description="解决备注")
    token: str = Field(..., description="禅道API Token")


class BugActionRequest(BaseModel):
    """Bug通用操作请求（关闭/激活等）"""
    token: str = Field(..., description="禅道API Token")
    comment: Optional[str] = Field(None, description="操作备注")
    openedBuild: Optional[List[str]] = Field(None, description="影响版本（激活时使用）")
    assignedTo: Optional[str] = Field(None, description="指派给")


class PlanCreateRequest(BaseModel):
    """创建产品计划请求（v2.0 使用 productID）"""
    productID: int = Field(..., description="产品ID")
    title: str = Field(..., description="计划名称")
    begin: Optional[str] = Field(None, description="开始日期 (YYYY-MM-DD)")
    end: Optional[str] = Field(None, description="结束日期 (YYYY-MM-DD)")
    desc: Optional[str] = Field(None, description="计划描述")
    token: Optional[str] = Field(None, description="禅道API Token")


# ========== 通用查询请求 ==========

class QueryRequest(BaseModel):
    """通用查询请求"""
    page: Optional[int] = Field(1, description="页码")
    limit: Optional[int] = Field(20, description="每页数量")
    token: Optional[str] = Field(None, description="禅道API Token")


# ========== 响应模型 ==========

class AgentInfo(BaseModel):
    """Agent信息"""
    name: str
    role: str
    state: str
    capabilities: List[str]
    permissions: List[str]
    current_task: Optional[Dict[str, Any]]
    context_keys: List[str]
    tasks_executed: int


class AgentListResponse(BaseModel):
    """Agent列表响应"""
    agents: Dict[str, AgentInfo]
    total: int


class AgentExecuteResponse(BaseModel):
    """Agent执行响应"""
    success: bool
    action: str
    results: Dict[str, Any]
    timestamp: Optional[str] = None
    error: Optional[str] = None


class ProductResponse(BaseModel):
    """产品响应"""
    id: int
    name: str
    type: Optional[str]
    desc: Optional[str]


class ProjectResponse(BaseModel):
    """项目响应"""
    id: int
    name: str
    model: str
    desc: Optional[str]


class TaskResponse(BaseModel):
    """任务响应"""
    id: int
    name: str
    status: str
    assignedTo: Optional[str]
    estimate: Optional[float]


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str
    agents_count: int
    zentao_connected: bool


# ========== 上下文模型 ==========

class ContextSetRequest(BaseModel):
    """设置上下文请求"""
    key: str = Field(..., description="键名")
    value: Any = Field(..., description="键值")
    namespace: Optional[str] = Field(None, description="命名空间")


class ContextGetResponse(BaseModel):
    """获取上下文响应"""
    key: str
    value: Any
    namespace: Optional[str]
