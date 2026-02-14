"""
前端工程师Agent

负责前端开发、UI实现、前端Bug修复
"""
from typing import Any, Dict, List
from loguru import logger

from ..core.base_agent import BaseAgent
from ..api.client import ZenTaoAPIClient


class FrontendEngineerAgent(BaseAgent):
    """
    前端工程师Agent

    职责:
    - 前端任务执行
    - UI组件实现
    - 前端Bug修复
    - 进度上报
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__(
            name="前端工程师",
            role="frontend_engineer",
            api_client=api_client,
        )

    def get_capabilities(self) -> List[str]:
        """返回Agent能力列表"""
        return [
            "update_task",
            "get_task",
            "start_task",
            "finish_task",
            "create_bug",
            "resolve_bug",
            "get_bugs",
            "report_progress",
        ]

    def get_permissions(self) -> List[str]:
        """返回Agent权限列表"""
        return [
            "task:update",
            "task:read",
            "bug:create",
            "bug:resolve",
            "bug:read",
            "effort:report",
        ]

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理前端工程师任务

        Args:
            task: 任务字典，包含action和params

        Returns:
            处理结果
        """
        action = task.get("action")
        params = task.get("params", {})

        logger.info(f"FrontendEngineer processing action: {action}")

        # 根据动作类型分发处理
        if action == "update_task":
            result = self._update_task(params)
        elif action == "get_task":
            result = self._get_task(params)
        elif action == "start_task":
            result = self._start_task(params)
        elif action == "finish_task":
            result = self._finish_task(params)
        elif action == "create_bug":
            result = self._create_bug(params)
        elif action == "resolve_bug":
            result = self._resolve_bug(params)
        elif action == "get_bugs":
            result = self._get_bugs(params)
        elif action == "report_progress":
            result = self._report_progress(params)
        else:
            result = {
                "success": False,
                "error": f"Unknown action: {action}",
                "action": action,
            }

        return result

    # ========== 任务管理 ==========

    def _update_task(self, params: Dict) -> Dict:
        """更新任务状态"""
        try:
            task_id = params.pop("task_id")
            task = self.api_client.update_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_task(self, params: Dict) -> Dict:
        """获取任务详情"""
        try:
            task_id = params.get("task_id")
            task = self.api_client.get_task(task_id)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _start_task(self, params: Dict) -> Dict:
        """开始任务"""
        try:
            task_id = params.get("task_id")
            task = self.api_client.start_task(task_id)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _finish_task(self, params: Dict) -> Dict:
        """完成任务"""
        try:
            task_id = params.pop("task_id")
            task = self.api_client.finish_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== Bug管理 ==========

    def _create_bug(self, params: Dict) -> Dict:
        """创建前端Bug"""
        try:
            # 标记为前端Bug
            params.setdefault("type", "frontend")
            bug = self.api_client.create_bug(**params)
            return {"success": True, "data": bug}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _resolve_bug(self, params: Dict) -> Dict:
        """解决Bug"""
        try:
            bug_id = params.pop("bug_id")
            resolution = params.pop("resolution", "fixed")
            bug = self.api_client.resolve_bug(bug_id, resolution, **params)
            return {"success": True, "data": bug}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_bugs(self, params: Dict) -> Dict:
        """获取Bug列表"""
        try:
            product_id = params.get("product_id")
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            bugs = self.api_client.get_bugs(product_id, page=page, limit=limit)
            return {"success": True, "data": bugs}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 进度上报 ==========

    def _report_progress(self, params: Dict) -> Dict:
        """上报工作进度"""
        try:
            task_id = params.get("task_id")
            consumed = params.get("consumed", 0)
            comment = params.get("comment", "")

            # 更新任务，记录已消耗工时和备注
            task = self.api_client.update_task(
                task_id,
                consumed=consumed,
                comment=comment
            )
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}
