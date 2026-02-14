"""
产品相关路由
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List
from loguru import logger

from ..schemas import (
    ProductCreateRequest,
    ProductResponse,
)
from ...core.orchestrator import AgentOrchestrator


# 路由器
router = APIRouter(prefix="/api/v1/products", tags=["products"])

# 全局编排器实例
_orchestrator: AgentOrchestrator = None


def get_orchestrator() -> AgentOrchestrator:
    """获取编排器依赖注入"""
    global _orchestrator
    if _orchestrator is None:
        raise HTTPException(status_code=500, detail="Orchestrator not initialized")
    return _orchestrator


def set_orchestrator(orchestrator: AgentOrchestrator) -> None:
    """设置编排器实例"""
    global _orchestrator
    _orchestrator = orchestrator


@router.post("", response_model=ProductResponse)
async def create_product(
    request: ProductCreateRequest,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    创建产品

    通过产品经理Agent创建产品
    """
    agent = orchestrator.get_agent("product_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Product manager agent not found")

    task_request = {
        "action": "create_product",
        "params": request.model_dump(),
        "agents": ["product_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    product_data = result.get("results", {}).get("product_manager", {}).get("data", {})
    return ProductResponse(**product_data)


@router.get("")
async def get_products(
    page: int = 1,
    limit: int = 20,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取产品列表

    - **page**: 页码
    - **limit**: 每页数量
    """
    agent = orchestrator.get_agent("product_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Product manager agent not found")

    task_request = {
        "action": "get_products",
        "params": {"page": page, "limit": limit},
        "agents": ["product_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    return result.get("results", {}).get("product_manager", {})


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    orchestrator: AgentOrchestrator = Depends(get_orchestrator)
):
    """
    获取产品详情
    """
    agent = orchestrator.get_agent("product_manager")
    if not agent:
        raise HTTPException(status_code=404, detail="Product manager agent not found")

    task_request = {
        "action": "get_product",
        "params": {"product_id": product_id},
        "agents": ["product_manager"],
        "parallel": False,
    }

    result = orchestrator.process(task_request)

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    product_data = result.get("results", {}).get("product_manager", {}).get("data", {})
    return ProductResponse(**product_data)
