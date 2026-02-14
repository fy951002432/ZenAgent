"""
OpenClaw + 禅道集成系统主程序入口

提供API服务和Agent管理功能
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn
from dotenv import load_dotenv
from loguru import logger
import yaml

from src.api.client import ZenTaoAPIClient
from src.web.app import create_app
from src.agents.project_manager import ProjectManagerAgent
from src.agents.product_manager import ProductManagerAgent
from src.agents.frontend_engineer import FrontendEngineerAgent
from src.agents.backend_engineer import BackendEngineerAgent
from src.agents.ui_designer import UIDesignerAgent
from src.agents.test_engineer import TestEngineerAgent
from src.tasks.agent_tasks import set_orchestrator

# 加载环境变量
load_dotenv()

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}:{function}:{line}</cyan> - <level>{message}</level>",
)
logger.add(
    "logs/app.log",
    rotation="500 MB",
    retention="10 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
)


def load_config(config_path: str = "config/settings.yaml") -> dict:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
    except FileNotFoundError:
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {}
    except yaml.YAMLError as e:
        logger.error(f"Failed to parse config file: {e}")
        return {}


def create_zentao_client(config: dict) -> ZenTaoAPIClient:
    """
    创建禅道API客户端

    Args:
        config: 配置字典

    Returns:
        禅道API客户端实例
    """
    # 优先使用环境变量
    server_url = os.getenv("ZENTAO_SERVER_URL") or config.get("zentao", {}).get("server_url")
    account = os.getenv("ZENTAO_ACCOUNT")
    password = os.getenv("ZENTAO_PASSWORD")
    timeout = config.get("zentao", {}).get("timeout", 30)

    if not server_url:
        # 使用默认值，允许启动
        server_url = "http://localhost:8080"
        logger.warning(f"ZENTAO_SERVER_URL not set, using default: {server_url}")

    client = ZenTaoAPIClient(
        base_url=server_url,
        account=account,
        password=password,
        timeout=timeout,
    )

    logger.info(f"ZenTao API client created for {server_url}")
    return client


def create_agents(api_client: ZenTaoAPIClient) -> dict:
    """
    创建所有Agent实例

    Args:
        api_client: 禅道API客户端

    Returns:
        Agent字典 {agent_name: agent_instance}
    """
    agents = {
        "project_manager": ProjectManagerAgent(api_client),
        "product_manager": ProductManagerAgent(api_client),
        "frontend_engineer": FrontendEngineerAgent(api_client),
        "backend_engineer": BackendEngineerAgent(api_client),
        "ui_designer": UIDesignerAgent(api_client),
        "test_engineer": TestEngineerAgent(api_client),
    }

    logger.info(f"Created {len(agents)} agents: {list(agents.keys())}")
    return agents


# 全局变量，用于uvicorn加载
app = None


def main():
    """主函数"""
    global app

    logger.info("Starting OpenClaw + 禅道集成系统")

    # 加载配置
    config = load_config()

    # 创建禅道API客户端（不强制认证）
    zentao_client = create_zentao_client(config)

    # 注意：不再启动时强制认证
    # 认证将在API调用时按需进行（支持动态认证）
    logger.info("ZenTao client initialized. Authentication will be performed on API calls.")

    # 创建所有Agent
    agents = create_agents(zentao_client)

    # 创建FastAPI应用
    app = create_app(zentao_client, agents)

    # 设置Celery任务的编排器引用
    from src.core.orchestrator import AgentOrchestrator
    orchestrator = AgentOrchestrator(agents=agents)
    set_orchestrator(orchestrator)

    # 获取API服务配置
    api_config = config.get("api", {})
    host = os.getenv("API_HOST", api_config.get("host", "0.0.0.0"))
    port = int(os.getenv("API_PORT", api_config.get("port", 8000)))
    reload = api_config.get("reload", False)

    logger.info(f"Starting API server on {host}:{port}")
    logger.info(f"API documentation available at http://{host}:{port}/docs")
    logger.info("支持动态认证：在API请求中传入 auth 字段指定账号密码")

    # 启动服务
    uvicorn.run(
        "src.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
