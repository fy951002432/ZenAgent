"""
FastAPI应用主文件
"""
import os
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from loguru import logger
import sys

from .routes import agents, tasks, products, zentao
from ..core.orchestrator import AgentOrchestrator
from ..api.client import ZenTaoAPIClient
from ..api.client_factory import get_factory
from ..api.exceptions import ZenTaoAPIException


# 配置日志
logger.remove()
logger.add(sys.stdout, format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}")
logger.add("logs/api.log", rotation="500 MB", retention="10 days")


# 全局编排器实例
_orchestrator: AgentOrchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    """获取全局编排器"""
    global _orchestrator
    return _orchestrator


def create_app(zentao_client: ZenTaoAPIClient, agents_dict: dict) -> FastAPI:
    """
    创建FastAPI应用

    Args:
        zentao_client: 禅道API客户端
        agents_dict: Agent字典

    Returns:
        FastAPI应用实例
    """
    global _orchestrator

    # 初始化客户端工厂，设置默认base_url
    factory = get_factory()
    factory.set_default_base_url(zentao_client.base_url)

    # 创建编排器
    _orchestrator = AgentOrchestrator(agents=agents_dict)

    # 设置路由的编排器
    agents.set_orchestrator(_orchestrator)
    tasks.set_orchestrator(_orchestrator)
    products.set_orchestrator(_orchestrator)

    # 创建FastAPI应用
    app = FastAPI(
        title="OpenClaw + 禅道集成系统",
        description="通过Agent管理禅道项目、任务、产品等的API服务。支持动态传入账号密码进行认证。",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(agents.router)
    app.include_router(tasks.router)
    app.include_router(products.router)
    app.include_router(zentao.router)  # 新增：直接禅道API路由

    # 异常处理器
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """HTTP异常处理"""
        return JSONResponse(
            status_code=exc.status_code,
            content={"success": False, "error": exc.detail},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """请求验证异常处理"""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"success": False, "error": "Validation failed", "details": exc.errors()},
        )

    @app.exception_handler(ZenTaoAPIException)
    async def zentao_exception_handler(request: Request, exc: ZenTaoAPIException):
        """禅道API异常处理"""
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "error": str(exc)},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """通用异常处理"""
        logger.error(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "error": "Internal server error"},
        )

    # 根路径
    @app.get("/")
    async def root():
        """根路径"""
        return {
            "name": "OpenClaw + 禅道集成系统",
            "version": "1.0.0",
            "status": "running",
            "docs": "/docs",
            "auth_modes": [
                "default: 使用环境变量中的默认账号",
                "dynamic: 在请求中传入auth字段指定账号密码",
            ],
        }

    # 健康检查
    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {
            "status": "healthy",
            "version": "1.0.0",
            "agents_count": len(_orchestrator.agents),
            "auth_mode": "dynamic",
            "note": "Use auth field in API requests to authenticate with ZenTao",
        }

    # 启动事件
    @app.on_event("startup")
    async def startup_event():
        """应用启动事件"""
        logger.info("Starting OpenClaw + 禅道集成系统 API")
        logger.info(f"Registered agents: {list(_orchestrator.agents.keys())}")
        # 注意：不再启动时强制认证，认证将在API调用时按需进行
        logger.info("Dynamic authentication enabled - pass auth in API requests")

    # 关闭事件
    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭事件"""
        logger.info("Shutting down OpenClaw + 禅道集成系统 API")
        _orchestrator.shutdown()
        # 关闭所有Agent各自的客户端
        closed_clients = set()
        for agent in _orchestrator.agents.values():
            client = agent.api_client
            client_id = id(client)
            if client_id not in closed_clients:
                client.close()
                closed_clients.add(client_id)
        # 关闭默认客户端（如果不在Agent客户端中）
        if id(zentao_client) not in closed_clients:
            zentao_client.close()

    return app
