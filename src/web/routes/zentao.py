"""
禅道API v2.0 路由

认证流程：
1. 调用 POST /auth/login 获取 token
2. 后续请求在body中传入 token 参数
3. Token失效时自动重新获取（需要账号密码模式）

版本: 2.0
"""
from fastapi import APIRouter, HTTPException, Query, Body
from typing import Optional, Dict, Any
from loguru import logger

from ...api.client_factory import get_factory
from ...api.client import ZenTaoAPIClient
from ...api.exceptions import (
    ZenTaoAPIException,
    AuthenticationError,
    ResourceNotFoundError,
)
from ...web.schemas import (
    ZenTaoAuth,
    ProductCreateRequest,
    ProjectCreateRequest,
    ExecutionCreateRequest,
    TaskCreateRequest,
    TaskUpdateRequest,
    TaskStartRequest,
    TaskFinishRequest,
    TaskActionRequest,
    StoryCreateRequest,
    BugCreateRequest,
    BugResolveRequest,
    BugActionRequest,
    PlanCreateRequest,
)


router = APIRouter(prefix="/api/v1/zentao", tags=["zentao"])


def _get_client_from_token(token: Optional[str] = None) -> ZenTaoAPIClient:
    """根据 Token 获取客户端"""
    factory = get_factory()
    if token:
        return factory.get_client_from_token(token)
    return factory.get_client()


def _get_client_from_credentials(account: Optional[str], password: Optional[str]) -> ZenTaoAPIClient:
    """根据账号密码获取客户端"""
    factory = get_factory()
    return factory.get_client(account=account, password=password)


def _handle_error(e: Exception, operation: str = "操作"):
    """统一错误处理"""
    if isinstance(e, ResourceNotFoundError):
        raise HTTPException(status_code=404, detail=str(e))
    elif isinstance(e, AuthenticationError):
        raise HTTPException(status_code=401, detail=f"认证失败: {str(e)}")
    elif isinstance(e, ZenTaoAPIException):
        error_msg = str(e)
        if "不能为空" in error_msg or "required" in error_msg.lower():
            raise HTTPException(status_code=400, detail=f"参数验证失败: {error_msg}")
        raise HTTPException(status_code=500, detail=f"{operation}失败: {error_msg}")
    else:
        raise HTTPException(status_code=500, detail=f"{operation}失败: {str(e)}")


# ========== 认证接口 ==========

@router.post("/auth/login")
async def login(auth: ZenTaoAuth):
    """
    登录获取 Token（v2.0）

    使用账号密码登录禅道，返回 token 用于后续请求。
    Token失效后需重新调用此接口获取新token。

    **请求示例：**
    ```json
    {"account": "your_account", "password": "your_password"}
    ```

    **返回示例：**
    ```json
    {"success": true, "account": "your_account", "token": "abc123..."}
    ```
    """
    try:
        client = _get_client_from_credentials(auth.account, auth.password)
        token = client.authenticate()
        return {
            "success": True,
            "account": auth.account,
            "token": token,
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"认证失败: {str(e)}")


# ========== 产品管理 ==========

@router.get("/products")
async def list_products(
    page: int = Query(1, description="页码"),
    limit: int = Query(20, description="每页数量"),
    token: Optional[str] = Query(None, description="API Token"),
):
    """获取产品列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_products(page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取产品列表")


@router.post("/products")
async def create_product(request: ProductCreateRequest):
    """创建产品"""
    try:
        client = _get_client_from_token(request.token)
        data = {"name": request.name}
        for field in ["program", "type", "desc", "PO", "QD", "RD", "acl"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_product(**data)
    except Exception as e:
        _handle_error(e, "创建产品")


@router.get("/products/{product_id}")
async def get_product(
    product_id: int,
    token: Optional[str] = Query(None, description="API Token"),
):
    """获取产品详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_product(product_id)
    except Exception as e:
        _handle_error(e, "获取产品详情")


