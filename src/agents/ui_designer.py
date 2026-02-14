"""
UI设计师Agent

负责UI设计、设计评审、设计规范管理
"""
from typing import Any, Dict, List
from loguru import logger

from ..core.base_agent import BaseAgent
from ..api.client import ZenTaoAPIClient


class UIDesignerAgent(BaseAgent):
    """
    UI设计师Agent

    职责:
    - UI设计任务
    - 设计规范管理
    - 设计评审
    - 设计资源上传
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__(
            name="UI设计师",
            role="ui_designer",
            api_client=api_client,
        )

    def get_capabilities(self) -> List[str]:
        """返回Agent能力列表"""
        return [
            "create_design_task",
            "update_design_task",
            "get_design_task",
            "submit_design_review",
            "update_design_status",
            "upload_design_asset",
            "link_design_to_story",
        ]

    def get_permissions(self) -> List[str]:
        """返回Agent权限列表"""
        return [
            "task:create",
            "task:update",
            "task:read",
            "doc:upload",
            "story:link",
        ]

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理UI设计师任务

        Args:
            task: 任务字典，包含action和params

        Returns:
            处理结果
        """
        action = task.get("action")
        params = task.get("params", {})

        logger.info(f"UIDesigner processing action: {action}")

        # 根据动作类型分发处理
        if action == "create_design_task":
            result = self._create_design_task(params)
        elif action == "update_design_task":
            result = self._update_design_task(params)
        elif action == "get_design_task":
            result = self._get_design_task(params)
        elif action == "submit_design_review":
            result = self._submit_design_review(params)
        elif action == "update_design_status":
            result = self._update_design_status(params)
        elif action == "upload_design_asset":
            result = self._upload_design_asset(params)
        elif action == "link_design_to_story":
            result = self._link_design_to_story(params)
        else:
            result = {
                "success": False,
                "error": f"Unknown action: {action}",
                "action": action,
            }

        return result

    # ========== 设计任务管理 ==========

    def _create_design_task(self, params: Dict) -> Dict:
        """
        创建设计任务

        设计任务本质上是禅道中的任务，但带有特定类型
        """
        try:
            # 设置设计任务类型
            params.setdefault("type", "design")
            task = self.api_client.create_task(**params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_design_task(self, params: Dict) -> Dict:
        """更新设计任务"""
        try:
            task_id = params.pop("task_id")
            task = self.api_client.update_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_design_task(self, params: Dict) -> Dict:
        """获取设计任务详情"""
        try:
            task_id = params.get("task_id")
            task = self.api_client.get_task(task_id)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 设计评审 ==========

    def _submit_design_review(self, params: Dict) -> Dict:
        """
        提交设计评审

        通过创建任务或添加评论来实现
        """
        try:
            task_id = params.get("task_id")
            review_comment = params.get("comment", "")

            # 更新任务，添加评审备注
            task = self.api_client.update_task(
                task_id,
                comment=f"设计评审: {review_comment}"
            )
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_design_status(self, params: Dict) -> Dict:
        """
        更新设计状态

        可以通过完成任务来实现
        """
        try:
            task_id = params.get("task_id")
            status = params.get("status", "completed")

            if status == "completed":
                task = self.api_client.finish_task(
                    task_id,
                    comment=params.get("comment", "设计已完成")
                )
            else:
                task = self.api_client.update_task(
                    task_id,
                    comment=params.get("comment", f"设计状态更新为: {status}")
                )

            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 设计资源管理 ==========

    def _upload_design_asset(self, params: Dict) -> Dict:
        """
        上传设计资源

        注意：禅道API可能需要使用文件上传端点
        这里简化处理，实际需要根据禅道API文档调整
        """
        try:
            # 禅道的文件上传可能使用不同的API端点
            # 这里创建一个任务记录设计资源信息
            task_data = {
                "execution": params.get("execution_id"),
                "name": f"设计资源上传: {params.get('asset_name', '未命名')}",
                "type": "design",
                "description": params.get("description", ""),
            }
            task = self.api_client.create_task(**task_data)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _link_design_to_story(self, params: Dict) -> Dict:
        """
        关联设计到需求

        通过更新需求的字段或添加注释来实现
        """
        try:
            story_id = params.get("story_id")
            design_info = params.get("design_info", "")

            # 更新需求，添加设计信息
            story = self.api_client.request(
                "PUT",
                f"/stories/{story_id}",
                data={"spec": design_info}
            )
            return {"success": True, "data": story}
        except Exception as e:
            return {"success": False, "error": str(e)}
