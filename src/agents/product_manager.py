"""
产品经理Agent

负责产品规划、需求管理、产品计划管理
"""
from typing import Any, Dict, List
from loguru import logger

from ..core.base_agent import BaseAgent
from ..api.client import ZenTaoAPIClient


class ProductManagerAgent(BaseAgent):
    """
    产品经理Agent

    职责:
    - 产品规划
    - 需求管理
    - 产品计划管理
    - 优先级排序
    - 产品路线图管理
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__(
            name="产品经理",
            role="product_manager",
            api_client=api_client,
        )

    def get_capabilities(self) -> List[str]:
        """返回Agent能力列表"""
        return [
            "create_product",
            "update_product",
            "get_product",
            "get_products",
            "create_story",
            "update_story",
            "get_story",
            "get_stories",
            "create_plan",
            "update_plan",
            "get_plan",
            "get_plans",
        ]

    def get_permissions(self) -> List[str]:
        """返回Agent权限列表"""
        return [
            "product:create",
            "product:update",
            "product:read",
            "story:create",
            "story:update",
            "story:read",
            "plan:create",
            "plan:update",
            "plan:read",
        ]

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理产品经理任务

        Args:
            task: 任务字典，包含action和params

        Returns:
            处理结果
        """
        action = task.get("action")
        params = task.get("params", {})

        logger.info(f"ProductManager processing action: {action}")

        # 根据动作类型分发处理
        if action == "create_product":
            result = self._create_product(params)
        elif action == "update_product":
            result = self._update_product(params)
        elif action == "get_product":
            result = self._get_product(params)
        elif action == "get_products":
            result = self._get_products(params)
        elif action == "create_story":
            result = self._create_story(params)
        elif action == "update_story":
            result = self._update_story(params)
        elif action == "get_story":
            result = self._get_story(params)
        elif action == "get_stories":
            result = self._get_stories(params)
        elif action == "create_plan":
            result = self._create_plan(params)
        elif action == "update_plan":
            result = self._update_plan(params)
        elif action == "get_plan":
            result = self._get_plan(params)
        elif action == "get_plans":
            result = self._get_plans(params)
        else:
            result = {
                "success": False,
                "error": f"Unknown action: {action}",
                "action": action,
            }

        return result

    # ========== 产品管理 ==========

    def _create_product(self, params: Dict) -> Dict:
        """创建产品"""
        try:
            product = self.api_client.create_product(**params)
            self.update_context("last_product_id", product.get("id"))
            return {"success": True, "data": product}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_product(self, params: Dict) -> Dict:
        """更新产品"""
        try:
            product_id = params.pop("product_id")
            product = self.api_client.update_product(product_id, **params)
            return {"success": True, "data": product}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_product(self, params: Dict) -> Dict:
        """获取产品详情"""
        try:
            product_id = params.get("product_id")
            product = self.api_client.get_product(product_id)
            return {"success": True, "data": product}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_products(self, params: Dict) -> Dict:
        """获取产品列表"""
        try:
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            products = self.api_client.get_products(page=page, limit=limit)
            return {"success": True, "data": products}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 需求管理 ==========

    def _create_story(self, params: Dict) -> Dict:
        """创建需求"""
        try:
            story = self.api_client.create_story(**params)
            self.update_context("last_story_id", story.get("id"))
            return {"success": True, "data": story}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_story(self, params: Dict) -> Dict:
        """更新需求（注意：禅道API可能使用不同的端点）"""
        # 禅道API中更新需求可能使用不同的方法
        # 这里简化处理，实际需要根据禅道API文档调整
        try:
            story_id = params.pop("story_id")
            # 假设使用PUT方法
            story = self.api_client.request(
                "PUT",
                f"/stories/{story_id}",
                data=params
            )
            return {"success": True, "data": story}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_story(self, params: Dict) -> Dict:
        """获取需求详情"""
        try:
            story_id = params.get("story_id")
            story = self.api_client.request("GET", f"/stories/{story_id}")
            return {"success": True, "data": story}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_stories(self, params: Dict) -> Dict:
        """获取需求列表"""
        try:
            product_id = params.get("product_id")
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            stories = self.api_client.get_stories(product_id, page=page, limit=limit)
            return {"success": True, "data": stories}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 产品计划管理 ==========

    def _create_plan(self, params: Dict) -> Dict:
        """创建产品计划"""
        try:
            plan = self.api_client.create_plan(**params)
            self.update_context("last_plan_id", plan.get("id"))
            return {"success": True, "data": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_plan(self, params: Dict) -> Dict:
        """更新产品计划"""
        try:
            plan_id = params.pop("plan_id")
            plan = self.api_client.request(
                "PUT",
                f"/productplans/{plan_id}",
                data=params
            )
            return {"success": True, "data": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_plan(self, params: Dict) -> Dict:
        """获取产品计划详情"""
        try:
            plan_id = params.get("plan_id")
            plan = self.api_client.request("GET", f"/productplans/{plan_id}")
            return {"success": True, "data": plan}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_plans(self, params: Dict) -> Dict:
        """获取产品计划列表"""
        try:
            product_id = params.get("product_id")
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            plans = self.api_client.get_plans(product_id, page=page, limit=limit)
            return {"success": True, "data": plans}
        except Exception as e:
            return {"success": False, "error": str(e)}
