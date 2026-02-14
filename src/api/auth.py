"""
禅道API认证模块
处理Token获取、刷新和验证

v2.0更新:
- 登录端点改为 /users/login
- Token通过header传递
- 增强Token失效检测和自动重新获取流程
"""
import os
from typing import Optional
from datetime import datetime, timedelta
from loguru import logger

from .exceptions import AuthenticationError, TokenExpiredError


class TokenManager:
    """
    Token管理器

    负责管理禅道API的Token生命周期
    支持两种模式：
    1. 账号密码模式：传入account和password，自动获取token
    2. Token模式：直接传入token，跳过认证步骤

    Token失效处理流程：
    1. 请求返回401时，清除当前Token
    2. 使用账号密码自动重新获取Token
    3. 使用新Token重试原请求
    """

    def __init__(
        self,
        account: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None
    ):
        self.account = account or ""
        self.password = password or ""
        self._token: Optional[str] = token
        self._token_expires_at: Optional[datetime] = None
        # Token有效期默认2小时
        self._token_lifetime = timedelta(hours=2)
        # 连续认证失败计数，防止无限重试
        self._auth_fail_count = 0
        self._max_auth_retries = 3

        if token:
            self._token_expires_at = datetime.now() + self._token_lifetime
            logger.info("TokenManager initialized with existing token")

    @property
    def token(self) -> str:
        """获取当前有效的Token"""
        if self._is_token_expired():
            raise TokenExpiredError("Token expired or not initialized")
        return self._token

    def set_token(self, token: str, lifetime: Optional[timedelta] = None) -> None:
        """设置Token"""
        self._token = token
        self._token_expires_at = datetime.now() + (lifetime or self._token_lifetime)
        self._auth_fail_count = 0  # 重置失败计数
        logger.info(f"Token set for account {self.account}, expires at {self._token_expires_at}")

    def update_token(self, token: str) -> None:
        """更新Token（刷新时使用）"""
        self._token = token
        self._token_expires_at = datetime.now() + self._token_lifetime
        self._auth_fail_count = 0
        logger.info(f"Token updated for account {self.account}")

    def clear_token(self) -> None:
        """清除Token"""
        self._token = None
        self._token_expires_at = None
        logger.info(f"Token cleared for account {self.account}")

    def on_auth_failure(self) -> bool:
        """
        记录认证失败，返回是否可以继续重试

        Returns:
            True 如果还可以重试，False 如果已达到最大重试次数
        """
        self._auth_fail_count += 1
        can_retry = self._auth_fail_count < self._max_auth_retries
        if not can_retry:
            logger.error(f"Max auth retries ({self._max_auth_retries}) reached for account {self.account}")
        return can_retry

    def can_re_authenticate(self) -> bool:
        """检查是否有凭据可以重新认证"""
        return bool(self.account and self.password)

    def _is_token_expired(self) -> bool:
        """检查Token是否过期"""
        if self._token is None:
            return True
        if self._token_expires_at is None:
            return True
        # 提前5分钟认为Token过期
        return datetime.now() >= self._token_expires_at - timedelta(minutes=5)

    def is_valid(self) -> bool:
        """检查Token是否有效"""
        return not self._is_token_expired()

    def get_credentials(self) -> tuple[str, str]:
        """获取认证凭据"""
        return self.account, self.password


def load_credentials_from_env() -> tuple[str, str]:
    """从环境变量加载认证凭据"""
    account = os.getenv("ZENTAO_ACCOUNT")
    password = os.getenv("ZENTAO_PASSWORD")

    if not account or not password:
        raise AuthenticationError(
            "ZENTAO_ACCOUNT and ZENTAO_PASSWORD environment variables must be set"
        )

    return account, password
