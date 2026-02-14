"""
Agent异步任务

定义Agent相关的Celery异步任务
"""
from typing import Any, Dict, List
from celery import group, chord, chain
from loguru import logger

from .celery_app import celery_app
from ..core.base_agent import BaseAgent
from ..core.orchestrator import AgentOrchestrator


# 全局编排器引用（在main.py中设置）
_orchestrator: AgentOrchestrator = None


def set_orchestrator(orchestrator: AgentOrchestrator) -> None:
    """设置全局编排器引用"""
    global _orchestrator
    _orchestrator = orchestrator


@celery_app.task(name="execute_agent_task", bind=True)
def execute_agent_task(self, agent_name: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    异步执行Agent任务

    Args:
        self: Celery任务实例
        agent_name: Agent名称
        task_data: 任务数据，包含action, params, context

    Returns:
        执行结果
    """
    global _orchestrator

    if _orchestrator is None:
        return {
            "success": False,
            "error": "Orchestrator not initialized",
            "agent": agent_name,
        }

    logger.info(f"Executing agent task asynchronously: {agent_name}")

    agent = _orchestrator.get_agent(agent_name)
    if not agent:
        return {
            "success": False,
            "error": f"Agent '{agent_name}' not found",
            "agent": agent_name,
        }

    try:
        result = agent.execute(task_data)
        result["agent"] = agent_name
        result["task_id"] = self.request.id
        return result

    except Exception as e:
        logger.error(f"Agent task execution failed: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "agent": agent_name,
            "task_id": self.request.id,
        }


@celery_app.task(name="execute_parallel_agents")
def execute_parallel_agents(agent_tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    并行执行多个Agent任务

    Args:
        agent_tasks: Agent任务列表，每个任务包含:
            - agent_name: Agent名称
            - task_data: 任务数据

    Returns:
        所有任务的执行结果
    """
    global _orchestrator

    logger.info(f"Executing {len(agent_tasks)} agent tasks in parallel")

    if _orchestrator is None:
        return {
            "success": False,
            "error": "Orchestrator not initialized",
        }

    # 创建并行任务组
    task_group = group(
        execute_agent_task.s(task["agent_name"], task["task_data"])
        for task in agent_tasks
    )

    # 执行并等待结果
    result = task_group.apply_async()

    try:
        # 等待所有任务完成
        results = result.get(timeout=600)
        return {
            "success": True,
            "results": results,
            "total": len(agent_tasks),
        }
    except Exception as e:
        logger.error(f"Parallel execution failed: {str(e)}")
        return {
            "success": False,
            "error": str(e),
        }


@celery_app.task(name="execute_sequential_agents")
def execute_sequential_agents(agent_tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    顺序执行多个Agent任务

    Args:
        agent_tasks: Agent任务列表，每个任务包含:
            - agent_name: Agent名称
            - task_data: 任务数据

    Returns:
        所有任务的执行结果
    """
    global _orchestrator

    logger.info(f"Executing {len(agent_tasks)} agent tasks sequentially")

    if _orchestrator is None:
        return {
            "success": False,
            "error": "Orchestrator not initialized",
        }

    results = []
    shared_context = {}

    for task in agent_tasks:
        agent_name = task["agent_name"]
        task_data = task["task_data"].copy()
        task_data["context"] = {**shared_context, **task_data.get("context", {})}

        # 创建链式任务
        task_result = execute_agent_task.apply_async(
            args=[agent_name, task_data]
        ).get(timeout=300)

        results.append(task_result)

        # 更新共享上下文
        if task_result.get("success") and isinstance(task_result.get("data"), dict):
            shared_context.update(task_result["data"])

    return {
        "success": True,
        "results": results,
        "total": len(agent_tasks),
    }


@celery_app.task(name="execute_workflow")
def execute_workflow(workflow_steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    执行工作流

    Args:
        workflow_steps: 工作流步骤列表，每个步骤包含:
            - type: 步骤类型 (parallel/sequential/condition)
            - agents: Agent任务列表
            - condition: 条件判断（可选）

    Returns:
        工作流执行结果
    """
    global _orchestrator

    logger.info(f"Executing workflow with {len(workflow_steps)} steps")

    results = []

    for step in workflow_steps:
        step_type = step.get("type", "sequential")
        agent_tasks = step.get("tasks", [])

        if step_type == "parallel":
            step_result = execute_parallel_agents.apply_async(
                args=[agent_tasks]
            ).get(timeout=600)
        else:
            step_result = execute_sequential_agents.apply_async(
                args=[agent_tasks]
            ).get(timeout=300)

        results.append({
            "step_type": step_type,
            "result": step_result,
        })

        # 如果步骤失败，停止工作流
        if not step_result.get("success"):
            logger.error(f"Workflow step failed: {step_result.get('error')}")
            break

    return {
        "success": True,
        "results": results,
        "total_steps": len(workflow_steps),
    }


@celery_app.task(name="schedule_periodic_task")
def schedule_periodic_task(
    agent_name: str,
    action: str,
    params: Dict[str, Any],
    interval: int,
) -> Dict[str, Any]:
    """
    调度周期性任务

    Args:
        agent_name: Agent名称
        action: 动作类型
        params: 动作参数
        interval: 执行间隔（秒）

    Returns:
        调度结果
    """
    logger.info(f"Scheduling periodic task for agent {agent_name} every {interval} seconds")

    task_data = {
        "action": action,
        "params": params,
        "context": {},
    }

    # 这里可以集成Celery Beat进行周期性调度
    return {
        "success": True,
        "message": f"Periodic task scheduled for {agent_name}",
        "agent": agent_name,
        "action": action,
        "interval": interval,
    }


@celery_app.task(name="broadcast_to_agents")
def broadcast_to_agents(
    action: str,
    params: Dict[str, Any],
    agent_names: List[str],
) -> Dict[str, Any]:
    """
    向多个Agent广播任务

    Args:
        action: 动作类型
        params: 动作参数
        agent_names: Agent名称列表

    Returns:
        广播执行结果
    """
    global _orchestrator

    logger.info(f"Broadcasting action '{action}' to {len(agent_names)} agents")

    if _orchestrator is None:
        return {
            "success": False,
            "error": "Orchestrator not initialized",
        }

    task_data = {
        "action": action,
        "params": params,
        "context": {},
    }

    # 创建并行任务
    agent_tasks = [
        {"agent_name": name, "task_data": task_data}
        for name in agent_names
    ]

    return execute_parallel_agents.apply_async(
        args=[agent_tasks]
    ).get(timeout=600)
