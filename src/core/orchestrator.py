"""
Agent编排器

负责任务分发、Agent协调、并行执行管理
"""
import asyncio
from typing import Any, Dict, List, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from loguru import logger

from .base_agent import BaseAgent
from .context_manager import ContextManager
from ..api.client import ZenTaoAPIClient


class AgentOrchestrator:
    """
    Agent编排器

    负责：
    - 解析用户请求意图
    - 确定需要的Agent列表
    - 分发任务到指定Agent
    - 协调多Agent并行执行
    - 管理共享上下文
    """

    def __init__(
        self,
        agents: Dict[str, BaseAgent],
        context_manager: Optional[ContextManager] = None,
        max_workers: int = 5,
    ):
        """
        初始化编排器

        Args:
            agents: Agent字典 {agent_name: agent_instance}
            context_manager: 上下文管理器（可选，默认创建新实例）
            max_workers: 最大并行工作线程数
        """
        self.agents = agents
        self.context_manager = context_manager or ContextManager()
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

        # 初始化Agent引用到上下文
        self._initialize_context()

        logger.info(f"AgentOrchestrator initialized with {len(agents)} agents")

    def _initialize_context(self) -> None:
        """初始化上下文，注册所有Agent"""
        for agent_name, agent in self.agents.items():
            self.context_manager.set(f"agent:{agent_name}:info", agent.get_info())

    def process(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理用户请求

        Args:
            request: 请求字典，包含:
                - action: 动作类型
                - agents: 指定的Agent列表（可选）
                - parallel: 是否并行执行（默认True）
                - params: 动作参数
                - context: 额外的上下文数据（可选）

        Returns:
            处理结果字典
        """
        action = request.get("action", "unknown")
        parallel = request.get("parallel", True)

        logger.info(f"Processing request: action={action}, parallel={parallel}")

        # 添加额外的上下文
        if "context" in request:
            for key, value in request["context"].items():
                self.context_manager.set(key, value)

        # 确定需要的Agent
        agent_names = self._determine_agents(request)
        if not agent_names:
            return {
                "success": False,
                "error": "No agents found for the given request",
                "request": request,
            }

        # 执行任务
        if parallel and len(agent_names) > 1:
            results = self._execute_parallel(agent_names, request)
        else:
            results = self._execute_sequential(agent_names, request)

        return {
            "success": True,
            "action": action,
            "results": results,
            "timestamp": self.context_manager.get("_last_execution_time"),
        }

    def _determine_agents(self, request: Dict[str, Any]) -> List[str]:
        """
        确定执行请求需要的Agent列表

        Args:
            request: 请求数据

        Returns:
            Agent名称列表
        """
        # 如果请求明确指定了Agent
        if "agents" in request:
            specified = request["agents"]
            if isinstance(specified, str):
                specified = [specified]
            # 验证Agent存在
            return [name for name in specified if name in self.agents]

        # 根据动作类型自动推断
        action = request.get("action", "")
        agent_mapping = {
            # 产品相关
            "create_product": ["product_manager"],
            "update_product": ["product_manager"],
            "create_story": ["product_manager"],
            "create_plan": ["product_manager"],

            # 项目相关
            "create_project": ["project_manager"],
            "update_project": ["project_manager"],
            "create_execution": ["project_manager"],

            # 任务相关
            "create_task": ["project_manager"],
            "assign_task": ["project_manager"],
            "update_task_status": [],  # 可以是任何工程师

            # Bug相关
            "create_bug": ["test_engineer"],
            "resolve_bug": [],  # 可以是任何工程师
        }

        return agent_mapping.get(action, [])

    def _execute_sequential(
        self,
        agent_names: List[str],
        request: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        顺序执行多个Agent

        Args:
            agent_names: Agent名称列表
            request: 请求数据

        Returns:
            执行结果字典 {agent_name: result}
        """
        results = {}
        shared_context = {}

        for agent_name in agent_names:
            agent = self.agents.get(agent_name)
            if not agent:
                results[agent_name] = {
                    "success": False,
                    "error": f"Agent '{agent_name}' not found",
                }
                continue

            # 准备任务数据，包含共享上下文
            task = {
                "action": request.get("action"),
                "params": request.get("params", {}),
                "context": {**shared_context, **request.get("context", {})},
            }

            logger.info(f"Executing agent sequentially: {agent_name}")
            result = agent.execute(task)
            results[agent_name] = result

            # 更新共享上下文（如果Agent返回了新数据）
            if result.get("success") and isinstance(result.get("data"), dict):
                shared_context.update(result["data"])

        return results

    def _execute_parallel(
        self,
        agent_names: List[str],
        request: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        并行执行多个Agent

        Args:
            agent_names: Agent名称列表
            request: 请求数据

        Returns:
            执行结果字典 {agent_name: result}
        """
        results = {}
        futures = {}

        # 准备任务数据
        task_data = {
            "action": request.get("action"),
            "params": request.get("params", {}),
            "context": request.get("context", {}),
        }

        # 提交所有任务到线程池
        for agent_name in agent_names:
            agent = self.agents.get(agent_name)
            if not agent:
                results[agent_name] = {
                    "success": False,
                    "error": f"Agent '{agent_name}' not found",
                }
                continue

            future = self.executor.submit(self._execute_agent_wrapper, agent, task_data)
            futures[future] = agent_name

        # 收集结果
        for future in as_completed(futures):
            agent_name = futures[future]
            try:
                result = future.result()
                results[agent_name] = result
            except Exception as e:
                logger.error(f"Agent {agent_name} execution failed: {str(e)}")
                results[agent_name] = {
                    "success": False,
                    "error": str(e),
                }

        return results

    def _execute_agent_wrapper(
        self,
        agent: BaseAgent,
        task_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Agent执行包装函数（用于线程池）

        Args:
            agent: Agent实例
            task_data: 任务数据

        Returns:
            执行结果
        """
        logger.info(f"Executing agent in parallel: {agent.name}")
        return agent.execute(task_data)

    def get_agent(self, agent_name: str) -> Optional[BaseAgent]:
        """
        获取指定Agent

        Args:
            agent_name: Agent名称

        Returns:
            Agent实例或None
        """
        return self.agents.get(agent_name)

    def get_all_agents(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有Agent信息

        Returns:
            Agent信息字典
        """
        return {
            name: agent.get_info()
            for name, agent in self.agents.items()
        }

    def get_agent_capabilities(self, agent_name: str) -> Optional[List[str]]:
        """
        获取Agent能力列表

        Args:
            agent_name: Agent名称

        Returns:
            能力列表或None
        """
        agent = self.get_agent(agent_name)
        return agent.get_capabilities() if agent else None

    def broadcast(
        self,
        action: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        向所有Agent广播任务

        Args:
            action: 动作类型
            params: 动作参数

        Returns:
            所有Agent的执行结果
        """
        request = {
            "action": action,
            "params": params or {},
            "agents": list(self.agents.keys()),
            "parallel": True,
        }
        return self.process(request)

    def shutdown(self) -> None:
        """关闭编排器，释放资源"""
        self.executor.shutdown(wait=True)
        logger.info("AgentOrchestrator shutdown")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.shutdown()

    def __repr__(self) -> str:
        return (
            f"<AgentOrchestrator "
            f"agents={len(self.agents)} "
            f"max_workers={self.max_workers}>"
        )
