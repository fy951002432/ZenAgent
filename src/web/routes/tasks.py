"""
任务相关路由
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List
from loguru import logger

from ..schemas import (
    TaskCreateRequest,
    TaskUpdateRequest,
    TaskResponse,
)
from ...core.orchestrator import AgentOrchestrator


# 路由器
router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])

# 全局编排器实例
_orchestrator: AgentOrchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    """获取编排器依赖注入"""
    global _orchestrator
    if _orchestrator is None:
        raise HTTPException(status_code=500, detail="Orchestrator not initialized")
    return _orchestrator


def set_orchestrator(orchestrator: AgentOrchestrator) -> None:
    """设置编排器实例"""
    global _orchestrator
    _orchestrator = orchestrator


@router.post("", response_model=TaskResponse)
async def create_task(
    request: TaskCreateRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    创建任务

    通过项目经理Agent创建任务
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    task_request = {
        "action": "create_task",
        "params": request.model_dump(),
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    task_data = result.get("results", {}).get("project_manager", {}).get("data", {})
    return TaskResponse(**task_data)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取任务详情
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    task_request = {
        "action": "get_task",
        "params": {"task_id": task_id},
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    task_data = result.get("results", {}).get("project_manager", {}).get("data", {})
    return TaskResponse(**task_data)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    request: TaskUpdateRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    更新任务

    - **status**: 任务状态
    - **assignedTo**: 指派给
    - **estimate**: 预估工时
    - **consumed**: 已消耗工时
    - **description**: 任务描述
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    params = request.model_dump(exclude_none=True)
    params["task_id"] = task_id

    task_request = {
        "action": "update_task",
        "params": params,
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    task_data = result.get("results", {}).get("project_manager", {}).get("data", {})
    return TaskResponse(**task_data)


@router.post("/{task_id}/start")
async def start_task(
    task_id: int,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    开始任务
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    task_request = {
        "action": "start_task",
        "params": {"task_id": task_id},
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    return result.get("results", {}).get("project_manager", {})


@router.post("/{task_id}/finish")
async def finish_task(
    task_id: int,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    完成任务
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    task_request = {
        "action": "finish_task",
        "params": {"task_id": task_id},
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    return result.get("results", {}).get("project_manager", {})


@router.get("/execution/{execution_id}")
async def get_execution_tasks(
    execution_id: int,
    page: int = 1,
    limit: int = 20,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取执行的任务列表
    """
    agent = orchestrator.get_agent("project_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Project manager agent not found")

    task_request = {
        "action": "get_tasks",
        "params": {"execution_id": execution_id, "page": page, "limit": limit},
        "agents": ["project_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    return result.get("results", {}).get("project_manager", {})
