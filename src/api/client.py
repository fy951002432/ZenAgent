"""
禅道RESTful API客户端

封装禅道RESTful API v2的所有操作
"""
import os
from typing import Any, Optional, Dict, List
from datetime import datetime
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from loguru import logger

from .auth import TokenManager, load_credentials_from_env
from .exceptions import (
    ZenTaoAPIException,
    AuthenticationError,
    TokenExpiredError,
    ResourceNotFoundError,
    ValidationError,
    PermissionDeniedError,
    ServerError,
    NetworkError,
)


class ZenTaoAPIClient:
    """
    禅道RESTful API v2客户端

    特性:
    - 自动Token获取与刷新
    - Token失效自动重新认证
    - 请求重试机制
    - 统一错误处理
    - 请求日志记录
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        account: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None,
        timeout: int = 30,
    ):
        # 从环境变量或参数获取配置
        self.base_url = (base_url or os.getenv("ZENTAO_SERVER_URL", "")).rstrip("/")
        if not self.base_url:
            raise ValueError("base_url must be provided or ZENTAO_SERVER_URL must be set")

        if not token:
            if not account or not password:
                account, password = load_credentials_from_env()

        self.timeout = timeout
        self.token_manager = TokenManager(account, password, token)

        # 创建session，保持连接池
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        })

        logger.info(f"ZenTaoAPIClient v2 initialized for {self.base_url}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, NetworkError)),
    )
    def request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        retry_auth: bool = True,
    ) -> Dict[str, Any]:
        """
        发送HTTP请求到禅道API v2

        Args:
            method: HTTP方法 (GET, POST, PUT, DELETE)
            endpoint: API端点 (如 /products, /projects)
            data: 请求体数据
            params: URL查询参数
            retry_auth: 认证失败时是否重试（自动重新获取token）
        """
        url = f"{self.base_url}/api.php/v2{endpoint}"

        # 添加Token到Header（除非是登录请求）
        if endpoint != "/users/login" and self.token_manager.is_valid():
            self.session.headers['Token'] = self.token_manager.token

        try:
            logger.debug(f"Request: {method} {url}")
            response = self.session.request(
                method,
                url,
                json=data,
                params=params,
                timeout=self.timeout,
            )

            # 处理401：Token失效自动重新认证
            if response.status_code == 401 and retry_auth:
                logger.warning("Token expired or invalid, attempting re-authentication...")
                self.token_manager.clear_token()
                try:
                    self.authenticate()
                    # 重新设置header
                    self.session.headers['Token'] = self.token_manager.token
                    # 重试请求
                    response = self.session.request(
                        method, url, json=data, params=params, timeout=self.timeout,
                    )
                except AuthenticationError:
                    raise AuthenticationError("Token expired and re-authentication failed")

            return self._handle_response(response)

        except requests.exceptions.Timeout as e:
            logger.error(f"Request timeout: {url}")
            raise NetworkError(f"Request timeout: {str(e)}")
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {url}")
            raise NetworkError(f"Connection error: {str(e)}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {url}, error: {str(e)}")
            raise NetworkError(f"Request failed: {str(e)}")

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """处理API响应"""
        if response.status_code == 401:
            self.token_manager.clear_token()
            raise AuthenticationError("Authentication failed, token may be expired")
        elif response.status_code == 403:
            raise PermissionDeniedError()
        elif response.status_code == 404:
            raise ResourceNotFoundError(response.url)
        elif response.status_code == 400:
            # v1 返回400表示参数验证失败
            try:
                data = response.json()
                error_msg = data.get("error", str(data))
                if isinstance(error_msg, dict):
                    # 格式如 {"field": ["error message"]}
                    msgs = []
                    for field, errs in error_msg.items():
                        if isinstance(errs, list):
                            msgs.extend(errs)
                        else:
                            msgs.append(str(errs))
                    error_msg = "; ".join(msgs)
                raise ZenTaoAPIException(f"参数验证失败: {error_msg}")
            except (ValueError, KeyError):
                raise ZenTaoAPIException(f"请求失败: {response.text[:200]}")
        elif response.status_code == 422:
            raise ValidationError("Validation failed", response.json() if response.content else {})
        elif response.status_code >= 500:
            raise ServerError(f"Server error: {response.status_code}")

        try:
            data = response.json()
        except ValueError as e:
            raw_content = response.text[:500] if response.text else "(empty)"
            logger.error(f"Invalid JSON response from {response.url}: {raw_content}")
            raise ZenTaoAPIException(f"Invalid JSON response: {str(e)}. Raw response: {raw_content}")

        # 检查业务逻辑错误
        if isinstance(data, dict) and "error" in data:
            error = data["error"]
            if error == "not found":
                raise ResourceNotFoundError(endpoint=response.url)
            if isinstance(error, str) and error:
                raise ZenTaoAPIException(error)

        logger.debug(f"Response: {response.status_code}")
        return data

    def authenticate(self) -> str:
        """
        获取Token（v2使用 /users/login 端点）

        Returns:
            Token字符串
        """
        account, password = self.token_manager.get_credentials()

        try:
            response = self.request(
                "POST",
                "/users/login",
                data={"account": account, "password": password},
                retry_auth=False,
            )

            token = response.get("token")
            if not token:
                raise AuthenticationError("No token in response")

            self.token_manager.set_token(token)
            logger.info(f"Successfully authenticated as {account}")
            return token

        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            raise AuthenticationError(f"Authentication failed: {str(e)}")

    def ensure_authenticated(self) -> None:
        """确保已认证，如果未认证或Token过期则自动认证"""
        if not self.token_manager.is_valid():
            self.authenticate()

    # ========== 产品管理 ==========

    def get_products(self, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取产品列表"""
        self.ensure_authenticated()
        return self.request("GET", "/products", params={"page": page, "limit": limit})

    def create_product(self, name: str, **kwargs) -> Dict[str, Any]:
        """创建产品"""
        self.ensure_authenticated()
        data = {"name": name, **kwargs}
        return self.request("POST", "/products", data=data)

    def get_product(self, product_id: int) -> Dict[str, Any]:
        """获取产品详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/products/{product_id}")

    def update_product(self, product_id: int, **kwargs) -> Dict[str, Any]:
        """更新产品"""
        self.ensure_authenticated()
        return self.request("PUT", f"/products/{product_id}", data=kwargs)

    def delete_product(self, product_id: int) -> Dict[str, Any]:
        """删除产品"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/products/{product_id}")

    # ========== 项目管理 ==========

    def get_projects(self, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取项目列表"""
        self.ensure_authenticated()
        return self.request("GET", "/projects", params={"page": page, "limit": limit})

    def create_project(self, name: str, model: str = "scrum", **kwargs) -> Dict[str, Any]:
        """创建项目（v2要求begin和end为必填）"""
        self.ensure_authenticated()
        data = {"name": name, "model": model, **kwargs}
        return self.request("POST", "/projects", data=data)

    def get_project(self, project_id: int) -> Dict[str, Any]:
        """获取项目详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/projects/{project_id}")

    def update_project(self, project_id: int, **kwargs) -> Dict[str, Any]:
        """更新项目"""
        self.ensure_authenticated()
        return self.request("PUT", f"/projects/{project_id}", data=kwargs)

    def delete_project(self, project_id: int) -> Dict[str, Any]:
        """删除项目"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/projects/{project_id}")

    # ========== 执行/迭代管理 ==========

    def get_executions(self, project_id: int = None, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取执行列表（可按项目筛选）"""
        self.ensure_authenticated()
        if project_id:
            return self.request("GET", f"/projects/{project_id}/executions",
                              params={"page": page, "limit": limit})
        return self.request("GET", "/executions", params={"page": page, "limit": limit})

    def create_execution(self, project: int, name: str, **kwargs) -> Dict[str, Any]:
        """创建执行/迭代（v2使用 /executions 端点，project在body中）"""
        self.ensure_authenticated()
        data = {"project": project, "name": name, **kwargs}
        return self.request("POST", "/executions", data=data)

    def get_execution(self, execution_id: int) -> Dict[str, Any]:
        """获取执行详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/executions/{execution_id}")

    def update_execution(self, execution_id: int, **kwargs) -> Dict[str, Any]:
        """更新执行"""
        self.ensure_authenticated()
        return self.request("PUT", f"/executions/{execution_id}", data=kwargs)

    def delete_execution(self, execution_id: int) -> Dict[str, Any]:
        """删除执行"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/executions/{execution_id}")

    # ========== 任务管理 ==========

    def get_tasks(self, execution_id: int, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取执行的任务列表"""
        self.ensure_authenticated()
        return self.request("GET", f"/executions/{execution_id}/tasks",
                          params={"page": page, "limit": limit})

    def create_task(self, executionID: int, name: str, **kwargs) -> Dict[str, Any]:
        """创建任务（v2使用executionID字段）"""
        self.ensure_authenticated()
        data = {"executionID": executionID, "name": name, **kwargs}
        return self.request("POST", "/tasks", data=data)

    def get_task(self, task_id: int) -> Dict[str, Any]:
        """获取任务详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/tasks/{task_id}")

    def update_task(self, task_id: int, **kwargs) -> Dict[str, Any]:
        """更新任务"""
        self.ensure_authenticated()
        return self.request("PUT", f"/tasks/{task_id}", data=kwargs)

    def start_task(self, task_id: int, **kwargs) -> Dict[str, Any]:
        """启动任务（v2使用PUT方法）"""
        self.ensure_authenticated()
        if "realStarted" not in kwargs:
            kwargs["realStarted"] = datetime.now().strftime("%Y-%m-%d")
        return self.request("PUT", f"/tasks/{task_id}/start", data=kwargs)

    def finish_task(self, task_id: int, **kwargs) -> Dict[str, Any]:
        """完成任务（v2使用PUT方法）"""
        self.ensure_authenticated()
        now = datetime.now().strftime("%Y-%m-%d")
        if "currentConsumed" not in kwargs:
            kwargs["currentConsumed"] = kwargs.get("consumed", 0)
        if "realStarted" not in kwargs:
            kwargs["realStarted"] = now
        if "finishedDate" not in kwargs:
            kwargs["finishedDate"] = now
        return self.request("PUT", f"/tasks/{task_id}/finish", data=kwargs)

    def close_task(self, task_id: int, **kwargs) -> Dict[str, Any]:
        """关闭任务"""
        self.ensure_authenticated()
        return self.request("PUT", f"/tasks/{task_id}/close", data=kwargs)

    def activate_task(self, task_id: int, **kwargs) -> Dict[str, Any]:
        """激活任务"""
        self.ensure_authenticated()
        return self.request("PUT", f"/tasks/{task_id}/activate", data=kwargs)

    def delete_task(self, task_id: int) -> Dict[str, Any]:
        """删除任务"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/tasks/{task_id}")

    # ========== 需求管理 ==========

    def get_stories(self, product_id: int, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取产品需求列表"""
        self.ensure_authenticated()
        return self.request("GET", f"/products/{product_id}/stories",
                          params={"page": page, "limit": limit})

    def create_story(self, productID: int, title: str, **kwargs) -> Dict[str, Any]:
        """创建需求（v2使用productID字段）"""
        self.ensure_authenticated()
        data = {"productID": productID, "title": title, **kwargs}
        return self.request("POST", "/stories", data=data)

    def get_story(self, story_id: int) -> Dict[str, Any]:
        """获取需求详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/stories/{story_id}")

    def update_story(self, story_id: int, **kwargs) -> Dict[str, Any]:
        """更新需求"""
        self.ensure_authenticated()
        return self.request("PUT", f"/stories/{story_id}", data=kwargs)

    def close_story(self, story_id: int, **kwargs) -> Dict[str, Any]:
        """关闭需求"""
        self.ensure_authenticated()
        return self.request("PUT", f"/stories/{story_id}/close", data=kwargs)

    def activate_story(self, story_id: int, **kwargs) -> Dict[str, Any]:
        """激活需求"""
        self.ensure_authenticated()
        return self.request("PUT", f"/stories/{story_id}/activate", data=kwargs)

    def delete_story(self, story_id: int) -> Dict[str, Any]:
        """删除需求"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/stories/{story_id}")

    # ========== Bug管理 ==========

    def get_bugs(self, product_id: int, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取产品Bug列表"""
        self.ensure_authenticated()
        return self.request("GET", f"/products/{product_id}/bugs",
                          params={"page": page, "limit": limit})

    def create_bug(self, productID: int, title: str, **kwargs) -> Dict[str, Any]:
        """创建Bug（v2使用productID字段，openedBuild为数组）"""
        self.ensure_authenticated()
        if "openedBuild" not in kwargs:
            kwargs["openedBuild"] = ["trunk"]
        elif isinstance(kwargs["openedBuild"], str):
            kwargs["openedBuild"] = [kwargs["openedBuild"]]
        data = {"productID": productID, "title": title, **kwargs}
        return self.request("POST", "/bugs", data=data)

    def get_bug(self, bug_id: int) -> Dict[str, Any]:
        """获取Bug详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/bugs/{bug_id}")

    def update_bug(self, bug_id: int, **kwargs) -> Dict[str, Any]:
        """更新Bug"""
        self.ensure_authenticated()
        return self.request("PUT", f"/bugs/{bug_id}", data=kwargs)

    def resolve_bug(self, bug_id: int, resolution: str, **kwargs) -> Dict[str, Any]:
        """解决Bug（v2使用PUT方法）"""
        self.ensure_authenticated()
        data = {"resolution": resolution, **kwargs}
        return self.request("PUT", f"/bugs/{bug_id}/resolve", data=data)

    def close_bug(self, bug_id: int, **kwargs) -> Dict[str, Any]:
        """关闭Bug"""
        self.ensure_authenticated()
        return self.request("PUT", f"/bugs/{bug_id}/close", data=kwargs)

    def activate_bug(self, bug_id: int, **kwargs) -> Dict[str, Any]:
        """激活Bug"""
        self.ensure_authenticated()
        return self.request("PUT", f"/bugs/{bug_id}/activate", data=kwargs)

    def delete_bug(self, bug_id: int) -> Dict[str, Any]:
        """删除Bug"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/bugs/{bug_id}")

    # ========== 产品计划管理 ==========

    def get_plans(self, product_id: int, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """获取产品计划列表"""
        self.ensure_authenticated()
        return self.request("GET", f"/products/{product_id}/productplans",
                          params={"page": page, "limit": limit})

    def create_plan(self, productID: int, title: str, **kwargs) -> Dict[str, Any]:
        """创建产品计划（v2使用productID字段）"""
        self.ensure_authenticated()
        data = {"productID": productID, "title": title, **kwargs}
        return self.request("POST", "/productplans", data=data)

    def get_plan(self, plan_id: int) -> Dict[str, Any]:
        """获取产品计划详情"""
        self.ensure_authenticated()
        return self.request("GET", f"/productplans/{plan_id}")

    def update_plan(self, plan_id: int, **kwargs) -> Dict[str, Any]:
        """更新产品计划"""
        self.ensure_authenticated()
        return self.request("PUT", f"/productplans/{plan_id}", data=kwargs)

    def delete_plan(self, plan_id: int) -> Dict[str, Any]:
        """删除产品计划"""
        self.ensure_authenticated()
        return self.request("DELETE", f"/productplans/{plan_id}")

    def close(self) -> None:
        """关闭客户端，释放资源"""
        self.session.close()
        logger.info("ZenTaoAPIClient closed")
