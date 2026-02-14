"""
执行服务

封装执行（迭代）相关的业务逻辑
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from ..api.client import ZenTaoAPIClient


class ExecutionService:
    """
    执行/迭代服务

    封装执行管理的业务逻辑
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        """
        初始化执行服务

        Args:
            api_client: 禅道API客户端
        """
        self.api_client = api_client

    def create_execution(
        self,
        project: int,
        name: str,
        begin: Optional[str] = None,
        end: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建执行/迭代

        Args:
            project: 项目ID
            name: 执行名称
            begin: 开始时间 (YYYY-MM-DD)
            end: 结束时间 (YYYY-MM-DD)
            description: 执行描述
            **kwargs: 其他执行属性

        Returns:
            创建的执行数据
        """
        logger.info(f"Creating execution: {name} in project {project}")

        params = {"project": project, "name": name}
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if description:
            params["desc"] = description
        params.update(kwargs)

        return self.api_client.create_execution(**params)

    def get_project_executions(
        self,
        project_id: int,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        获取项目的执行列表

        Args:
            project_id: 项目ID
            page: 页码
            limit: 每页数量

        Returns:
            执行列表数据
        """
        logger.debug(f"Getting executions for project {project_id}")
        return self.api_client.get_executions(project_id, page=page, limit=limit)

    def get_execution(self, execution_id: int) -> Dict[str, Any]:
        """
        获取执行详情

        Args:
            execution_id: 执行ID

        Returns:
            执行数据
        """
        logger.debug(f"Getting execution: {execution_id}")
        return self.api_client.request("GET", f"/executions/{execution_id}")

    def update_execution(
        self,
        execution_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        更新执行

        Args:
            execution_id: 执行ID
            **kwargs: 要更新的字段

        Returns:
            更新后的执行数据
        """
        logger.info(f"Updating execution: {execution_id}")
        return self.api_client.request("PUT", f"/executions/{execution_id}", data=kwargs)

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

    def start_execution(
        self,
        execution_id: int
    ) -> Dict[str, Any]:
        """
        启动执行

        Args:
            execution_id: 执行ID

        Returns:
            执行数据
        """
        logger.info(f"Starting execution: {execution_id}")
        return self.api_client.request("POST", f"/executions/{execution_id}/start")

    def finish_execution(
        self,
        execution_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        完成执行

        Args:
            execution_id: 执行ID
            **kwargs: 完成参数

        Returns:
            执行数据
        """
        logger.info(f"Finishing execution: {execution_id}")
        return self.api_client.request("POST", f"/executions/{execution_id}/finish", data=kwargs)
