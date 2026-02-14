"""
禅道API客户端工厂

支持动态创建客户端实例，根据传入的账号密码创建对应的API客户端
"""
from typing import Optional, Dict
from threading import Lock
from loguru import logger

from .client import ZenTaoAPIClient
from .auth import load_credentials_from_env


class ZenTaoClientFactory:
    """
    禅道API客户端工厂

    特性:
    - 支持动态凭据创建客户端
    - 客户端缓存池，避免重复创建
    - 线程安全
    """

    _instance = None
    _lock = Lock()

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """初始化工厂"""
        if self._initialized:
            return
        self._initialized = True
        self._client_pool: Dict[str, ZenTaoAPIClient] = {}
        self._pool_lock = Lock()
        self._default_base_url: Optional[str] = None
        logger.info("ZenTaoClientFactory initialized")

    def set_default_base_url(self, base_url: str) -> None:
        """设置默认的禅道服务器URL"""
        self._default_base_url = base_url.rstrip("/")

    def _get_cache_key(self, account: str, base_url: str) -> str:
        """生成缓存键"""
        return f"{base_url}:{account}"

    def get_client(
        self,
        account: Optional[str] = None,
        password: Optional[str] = None,
        base_url: Optional[str] = None,
        use_cache: bool = True,
    ) -> ZenTaoAPIClient:
        """
        获取API客户端

        Args:
            account: 禅道账号，不传则使用环境变量中的默认账号
            password: 禅道密码，不传则使用环境变量中的默认密码
            base_url: 禅道服务器URL，不传则使用工厂默认URL
            use_cache: 是否使用缓存池中的客户端

        Returns:
            ZenTaoAPIClient实例
        """
        # 确定base_url
        url = (base_url or self._default_base_url)
        if not url:
            raise ValueError("base_url must be provided or set as default")

        # 如果没有提供凭据，从环境变量加载
        if not account or not password:
            account, password = load_credentials_from_env()

        if not account or not password:
            raise ValueError("Account and password must be provided either as parameters or in environment variables")

        cache_key = self._get_cache_key(account, url)

        # 检查缓存
        if use_cache:
            with self._pool_lock:
                if cache_key in self._client_pool:
                    cached_client = self._client_pool[cache_key]
                    # 检查缓存的客户端是否仍然有效
                    if cached_client.token_manager.is_valid():
                        logger.debug(f"Using cached client for {account}")
                        return cached_client

        # 创建新客户端
        logger.info(f"Creating new client for {account}")
        client = ZenTaoAPIClient(
            base_url=url,
            account=account,
            password=password,
        )

        # 缓存客户端
        if use_cache:
            with self._pool_lock:
                self._client_pool[cache_key] = client

        return client

    def clear_cache(self, account: Optional[str] = None) -> None:
        """
        清除客户端缓存

        Args:
            account: 指定账号清除，不传则清除所有
        """
        with self._pool_lock:
            if account:
                # 清除指定账号的缓存
                keys_to_remove = [k for k in self._client_pool.keys() if k.endswith(f":{account}")]
                for key in keys_to_remove:
                    del self._client_pool[key]
                    logger.info(f"Cleared cached client for {account}")
            else:
                # 清除所有缓存
                self._client_pool.clear()
                logger.info("Cleared all cached clients")

    def get_cached_accounts(self) -> list:
        """获取当前缓存的所有账号"""
        with self._pool_lock:
            return [k.split(":")[-1] for k in self._client_pool.keys()]

    def get_client_from_token(
        self,
        token: str,
        base_url: Optional[str] = None,
    ) -> ZenTaoAPIClient:
        """
        使用Token获取API客户端

        Args:
            token: 禅道API Token（通过 /auth/login 获取）
            base_url: 禅道服务器URL，不传则使用工厂默认URL

        Returns:
            ZenTaoAPIClient实例
        """
        # 确定base_url
        url = (base_url or self._default_base_url)
        if not url:
            raise ValueError("base_url must be provided or set as default")

        if not token:
            raise ValueError("Token must be provided")

        logger.info(f"Creating client from token")
        client = ZenTaoAPIClient(
            base_url=url,
            token=token,
        )

        return client


# 全局工厂实例
_factory: Optional[ZenTaoClientFactory] = None


def get_factory() -> ZenTaoClientFactory:
    """获取全局工厂实例"""
    global _factory
    if _factory is None:
        _factory = ZenTaoClientFactory()
    return _factory


def get_client(
    account: Optional[str] = None,
    password: Optional[str] = None,
    base_url: Optional[str] = None,
) -> ZenTaoAPIClient:
    """
    便捷函数：获取API客户端

    Args:
        account: 禅道账号
        password: 禅道密码
        base_url: 禅道服务器URL

    Returns:
        ZenTaoAPIClient实例
    """
    return get_factory().get_client(account, password, base_url)
