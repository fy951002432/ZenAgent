"""
Bug服务

封装Bug相关的业务逻辑
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from ..api.client import ZenTaoAPIClient


class BugService:
    """
    Bug服务

    封装Bug管理的业务逻辑
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        """
        初始化Bug服务

        Args:
            api_client: 禅道API客户端
        """
        self.api_client = api_client

    def create_bug(
        self,
        product: int,
        title: str,
        severity: str = "major",
        steps: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建Bug

        Args:
            product: 产品ID
            title: Bug标题
            severity: 严重程度 (fatal/serious/major/minor/trivial)
            steps: 复现步骤
            description: Bug描述
            **kwargs: 其他Bug属性

        Returns:
            创建的Bug数据
        """
        logger.info(f"Creating bug: {title} (severity={severity})")

        params = {"product": product, "title": title, "severity": severity}
        if steps:
            params["steps"] = steps
        if description:
            params["desc"] = description
        params.update(kwargs)

        return self.api_client.create_bug(**params)

    def get_product_bugs(
        self,
        product_id: int,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        获取产品Bug列表

        Args:
            product_id: 产品ID
            page: 页码
            limit: 每页数量

        Returns:
            Bug列表数据
        """
        logger.debug(f"Getting bugs for product {product_id}")
        return self.api_client.get_bugs(product_id, page=page, limit=limit)

    def resolve_bug(
        self,
        bug_id: int,
        resolution: str = "fixed",
        **kwargs
    ) -> Dict[str, Any]:
        """
        解决Bug

        Args:
            bug_id: BugID
            resolution: 解决方案 (fixed/postponed/willnotfix/...)
            **kwargs: 其他解决参数

        Returns:
            Bug数据
        """
        logger.info(f"Resolving bug {bug_id}: {resolution}")
        return self.api_client.resolve_bug(bug_id, resolution, **kwargs)

    def close_bug(
        self,
        bug_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        关闭Bug

        Args:
            bug_id: BugID
            **kwargs: 其他关闭参数

        Returns:
            Bug数据
        """
        logger.info(f"Closing bug {bug_id}")
        return self.api_client.request("POST", f"/bugs/{bug_id}/close", data=kwargs)
