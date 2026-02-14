"""
Agent相关路由
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from loguru import logger

from ..schemas import (
    AgentExecuteRequest,
    AgentParallelExecuteRequest,
    AgentExecuteResponse,
    AgentInfo,
    AgentListResponse,
)
from ...core.orchestrator import AgentOrchestrator
from ...core.base_agent import BaseAgent


# 路由器
router = APIRouter(prefix="/api/v1/agents", tags=["agents"])

# 全局编排器实例（在main.py中设置）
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


@router.get("", response_model=AgentListResponse)
async def list_agents(orchestrator: AgentOrchestrator = Depends(get_orchestrator)):
    """
    获取所有Agent列表

    返回所有已注册的Agent及其信息
    """
    agents_info = orchestrator.get_all_agents()
    return AgentListResponse(
        agents={name: AgentInfo(**info) for name, info in agents_info.items()},
        total=len(agents_info)
    )


@router.get("/{agent_name}", response_model=AgentInfo)
async def get_agent_info(
    agent_name: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取指定Agent的详细信息
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    return AgentInfo(**agent.get_info())


@router.get("/{agent_name}/status")
async def get_agent_status(
    agent_name: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取Agent当前状态
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    return {
        "name": agent.name,
        "role": agent.role,
        "state": agent.get_state().value,
        "current_task": agent.get_current_task(),
    }


@router.get("/{agent_name}/capabilities")
async def get_agent_capabilities(
    agent_name: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取Agent的能力列表
    """
    capabilities = orchestrator.get_agent_capabilities(agent_name)
    if capabilities is None:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    return {"agent": agent_name, "capabilities": capabilities}


@router.post("/{agent_name}/execute", response_model=AgentExecuteResponse)
async def execute_agent(
    agent_name: str,
    request: AgentExecuteRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    执行单个Agent任务

    - **action**: 动作类型（如 create_project, update_task）
    - **params**: 动作参数
    - **context**: 额外的上下文数据（可选）
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    # 检查Agent是否支持该动作
    if not agent.can_execute_action(request.action):
        raise HTTPException(
            status_code=400,
            detail=f"Agent '{agent_name}' does not support action '{request.action}'"
        )

    # 构建任务请求
    task_request = {
        "action": request.action,
        "params": request.params,
        "context": request.context or {},
        "agents": [agent_name],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    return AgentExecuteResponse(
        success=result.get("success", False),
        action=request.action,
        results=result.get("results", {}),
        timestamp=result.get("timestamp"),
    )


@router.post("/execute-parallel", response_model=AgentExecuteResponse)
async def execute_agents_parallel(
    request: AgentParallelExecuteRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    并行执行多个Agent任务

    - **tasks**: 任务列表，每个任务包含:
        - agents: Agent名称列表
        - action: 动作类型
        - params: 动作参数
    - **timeout**: 超时时间（秒）
    """
    results = {}

    for task in request.tasks:
        agent_names = task.get("agents", [])
        if not agent_names:
            continue

        task_request = {
            "action": task.get("action"),
            "params": task.get("params", {}),
            "context": task.get("context", {}),
            "agents": agent_names,
            "parallel": True,
        }

        task_result = orchestrator.process(task_request)
        results[",".join(agent_names)] = task_result

    return AgentExecuteResponse(
        success=True,
        action="parallel_execute",
        results=results,
    )


@router.post("/{agent_name}/context")
async def set_agent_context(
    agent_name: str,
    request: Dict[str, Any],
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    设置Agent上下文

    - **key**: 上下文键
    - **value**: 上下文值
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    key = request.get("key")
    value = request.get("value")

    if key is None:
        raise HTTPException(status_code=400, detail="Key is required")

    agent.update_context(key, value)
    return {"success": True, "key": key}


@router.get("/{agent_name}/context/{key}")
async def get_agent_context(
    agent_name: str,
    key: str,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取Agent上下文
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    value = agent.get_context(key)
    return {"key": key, "value": value}


@router.get("/{agent_name}/history")
async def get_agent_history(
    agent_name: str,
    limit: int = 10,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取Agent任务执行历史

    - **limit**: 返回记录数量限制
    """
    agent = orchestrator.get_agent(agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    history = agent.get_task_history(limit=limit)
    return {"agent": agent_name, "history": history}
