"""
上下文管理器

管理Agent之间的共享上下文，支持跨Agent的数据传递
"""
from typing import Any, Dict, Optional, List
from datetime import datetime
from threading import Lock
from loguru import logger


class ContextManager:
    """
    上下文管理器

    负责管理多个Agent之间的共享上下文，支持：
    - 键值对存储
    - 命名空间隔离
    - 变更历史追踪
    - 线程安全访问
    """

    def __init__(self):
        """初始化上下文管理器"""
        self._context: Dict[str, Any] = {}
        self._namespaces: Dict[str, Dict[str, Any]] = {}
        self._history: List[Dict[str, Any]] = []
        self._lock = Lock()
        logger.info("ContextManager initialized")

    def set(self, key: str, value: Any, namespace: Optional[str] = None) -> None:
        """
        设置上下文值

        Args:
            key: 键名
            value: 键值
            namespace: 命名空间（可选）
        """
        with self._lock:
            timestamp = datetime.now().isoformat()

            if namespace:
                if namespace not in self._namespaces:
                    self._namespaces[namespace] = {}
                self._namespaces[namespace][key] = value
                logger.debug(f"Context set: {namespace}.{key} = {value}")
            else:
                self._context[key] = value
                logger.debug(f"Context set: {key} = {value}")

            # 记录变更历史
            self._history.append({
                "action": "set",
                "key": key,
                "namespace": namespace,
                "timestamp": timestamp,
            })

            # 限制历史记录数量
            if len(self._history) > 1000:
                self._history = self._history[-1000:]

    def get(self, key: str, default: Any = None, namespace: Optional[str] = None) -> Any:
        """
        获取上下文值

        Args:
            key: 键名
            default: 默认值
            namespace: 命名空间（可选）

        Returns:
            键值
        """
        with self._lock:
            if namespace:
                return self._namespaces.get(namespace, {}).get(key, default)
            return self._context.get(key, default)

    def delete(self, key: str, namespace: Optional[str] = None) -> bool:
        """
        删除上下文值

        Args:
            key: 键名
            namespace: 命名空间（可选）

        Returns:
            是否删除成功
        """
        with self._lock:
            timestamp = datetime.now().isoformat()

            if namespace:
                if namespace in self._namespaces and key in self._namespaces[namespace]:
                    del self._namespaces[namespace][key]
                    logger.debug(f"Context deleted: {namespace}.{key}")
                    self._history.append({
                        "action": "delete",
                        "key": key,
                        "namespace": namespace,
                        "timestamp": timestamp,
                    })
                    return True
                return False
            else:
                if key in self._context:
                    del self._context[key]
                    logger.debug(f"Context deleted: {key}")
                    self._history.append({
                        "action": "delete",
                        "key": key,
                        "namespace": None,
                        "timestamp": timestamp,
                    })
                    return True
                return False

    def has(self, key: str, namespace: Optional[str] = None) -> bool:
        """
        检查键是否存在

        Args:
            key: 键名
            namespace: 命名空间（可选）

        Returns:
            是否存在
        """
        with self._lock:
            if namespace:
                return namespace in self._namespaces and key in self._namespaces[namespace]
            return key in self._context

    def get_all(self, namespace: Optional[str] = None) -> Dict[str, Any]:
        """
        获取所有上下文值

        Args:
            namespace: 命名空间（可选），不指定则返回全局上下文

        Returns:
            上下文字典
        """
        with self._lock:
            if namespace:
                return self._namespaces.get(namespace, {}).copy()
            return self._context.copy()

    def clear(self, namespace: Optional[str] = None) -> None:
        """
        清空上下文

        Args:
            namespace: 命名空间（可选），不指定则清空全局上下文
        """
        with self._lock:
            timestamp = datetime.now().isoformat()

            if namespace:
                self._namespaces.pop(namespace, None)
                logger.debug(f"Context cleared: namespace={namespace}")
            else:
                self._context.clear()
                logger.debug("Global context cleared")

            self._history.append({
                "action": "clear",
                "key": "*",
                "namespace": namespace,
                "timestamp": timestamp,
            })

    def get_namespaces(self) -> List[str]:
        """
        获取所有命名空间

        Returns:
            命名空间列表
        """
        with self._lock:
            return list(self._namespaces.keys())

    def get_history(
        self,
        limit: int = 100,
        key: Optional[str] = None,
        namespace: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        获取变更历史

        Args:
            limit: 返回记录数量限制
            key: 过滤键名（可选）
            namespace: 过滤命名空间（可选）

        Returns:
            历史记录列表
        """
        with self._lock:
            history = self._history[-limit:]

            if key or namespace:
                filtered = []
                for record in history:
                    if key and record.get("key") != key:
                        continue
                    if namespace and record.get("namespace") != namespace:
                        continue
                    filtered.append(record)
                return filtered

            return history

    def export_state(self) -> Dict[str, Any]:
        """
        导出当前状态

        Returns:
            包含所有上下文和命名空间的状态字典
        """
        with self._lock:
            return {
                "global": self._context.copy(),
                "namespaces": {
                    ns: data.copy()
                    for ns, data in self._namespaces.items()
                },
                "timestamp": datetime.now().isoformat(),
            }

    def import_state(self, state: Dict[str, Any], merge: bool = True) -> None:
        """
        导入状态

        Args:
            state: 状态字典
            merge: 是否合并（True）还是替换（False）
        """
        with self._lock:
            timestamp = datetime.now().isoformat()

            if not merge:
                self._context.clear()
                self._namespaces.clear()

            # 导入全局上下文
            if "global" in state:
                if merge:
                    self._context.update(state["global"])
                else:
                    self._context = state["global"].copy()

            # 导入命名空间
            if "namespaces" in state:
                for ns, data in state["namespaces"].items():
                    if ns not in self._namespaces:
                        self._namespaces[ns] = {}
                    if merge:
                        self._namespaces[ns].update(data)
                    else:
                        self._namespaces[ns] = data.copy()

            logger.info(f"Context state imported (merge={merge}) at {timestamp}")

    def __repr__(self) -> str:
        return (
            f"<ContextManager "
            f"global_keys={len(self._context)} "
            f"namespaces={len(self._namespaces)} "
            f"history={len(self._history)}>"
        )