@router.get("/products/{product_id}/stories")
async def list_product_stories(
    product_id: int,
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取产品需求列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_stories(product_id, page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取需求列表")


@router.get("/products/{product_id}/bugs")
async def list_product_bugs(
    product_id: int,
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取产品Bug列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_bugs(product_id, page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取Bug列表")


@router.get("/products/{product_id}/plans")
async def list_product_plans(
    product_id: int,
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取产品计划列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_plans(product_id, page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取计划列表")


# ========== 项目管理 ==========

@router.get("/projects")
async def list_projects(
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取项目列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_projects(page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取项目列表")


@router.post("/projects")
async def create_project(request: ProjectCreateRequest):
    """创建项目（v2.0要求begin和end为必填）"""
    try:
        client = _get_client_from_token(request.token)
        data = {"name": request.name, "model": request.model, "begin": request.begin, "end": request.end}
        for field in ["products", "parent", "PM", "desc"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_project(**data)
    except Exception as e:
        _handle_error(e, "创建项目")


@router.get("/projects/{project_id}")
async def get_project(project_id: int, token: Optional[str] = Query(None)):
    """获取项目详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_project(project_id)
    except Exception as e:
        _handle_error(e, "获取项目详情")


@router.get("/projects/{project_id}/executions")
async def list_project_executions(
    project_id: int,
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取项目执行列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_executions(project_id, page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取执行列表")


# ========== 执行/迭代管理 ==========

@router.post("/executions")
async def create_execution(request: ExecutionCreateRequest):
    """创建执行/迭代（v2.0 project在body中，begin/end必填）"""
    try:
        client = _get_client_from_token(request.token)
        data = {"name": request.name, "begin": request.begin, "end": request.end}
        for field in ["lifetime", "days", "products", "PO", "PM", "QD", "RD", "desc"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_execution(project=request.project, **data)
    except Exception as e:
        _handle_error(e, "创建执行")


@router.get("/executions/{execution_id}")
async def get_execution(execution_id: int, token: Optional[str] = Query(None)):
    """获取执行详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_execution(execution_id)
    except Exception as e:
        _handle_error(e, "获取执行详情")


@router.get("/executions/{execution_id}/tasks")
async def list_execution_tasks(
    execution_id: int,
    page: int = Query(1), limit: int = Query(20),
    token: Optional[str] = Query(None),
):
    """获取执行的任务列表"""
    try:
        client = _get_client_from_token(token)
        return client.get_tasks(execution_id, page=page, limit=limit)
    except Exception as e:
        _handle_error(e, "获取任务列表")


# ========== 任务管理 ==========

@router.post("/tasks")
async def create_task(request: TaskCreateRequest):
    """创建任务（v2.0 使用 executionID 字段）"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["type", "assignedTo", "estimate", "pri", "estStarted", "deadline", "story", "desc"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_task(executionID=request.executionID, name=request.name, **data)
    except Exception as e:
        _handle_error(e, "创建任务")


@router.get("/tasks/{task_id}")
async def get_task(task_id: int, token: Optional[str] = Query(None)):
    """获取任务详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_task(task_id)
    except Exception as e:
        _handle_error(e, "获取任务详情")


@router.put("/tasks/{task_id}")
async def update_task(task_id: int, request: TaskUpdateRequest):
    """更新任务"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["name", "status", "assignedTo", "estimate", "consumed", "left", "desc"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.update_task(task_id, **data)
    except Exception as e:
        _handle_error(e, "更新任务")


@router.put("/tasks/{task_id}/start")
async def start_task(task_id: int, request: TaskStartRequest):
    """
    启动任务（v2.0 使用PUT方法）

    启动任务会设置"实际开始时间"，如不传realStarted则默认为当天。
    """
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["realStarted", "assignedTo", "consumed", "left", "comment"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.start_task(task_id, **data)
    except Exception as e:
        _handle_error(e, "启动任务")


@router.put("/tasks/{task_id}/finish")
async def finish_task(task_id: int, request: TaskFinishRequest):
    """
    完成任务（v2.0 使用PUT方法）

    任务必须先启动才能完成。如出现"实际开始不能为空"错误，请先调用启动接口。
    """
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["currentConsumed", "consumed", "realStarted", "finishedDate", "assignedTo", "comment"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.finish_task(task_id, **data)
    except Exception as e:
        _handle_error(e, "完成任务")


@router.put("/tasks/{task_id}/close")
async def close_task(task_id: int, request: TaskActionRequest):
    """关闭任务"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        if request.comment:
            data["comment"] = request.comment
        return client.close_task(task_id, **data)
    except Exception as e:
        _handle_error(e, "关闭任务")


@router.put("/tasks/{task_id}/activate")
async def activate_task(task_id: int, request: TaskActionRequest):
    """激活任务"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["left", "assignedTo", "comment"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.activate_task(task_id, **data)
    except Exception as e:
        _handle_error(e, "激活任务")


# ========== 需求管理 ==========

@router.post("/stories")
async def create_story(request: StoryCreateRequest):
    """创建需求（v2.0 使用 productID 字段）"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["pri", "category", "spec", "verify", "estimate", "assignedTo", "source"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_story(productID=request.productID, title=request.title, **data)
    except Exception as e:
        _handle_error(e, "创建需求")


@router.get("/stories/{story_id}")
async def get_story(story_id: int, token: Optional[str] = Query(None)):
    """获取需求详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_story(story_id)
    except Exception as e:
        _handle_error(e, "获取需求详情")


# ========== Bug管理 ==========

@router.post("/bugs")
async def create_bug(request: BugCreateRequest):
    """创建Bug（v2.0 使用 productID，openedBuild为数组）"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["openedBuild", "severity", "pri", "type", "steps", "assignedTo", "project", "execution", "story"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_bug(productID=request.productID, title=request.title, **data)
    except Exception as e:
        _handle_error(e, "创建Bug")


@router.get("/bugs/{bug_id}")
async def get_bug(bug_id: int, token: Optional[str] = Query(None)):
    """获取Bug详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_bug(bug_id)
    except Exception as e:
        _handle_error(e, "获取Bug详情")


@router.put("/bugs/{bug_id}/resolve")
async def resolve_bug(bug_id: int, request: BugResolveRequest):
    """
    解决Bug（v2.0 使用PUT方法）

    解决方案类型: fixed/notrepro/bydesign/duplicate/external/postponed/willnotfix/tostory
    """
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["resolvedBuild", "resolvedDate", "assignedTo", "comment"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.resolve_bug(bug_id, resolution=request.resolution, **data)
    except Exception as e:
        _handle_error(e, "解决Bug")


@router.put("/bugs/{bug_id}/close")
async def close_bug(bug_id: int, request: BugActionRequest):
    """关闭Bug"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        if request.comment:
            data["comment"] = request.comment
        return client.close_bug(bug_id, **data)
    except Exception as e:
        _handle_error(e, "关闭Bug")


@router.put("/bugs/{bug_id}/activate")
async def activate_bug(bug_id: int, request: BugActionRequest):
    """激活Bug"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["openedBuild", "assignedTo", "comment"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.activate_bug(bug_id, **data)
    except Exception as e:
        _handle_error(e, "激活Bug")


# ========== 计划管理 ==========

@router.post("/plans")
async def create_plan(request: PlanCreateRequest):
    """创建产品计划（v2.0 使用 productID 字段）"""
    try:
        client = _get_client_from_token(request.token)
        data = {}
        for field in ["begin", "end", "desc"]:
            val = getattr(request, field, None)
            if val is not None:
                data[field] = val
        return client.create_plan(productID=request.productID, title=request.title, **data)
    except Exception as e:
        _handle_error(e, "创建计划")


@router.get("/plans/{plan_id}")
async def get_plan(plan_id: int, token: Optional[str] = Query(None)):
    """获取产品计划详情"""
    try:
        client = _get_client_from_token(token)
        return client.get_plan(plan_id)
    except Exception as e:
        _handle_error(e, "获取计划详情")
