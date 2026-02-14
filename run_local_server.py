#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地开发服务器启动脚本
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
from loguru import logger
import yaml
import uvicorn

from src.api.client import ZenTaoAPIClient
from src.api.client_factory import get_factory
from src.web.app import create_app
from src.agents.project_manager import ProjectManagerAgent
from src.agents.product_manager import ProductManagerAgent
from src.agents.frontend_engineer import FrontendEngineerAgent
from src.agents.backend_engineer import BackendEngineerAgent
from src.agents.ui_designer import UIDesignerAgent
from src.agents.test_engineer import TestEngineerAgent

# 加载环境变量
load_dotenv()

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}:{function}:{line}</cyan> - <level>{message}</level>",
)


def load_config(config_path: str = "config/settings.yaml") -> dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config or {}
    except FileNotFoundError:
        return {}


def create_zentao_client(config: dict) -> ZenTaoAPIClient:
    """创建禅道API客户端"""
    server_url = os.getenv("ZENTAO_SERVER_URL") or config.get("zentao", {}).get("server_url", "http://localhost:8080")
    account = os.getenv("ZENTAO_ACCOUNT")
    password = os.getenv("ZENTAO_PASSWORD")
    timeout = config.get("zentao", {}).get("timeout", 30)

    return ZenTaoAPIClient(
        base_url=server_url,
        account=account,
        password=password,
        timeout=timeout,
    )


def create_agents(config: dict, server_url: str) -> dict:
    """创建所有Agent实例，每个Agent使用各自的禅道账号"""
    agent_credentials = config.get("agents", {}).get("credentials", {})
    factory = get_factory()
    factory.set_default_base_url(server_url)

    # Agent类映射
    agent_classes = {
        "project_manager": ProjectManagerAgent,
        "product_manager": ProductManagerAgent,
        "frontend_engineer": FrontendEngineerAgent,
        "backend_engineer": BackendEngineerAgent,
        "ui_designer": UIDesignerAgent,
        "test_engineer": TestEngineerAgent,
    }

    agents = {}
    for role, agent_cls in agent_classes.items():
        creds = agent_credentials.get(role, {})
        account = creds.get("account")
        password = creds.get("password")
        if account and password:
            client = factory.get_client(account=account, password=password)
            logger.info(f"Agent '{role}' using account: {account}")
        else:
            # 回退到默认环境变量账号
            client = factory.get_client()
            logger.warning(f"Agent '{role}' no credentials configured, using default account")
        agents[role] = agent_cls(client)

    return agents


# 创建全局app实例
config = load_config()
zentao_client = create_zentao_client(config)
agents = create_agents(config, zentao_client.base_url)
app = create_app(zentao_client, agents)


if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 8001))
    logger.info(f"Starting local server on port {port}")
    uvicorn.run(app, host="127.0.0.1", port=port)
