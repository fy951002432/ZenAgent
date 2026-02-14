"""
项目服务

封装项目相关的业务逻辑
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from ..api.client import ZenTaoAPIClient


class ProjectService:
    """
    项目服务

    封装项目管理的业务逻辑
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        """
        初始化项目服务

        Args:
            api_client: 禅道API客户端
        """
        self.api_client = api_client

    def create_project(
        self,
        name: str,
        model: str = "scrum",
        product: Optional[int] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建项目

        Args:
            name: 项目名称
            model: 项目模型 (scrum/waterfall/...)
            product: 关联产品ID
            description: 项目描述
            **kwargs: 其他项目属性

        Returns:
            创建的项目数据
        """
        logger.info(f"Creating project: {name} (model={model})")

        params = {"name": name, "model": model}
        if product:
            params["product"] = product
        if description:
            params["desc"] = description
        params.update(kwargs)

        return self.api_client.create_project(**params)

    def get_project(self, project_id: int) -> Dict[str, Any]:
        """
        获取项目详情

        Args:
            project_id: 项目ID

        Returns:
            项目数据
        """
        logger.debug(f"Getting project: {project_id}")
        return self.api_client.get_project(project_id)

    def get_projects(
        self,
        page: int = 1,
        limit: int = 20,
        **filters
    ) -> Dict[str, Any]:
        """
        获取项目列表

        Args:
            page: 页码
            limit: 每页数量
            **filters: 过滤条件

        Returns:
            项目列表数据
        """
        logger.debug(f"Getting projects list: page={page}, limit={limit}")
        return self.api_client.get_projects(page=page, limit=limit)

    def update_project(
        self,
        project_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        更新项目

        Args:
            project_id: 项目ID
            **kwargs: 要更新的字段

        Returns:
            更新后的项目数据
        """
        logger.info(f"Updating project: {project_id}")
        return self.api_client.update_project(project_id, **kwargs)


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
            begin: 开始时间
            end: 结束时间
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
