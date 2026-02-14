"""
产品服务

封装产品相关的业务逻辑
"""
from typing import Any, Dict, List, Optional
from loguru import logger

from ..api.client import ZenTaoAPIClient


class ProductService:
    """
    产品服务

    封装产品管理的业务逻辑
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        """
        初始化产品服务

        Args:
            api_client: 禅道API客户端
        """
        self.api_client = api_client

    def create_product(
        self,
        name: str,
        code: str,
        vision: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建产品

        Args:
            name: 产品名称
            code: 产品代号
            vision: 产品愿景
            description: 产品描述
            **kwargs: 其他产品属性

        Returns:
            创建的产品数据
        """
        logger.info(f"Creating product: {name} ({code})")

        params = {"name": name, "code": code}
        if vision:
            params["vision"] = vision
        if description:
            params["desc"] = description
        params.update(kwargs)

        return self.api_client.create_product(**params)

    def get_product(self, product_id: int) -> Dict[str, Any]:
        """
        获取产品详情

        Args:
            product_id: 产品ID

        Returns:
            产品数据
        """
        logger.debug(f"Getting product: {product_id}")
        return self.api_client.get_product(product_id)

    def get_products(
        self,
        page: int = 1,
        limit: int = 20,
        **filters
    ) -> Dict[str, Any]:
        """
        获取产品列表

        Args:
            page: 页码
            limit: 每页数量
            **filters: 过滤条件

        Returns:
            产品列表数据
        """
        logger.debug(f"Getting products list: page={page}, limit={limit}")
        return self.api_client.get_products(page=page, limit=limit)

    def update_product(
        self,
        product_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        更新产品

        Args:
            product_id: 产品ID
            **kwargs: 要更新的字段

        Returns:
            更新后的产品数据
        """
        logger.info(f"Updating product: {product_id}")
        return self.api_client.update_product(product_id, **kwargs)

    def create_product_plan(
        self,
        product: int,
        title: str,
        begin: Optional[str] = None,
        end: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建产品计划

        Args:
            product: 产品ID
            title: 计划标题
            begin: 开始时间
            end: 结束时间
            **kwargs: 其他计划属性

        Returns:
            创建的计划数据
        """
        logger.info(f"Creating product plan for product {product}: {title}")

        params = {"product": product, "title": title}
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        params.update(kwargs)

        return self.api_client.create_plan(**params)

    def get_product_plans(
        self,
        product_id: int,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        获取产品计划列表

        Args:
            product_id: 产品ID
            page: 页码
            limit: 每页数量

        Returns:
            计划列表数据
        """
        logger.debug(f"Getting plans for product {product_id}")
        return self.api_client.get_plans(product_id, page=page, limit=limit)
