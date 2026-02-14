"""
项目经理Agent

负责项目规划、执行管理、进度监控、任务分配
"""
from typing import Any, Dict, List
from loguru import logger

from ..core.base_agent import BaseAgent
from ..api.client import ZenTaoAPIClient


class ProjectManagerAgent(BaseAgent):
    """
    项目经理Agent

    职责:
    - 项目规划与创建
    - 进度监控
    - 资源分配
    - 项目执行管理
    - 任务分配
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__(
            name="项目经理",
            role="project_manager",
            api_client=api_client,
        )

    def get_capabilities(self) -> List[str]:
        """返回Agent能力列表"""
        return [
            "create_project",
            "update_project",
            "get_project",
            "get_projects",
            "create_execution",
            "update_execution",
            "get_execution",
            "get_executions",
            "create_task",
            "update_task",
            "get_task",
            "get_tasks",
            "start_task",
            "finish_task",
            "assign_task",
        ]

    def get_permissions(self) -> List[str]:
        """返回Agent权限列表"""
        return [
            "project:create",
            "project:update",
            "project:read",
            "execution:create",
            "execution:update",
            "execution:read",
            "task:create",
            "task:update",
            "task:read",
            "task:assign",
        ]

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理项目经理任务

        Args:
            task: 任务字典，包含action和params

        Returns:
            处理结果
        """
        action = task.get("action")
        params = task.get("params", {})

        logger.info(f"ProjectManager processing action: {action}")

        # 根据动作类型分发处理
        if action == "create_project":
            result = self._create_project(params)
        elif action == "update_project":
            result = self._update_project(params)
        elif action == "get_project":
            result = self._get_project(params)
        elif action == "get_projects":
            result = self._get_projects(params)
        elif action == "create_execution":
            result = self._create_execution(params)
        elif action == "create_task":
            result = self._create_task(params)
        elif action == "update_task":
            result = self._update_task(params)
        elif action == "get_task":
            result = self._get_task(params)
        elif action == "get_tasks":
            result = self._get_tasks(params)
        elif action == "start_task":
            result = self._start_task(params)
        elif action == "finish_task":
            result = self._finish_task(params)
        elif action == "assign_task":
            result = self._assign_task(params)
        else:
            result = {
                "success": False,
                "error": f"Unknown action: {action}",
                "action": action,
            }

        return result

    # ========== 项目管理 ==========

    def _create_project(self, params: Dict) -> Dict:
        """创建项目"""
        try:
            project = self.api_client.create_project(**params)
            self.update_context("last_project_id", project.get("id"))
            return {"success": True, "data": project}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_project(self, params: Dict) -> Dict:
        """更新项目"""
        try:
            project_id = params.pop("project_id")
            project = self.api_client.update_project(project_id, **params)
            return {"success": True, "data": project}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_project(self, params: Dict) -> Dict:
        """获取项目详情"""
        try:
            project_id = params.get("project_id")
            project = self.api_client.get_project(project_id)
            return {"success": True, "data": project}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_projects(self, params: Dict) -> Dict:
        """获取项目列表"""
        try:
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            projects = self.api_client.get_projects(page=page, limit=limit)
            return {"success": True, "data": projects}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 执行/迭代管理 ==========

    def _create_execution(self, params: Dict) -> Dict:
        """创建执行/迭代"""
        try:
            execution = self.api_client.create_execution(**params)
            self.update_context("last_execution_id", execution.get("id"))
            return {"success": True, "data": execution}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 任务管理 ==========

    def _create_task(self, params: Dict) -> Dict:
        """创建任务"""
        try:
            task = self.api_client.create_task(**params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_task(self, params: Dict) -> Dict:
        """更新任务"""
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

    def _get_tasks(self, params: Dict) -> Dict:
        """获取任务列表"""
        try:
            execution_id = params.get("execution_id")
            page = params.get("page", 1)
            limit = params.get("limit", 20)
            tasks = self.api_client.get_tasks(execution_id, page=page, limit=limit)
            return {"success": True, "data": tasks}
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
            task_id = params.get("task_id")
            task = self.api_client.finish_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _assign_task(self, params: Dict) -> Dict:
        """分配任务"""
        try:
            task_id = params.pop("task_id")
            # 分配任务通过更新任务实现
            task = self.api_client.update_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}
