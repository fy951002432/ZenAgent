"""
Agent基类

所有角色Agent继承此类，实现统一的接口和行为规范
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
from loguru import logger

from ..api.client import ZenTaoAPIClient


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentState(Enum):
    """Agent状态枚举"""
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class BaseAgent(ABC):
    """
    Agent基类

    定义所有角色Agent的统一接口和行为规范
    """

    def __init__(
        self,
        name: str,
        role: str,
        api_client: ZenTaoAPIClient,
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化Agent

        Args:
            name: Agent名称
            role: Agent角色标识
            api_client: 禅道API客户端
            config: Agent配置
        """
        self.name = name
        self.role = role
        self.api_client = api_client
        self.config = config or {}
        self.context: Dict[str, Any] = {}
        self.state = AgentState.IDLE
        self.current_task: Optional[Dict[str, Any]] = None
        self.task_history: List[Dict[str, Any]] = []

        logger.info(f"Agent '{name}' initialized as {role}")

    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """
        返回Agent能力列表

        Returns:
            能力名称列表
        """
        pass

    @abstractmethod
    def get_permissions(self) -> List[str]:
        """
        返回Agent权限列表

        Returns:
            权限字符串列表，格式如 "resource:action" (如 "product:create")
        """
        pass

    @abstractmethod
    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理任务的核心方法

        Args:
            task: 任务字典，包含以下字段:
                - action: 动作类型 (如 "create_project", "update_task")
                - params: 动作参数
                - task_id: 任务ID（可选）

        Returns:
            处理结果字典，包含:
                - success: 是否成功
                - data: 返回数据
                - error: 错误信息（如果失败）
        """
        pass

    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行任务（包装方法，包含状态管理和日志）

        Args:
            task: 任务数据

        Returns:
            执行结果
        """
        self.state = AgentState.BUSY
        self.current_task = task
        task["start_time"] = datetime.now().isoformat()

        action = task.get("action", "unknown")
        logger.info(f"Agent '{self.name}' executing action: {action}")

        try:
            result = self.process_task(task)
            # 保留process_task返回的success状态，仅在未设置时默认为True
            if "success" not in result:
                result["success"] = True
            self.state = AgentState.IDLE
            self._record_task(task, result)
            return result

        except Exception as e:
            logger.error(f"Agent '{self.name}' error: {str(e)}")
            self.state = AgentState.ERROR
            error_result = {
                "success": False,
                "error": str(e),
                "agent": self.name,
                "role": self.role,
            }
            self._record_task(task, error_result)
            return error_result

        finally:
            self.current_task = None

    def _record_task(self, task: Dict[str, Any], result: Dict[str, Any]) -> None:
        """
        记录任务到历史

        Args:
            task: 任务数据
            result: 执行结果
        """
        record = {
            "task": task,
            "result": result,
            "timestamp": datetime.now().isoformat(),
            "agent": self.name,
            "role": self.role,
        }
        self.task_history.append(record)
        # 限制历史记录数量
        if len(self.task_history) > 100:
            self.task_history = self.task_history[-100:]

    def update_context(self, key: str, value: Any) -> None:
        """
        更新Agent上下文

        Args:
            key: 上下文键
            value: 上下文值
        """
        self.context[key] = value
        logger.debug(f"Agent '{self.name}' context updated: {key}")

    def get_context(self, key: str, default: Any = None) -> Any:
        """
        获取Agent上下文

        Args:
            key: 上下文键
            default: 默认值

        Returns:
            上下文值
        """
        return self.context.get(key, default)

    def clear_context(self) -> None:
        """清空Agent上下文"""
        self.context.clear()
        logger.debug(f"Agent '{self.name}' context cleared")

    def get_state(self) -> AgentState:
        """获取Agent当前状态"""
        return self.state

    def get_current_task(self) -> Optional[Dict[str, Any]]:
        """获取当前正在执行的任务"""
        return self.current_task

    def get_task_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取任务历史

        Args:
            limit: 返回记录数量限制

        Returns:
            任务历史记录列表
        """
        return self.task_history[-limit:]

    def has_permission(self, permission: str) -> bool:
        """
        检查Agent是否有指定权限

        Args:
            permission: 权限字符串，格式 "resource:action"

        Returns:
            是否有权限
        """
        return permission in self.get_permissions()

    def can_execute_action(self, action: str) -> bool:
        """
        检查Agent是否能执行指定动作

        Args:
            action: 动作名称

        Returns:
            是否能执行
        """
        capabilities = self.get_capabilities()
        return action in capabilities

    def get_info(self) -> Dict[str, Any]:
        """
        获取Agent信息

        Returns:
            Agent信息字典
        """
        return {
            "name": self.name,
            "role": self.role,
            "state": self.state.value,
            "capabilities": self.get_capabilities(),
            "permissions": self.get_permissions(),
            "current_task": self.current_task,
            "context_keys": list(self.context.keys()),
            "tasks_executed": len(self.task_history),
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name} role={self.role} state={self.state.value}>"
