"""
Celery应用配置

配置Celery异步任务系统
"""
import os
from celery import Celery
from loguru import logger


# 获取Redis配置
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# 创建Celery应用
celery_app = Celery(
    "zentao_integration",
    broker=redis_url,
    backend=redis_url,
    include=[
        "src.tasks.agent_tasks",
    ]
)

# Celery配置
celery_app.conf.update(
    # 任务序列化
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,

    # 任务执行配置
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟超时
    task_soft_time_limit=25 * 60,  # 25分钟软超时
    worker_prefetch_multiplier=1,

    # 结果配置
    result_expires=3600,  # 结果保存1小时

    # 任务路由
    task_routes={
        "src.tasks.agent_tasks.execute_agent_task": {"queue": "agents"},
        "src.tasks.agent_tasks.execute_parallel_agents": {"queue": "parallel"},
    },

    # Worker配置
    worker_max_tasks_per_child=100,
)

logger.info(f"Celery app initialized with broker: {redis_url}")


# 健康检查任务
@celery_app.task(bind=True)
def health_check(self):
    """健康检查任务"""
    return {"status": "healthy", "worker_id": self.request.id}


if __name__ == "__main__":
    celery_app.start()
