"""
任务服务

封装任务相关的业务逻辑
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from ..api.client import ZenTaoAPIClient


class TaskService:
    """
    任务服务

    封装任务管理的业务逻辑
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        """
        初始化任务服务

        Args:
            api_client: 禅道API客户端
        """
        self.api_client = api_client

    def create_task(
        self,
        execution: int,
        name: str,
        type: str = "devel",
        assigned_to: Optional[str] = None,
        estimate: Optional[float] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建任务

        Args:
            execution: 执行ID
            name: 任务名称
            type: 任务类型 (devel/test/design/...)
            assigned_to: 指派给
            estimate: 预估工时
            description: 任务描述
            **kwargs: 其他任务属性

        Returns:
            创建的任务数据
        """
        logger.info(f"Creating task: {name} in execution {execution}")

        params = {"execution": execution, "name": name, "type": type}
        if assigned_to:
            params["assignedTo"] = assigned_to
        if estimate is not None:
            params["estimate"] = estimate
        if description:
            params["desc"] = description
        params.update(kwargs)

        return self.api_client.create_task(**params)

    def get_task(self, task_id: int) -> Dict[str, Any]:
        """
        获取任务详情

        Args:
            task_id: 任务ID

        Returns:
            任务数据
        """
        logger.debug(f"Getting task: {task_id}")
        return self.api_client.get_task(task_id)

    def get_execution_tasks(
        self,
        execution_id: int,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        获取执行的任务列表

        Args:
            execution_id: 执行ID
            page: 页码
            limit: 每页数量

        Returns:
            任务列表数据
        """
        logger.debug(f"Getting tasks for execution {execution_id}")
        return self.api_client.get_tasks(execution_id, page=page, limit=limit)

    def update_task(
        self,
        task_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        更新任务

        Args:
            task_id: 任务ID
            **kwargs: 要更新的字段

        Returns:
            更新后的任务数据
        """
        logger.info(f"Updating task: {task_id}")
        return self.api_client.update_task(task_id, **kwargs)

    def start_task(self, task_id: int) -> Dict[str, Any]:
        """
        开始任务

        Args:
            task_id: 任务ID

        Returns:
            任务数据
        """
        logger.info(f"Starting task: {task_id}")
        return self.api_client.start_task(task_id)

    def finish_task(
        self,
        task_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        完成任务

        Args:
            task_id: 任务ID
            **kwargs: 完成参数

        Returns:
            任务数据
        """
        logger.info(f"Finishing task: {task_id}")
        return self.api_client.finish_task(task_id, **kwargs)

    def assign_task(
        self,
        task_id: int,
        assigned_to: str
    ) -> Dict[str, Any]:
        """
        分配任务

        Args:
            task_id: 任务ID
            assigned_to: 分配给的用户账号

        Returns:
            任务数据
        """
        logger.info(f"Assigning task {task_id} to {assigned_to}")
        return self.api_client.update_task(task_id, assignedTo=assigned_to)

    def batch_create_tasks(
        self,
        execution: int,
        tasks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        批量创建任务

        Args:
            execution: 执行ID
            tasks: 任务列表，每个任务包含 name, type 等字段

        Returns:
            创建的任务列表
        """
        logger.info(f"Batch creating {len(tasks)} tasks in execution {execution}")

        results = []
        for task_data in tasks:
            try:
                task = self.create_task(execution=execution, **task_data)
                results.append({"success": True, "data": task})
            except Exception as e:
                logger.error(f"Failed to create task: {e}")
                results.append({"success": False, "error": str(e)})

        return results

    def get_task_statistics(
        self,
        execution_id: int
    ) -> Dict[str, Any]:
        """
        获取执行任务统计

        Args:
            execution_id: 执行ID

        Returns:
            统计数据
        """
        tasks_data = self.api_client.get_tasks(execution_id, limit=1000)
        tasks = tasks_data.get("tasks", [])

        total = len(tasks)
        by_status = {}
        by_type = {}

        for task in tasks:
            status = task.get("status", "unknown")
            task_type = task.get("type", "unknown")

            by_status[status] = by_status.get(status, 0) + 1
            by_type[task_type] = by_type.get(task_type, 0) + 1

        return {
            "total": total,
            "by_status": by_status,
            "by_type": by_type,
        }
