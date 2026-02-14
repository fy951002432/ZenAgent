"""
测试工程师Agent

负责测试执行、Bug提交、质量保障
"""
from typing import Any, Dict, List
from loguru import logger

from ..core.base_agent import BaseAgent
from ..api.client import ZenTaoAPIClient


class TestEngineerAgent(BaseAgent):
    """
    测试工程师Agent

    职责:
    - 测试执行
    - Bug提交和验证
    - 测试用例管理
    - 质量报告
    """

    def __init__(self, api_client: ZenTaoAPIClient):
        super().__init__(
            name="测试工程师",
            role="test_engineer",
            api_client=api_client,
        )

    def get_capabilities(self) -> List[str]:
        """返回Agent能力列表"""
        return [
            "create_bug",
            "resolve_bug",
            "verify_bug",
            "get_bugs",
            "create_test_task",
            "update_test_task",
            "execute_test_case",
            "generate_test_report",
        ]

    def get_permissions(self) -> List[str]:
        """返回Agent权限列表"""
        return [
            "bug:create",
            "bug:verify",
            "bug:resolve",
            "bug:read",
            "testtask:create",
            "testcase:create",
            "testcase:execute",
        ]

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理测试工程师任务

        Args:
            task: 任务字典，包含action和params

        Returns:
            处理结果
        """
        action = task.get("action")
        params = task.get("params", {})

        logger.info(f"TestEngineer processing action: {action}")

        # 根据动作类型分发处理
        if action == "create_bug":
            result = self._create_bug(params)
        elif action == "resolve_bug":
            result = self._resolve_bug(params)
        elif action == "verify_bug":
            result = self._verify_bug(params)
        elif action == "get_bugs":
            result = self._get_bugs(params)
        elif action == "create_test_task":
            result = self._create_test_task(params)
        elif action == "update_test_task":
            result = self._update_test_task(params)
        elif action == "execute_test_case":
            result = self._execute_test_case(params)
        elif action == "generate_test_report":
            result = self._generate_test_report(params)
        else:
            result = {
                "success": False,
                "error": f"Unknown action: {action}",
                "action": action,
            }

        return result

    # ========== Bug管理 ==========

    def _create_bug(self, params: Dict) -> Dict:
        """创建Bug"""
        try:
            bug = self.api_client.create_bug(**params)
            self.update_context("last_bug_id", bug.get("id"))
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

    def _verify_bug(self, params: Dict) -> Dict:
        """
        验证Bug

        Bug被修复后，测试工程师验证并关闭
        """
        try:
            bug_id = params.get("bug_id")
            comment = params.get("comment", "Bug验证通过")

            # 禅道v2使用 PUT /bugs/{id}/close 来关闭已修复的Bug
            bug = self.api_client.request(
                "PUT",
                f"/bugs/{bug_id}/close",
                data={"comment": comment}
            )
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

    # ========== 测试任务管理 ==========

    def _create_test_task(self, params: Dict) -> Dict:
        """
        创建测试任务

        测试任务是禅道中的一种特殊任务类型
        """
        try:
            # 设置测试任务类型
            params.setdefault("type", "test")
            # 兼容 execution_id -> executionID
            if "execution_id" in params and "executionID" not in params:
                params["executionID"] = params.pop("execution_id")
            task = self.api_client.create_task(**params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _update_test_task(self, params: Dict) -> Dict:
        """更新测试任务"""
        try:
            task_id = params.pop("task_id")
            task = self.api_client.update_task(task_id, **params)
            return {"success": True, "data": task}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 测试用例执行 ==========

    def _execute_test_case(self, params: Dict) -> Dict:
        """
        执行测试用例

        注意：禅道API可能需要使用专门的测试用例执行端点
        """
        try:
            case_id = params.get("case_id")
            result = params.get("result", "pass")
            steps = params.get("steps", "")

            # 禅道的测试用例执行API
            execution_result = self.api_client.request(
                "POST",
                f"/testcases/{case_id}/run",
                data={"result": result, "steps": steps}
            )
            return {"success": True, "data": execution_result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== 测试报告 ==========

    def _generate_test_report(self, params: Dict) -> Dict:
        """
        生成测试报告

        收集测试相关的数据并生成报告
        """
        try:
            execution_id = params.get("execution_id")
            product_id = params.get("product_id")

            # 获取任务和Bug数据
            tasks_data = self.api_client.get_tasks(execution_id, limit=100)
            bugs_data = self.api_client.get_bugs(product_id, limit=100)

            # 生成报告
            report = {
                "execution_id": execution_id,
                "product_id": product_id,
                "total_tasks": tasks_data.get("total", 0),
                "total_bugs": bugs_data.get("total", 0),
                "tasks": tasks_data.get("tasks", []),
                "bugs": bugs_data.get("bugs", []),
                "generated_at": params.get("timestamp", "")
            }

            return {"success": True, "data": report}
        except Exception as e:
            return {"success": False, "error": str(e)}
