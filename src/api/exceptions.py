"""
禅道API异常定义
"""
from typing import Optional


class ZenTaoAPIException(Exception):
    """禅道API基础异常"""

    def __init__(self, message: str, error_code: Optional[int] = None, response_data: Optional[dict] = None):
        self.message = message
        self.error_code = error_code
        self.response_data = response_data
        super().__init__(self.message)

    def __str__(self):
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message


class AuthenticationError(ZenTaoAPIException):
    """认证失败异常"""

    def __init__(self, message: str = "Authentication failed: invalid credentials or token"):
        super().__init__(message, error_code=401)


class TokenExpiredError(AuthenticationError):
    """Token过期异常"""

    def __init__(self, message: str = "Token has expired, please re-authenticate"):
        super().__init__(message)


class ResourceNotFoundError(ZenTaoAPIException):
    """资源不存在异常"""

    def __init__(self, resource: str, resource_id: Optional[int] = None):
        message = f"Resource '{resource}'"
        if resource_id:
            message += f" with id '{resource_id}'"
        message += " not found"
        super().__init__(message, error_code=404)


class ValidationError(ZenTaoAPIException):
    """数据验证失败异常"""

    def __init__(self, message: str, field_errors: Optional[dict] = None):
        self.field_errors = field_errors or {}
        super().__init__(message, error_code=422)


class PermissionDeniedError(ZenTaoAPIException):
    """权限不足异常"""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(message, error_code=403)


class RateLimitError(ZenTaoAPIException):
    """请求频率限制异常"""

    def __init__(self, message: str = "Rate limit exceeded", retry_after: Optional[int] = None):
        self.retry_after = retry_after
        super().__init__(message, error_code=429)


class ServerError(ZenTaoAPIException):
    """服务器错误异常"""

    def __init__(self, message: str = "Internal server error"):
        super().__init__(message, error_code=500)


class NetworkError(ZenTaoAPIException):
    """网络错误异常"""

    def __init__(self, message: str = "Network error occurred"):
        super().__init__(message)
