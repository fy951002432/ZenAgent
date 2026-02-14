#!/usr/bin/env python3
"""Agent接口全面测试脚本"""
import requests
import json
import sys
import os
from datetime import datetime, timedelta

# 从环境变量读取配置
BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000/api/v1")
ZENTAO_URL = f"{BASE_URL}/zentao"
AGENT_URL = f"{BASE_URL}/agents"

results = []
created_ids = {}

AGENTS = [
    "project_manager",
    "product_manager",
    "frontend_engineer",
    "backend_engineer",
    "ui_designer",
    "test_engineer",
]

# 每个Agent对应的禅道账号（从环境变量读取）
# 环境变量格式: AGENT_PM_ACCOUNT, AGENT_PM_PASSWORD, AGENT_PM_SUB_ACCOUNT, ...
AGENT_CREDENTIALS = {
    "project_manager":  {"account": os.environ.get("AGENT_PM_ACCOUNT", "pm"),
                         "password": os.environ.get("AGENT_PM_PASSWORD", "")},
    "product_manager":  {"account": os.environ.get("AGENT_PM_SUB_ACCOUNT", "pm_sub"),
                         "password": os.environ.get("AGENT_PM_SUB_PASSWORD", "")},
    "frontend_engineer":{"account": os.environ.get("AGENT_FRONTEND_ACCOUNT", "frontend"),
                         "password": os.environ.get("AGENT_FRONTEND_PASSWORD", "")},
    "backend_engineer": {"account": os.environ.get("AGENT_BACKEND_ACCOUNT", "backend"),
                         "password": os.environ.get("AGENT_BACKEND_PASSWORD", "")},
    "ui_designer":      {"account": os.environ.get("AGENT_DESIGNER_ACCOUNT", "ui_designer"),
                         "password": os.environ.get("AGENT_DESIGNER_PASSWORD", "")},
    "test_engineer":    {"account": os.environ.get("AGENT_QA_ACCOUNT", "qa"),
                         "password": os.environ.get("AGENT_QA_PASSWORD", "")},
}

# 每个Agent的Token
AGENT_TOKENS = {}


def log(name, method, status, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    results.append({"name": name, "ok": ok, "status": status, "detail": detail})
    d = f" | {detail}" if detail else ""
    print(f"  [{tag}] {method:6s} {name:50s} status={status}{d}")


def get_token():
    """获取Token"""
    try:
        r = requests.post(f"{ZENTAO_URL}/auth/login",
                          json={"account": AGENT_CREDENTIALS["project_manager"]["account"],
                                "password": AGENT_CREDENTIALS["project_manager"]["password"]}, timeout=15)
        if r.status_code == 200:
            return r.json().get("token")
    except Exception:
        pass
    return None


def test_agent_auth():
    """测试每个Agent用各自账号登录"""
    print("\n=== 0. Agent各账号认证测试 ===")
    all_ok = True
    for agent, creds in AGENT_CREDENTIALS.items():
        try:
            r = requests.post(f"{ZENTAO_URL}/auth/login", json=creds, timeout=15)
            ok = r.status_code == 200
            if ok:
                token = r.json().get("token")
                AGENT_TOKENS[agent] = token
                log(f"{agent}({creds['account']})登录", "POST", r.status_code, bool(token))
            else:
                log(f"{agent}({creds['account']})登录", "POST", r.status_code, False, r.text[:80])
                all_ok = False
        except Exception as e:
            log(f"{agent}({creds['account']})登录", "POST", 0, False, str(e))
            all_ok = False
    return all_ok


# ========== 1. Agent基础接口测试 ==========

def test_agent_list():
    """测试获取Agent列表"""
    print("\n=== 1. Agent列表接口 ===")
    try:
        r = requests.get(f"{AGENT_URL}", timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        total = data.get("total", 0)
        log("获取Agent列表", "GET", r.status_code, ok, f"共{total}个Agent")
        return ok
    except Exception as e:
        log("获取Agent列表", "GET", 0, False, str(e))
        return False


def test_agent_info():
    """测试获取每个Agent的详情、状态、能力"""
    print("\n=== 2. Agent详情/状态/能力接口 ===")
    for agent in AGENTS:
        # 详情
        try:
            r = requests.get(f"{AGENT_URL}/{agent}", timeout=15)
            log(f"获取{agent}详情", "GET", r.status_code, r.status_code == 200)
        except Exception as e:
            log(f"获取{agent}详情", "GET", 0, False, str(e))

        # 状态
        try:
            r = requests.get(f"{AGENT_URL}/{agent}/status", timeout=15)
            state = r.json().get("state", "") if r.status_code == 200 else ""
            log(f"获取{agent}状态", "GET", r.status_code, r.status_code == 200, f"state={state}")
        except Exception as e:
            log(f"获取{agent}状态", "GET", 0, False, str(e))

        # 能力
        try:
            r = requests.get(f"{AGENT_URL}/{agent}/capabilities", timeout=15)
            caps = r.json().get("capabilities", []) if r.status_code == 200 else []
            log(f"获取{agent}能力列表", "GET", r.status_code, r.status_code == 200, f"{len(caps)}个能力")
        except Exception as e:
            log(f"获取{agent}能力列表", "GET", 0, False, str(e))


def test_agent_history():
    """测试获取Agent执行历史"""
    print("\n=== 3. Agent执行历史接口 ===")
    for agent in AGENTS:
        try:
            r = requests.get(f"{AGENT_URL}/{agent}/history?limit=5", timeout=15)
            count = len(r.json().get("history", [])) if r.status_code == 200 else 0
            log(f"获取{agent}历史", "GET", r.status_code, r.status_code == 200, f"{count}条记录")
        except Exception as e:
            log(f"获取{agent}历史", "GET", 0, False, str(e))


def test_agent_context():
    """测试Agent上下文设置和获取"""
    print("\n=== 4. Agent上下文接口 ===")
    agent = "project_manager"

    # 设置上下文
    try:
        r = requests.post(f"{AGENT_URL}/{agent}/context",
                          json={"key": "test_key", "value": "test_value"}, timeout=15)
        log(f"设置{agent}上下文", "POST", r.status_code, r.status_code == 200)
    except Exception as e:
        log(f"设置{agent}上下文", "POST", 0, False, str(e))

    # 获取上下文
    try:
        r = requests.get(f"{AGENT_URL}/{agent}/context/test_key", timeout=15)
        val = r.json().get("value", "") if r.status_code == 200 else ""
        ok = r.status_code == 200 and val == "test_value"
        log(f"获取{agent}上下文", "GET", r.status_code, ok, f"value={val}")
    except Exception as e:
        log(f"获取{agent}上下文", "GET", 0, False, str(e))


# ========== 2. Agent执行任务测试 ==========

def test_project_manager_execute():
    """测试项目经理Agent执行任务 (账号: pm)"""
    print("\n=== 5. 项目经理Agent执行测试 (pm) ===")

    # 获取项目列表
    try:
        r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
            "action": "get_projects",
            "params": {"page": 1, "limit": 5}
        }, timeout=15)
        ok = r.status_code == 200
        log("项目经理-获取项目列表", "POST", r.status_code, ok)
        if ok:
            data = r.json()
            pm_result = data.get("results", {}).get("project_manager", {})
            if pm_result.get("success") and pm_result.get("data"):
                projects = pm_result["data"].get("projects", [])
                if projects:
                    created_ids["project_id"] = projects[0].get("id")
    except Exception as e:
        log("项目经理-获取项目列表", "POST", 0, False, str(e))

    # 获取执行列表
    project_id = created_ids.get("project_id")
    if project_id:
        try:
            r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
                "action": "get_tasks",
                "params": {"execution_id": project_id, "page": 1, "limit": 5}
            }, timeout=15)
            log("项目经理-获取任务列表", "POST", r.status_code, r.status_code == 200)
        except Exception as e:
            log("项目经理-获取任务列表", "POST", 0, False, str(e))


def test_product_manager_execute():
    """测试产品经理Agent执行任务"""
    print("\n=== 6. 产品经理Agent执行测试 ===")

    # 获取产品列表
    try:
        r = requests.post(f"{AGENT_URL}/product_manager/execute", json={
            "action": "get_products",
            "params": {"page": 1, "limit": 5}
        }, timeout=15)
        ok = r.status_code == 200
        log("产品经理-获取产品列表", "POST", r.status_code, ok)
        if ok:
            data = r.json()
            pm_result = data.get("results", {}).get("product_manager", {})
            if pm_result.get("success") and pm_result.get("data"):
                products = pm_result["data"].get("products", [])
                if products:
                    created_ids["product_id"] = products[0].get("id")
    except Exception as e:
        log("产品经理-获取产品列表", "POST", 0, False, str(e))

    # 获取需求列表
    product_id = created_ids.get("product_id")
    if product_id:
        try:
            r = requests.post(f"{AGENT_URL}/product_manager/execute", json={
                "action": "get_stories",
                "params": {"product_id": product_id, "page": 1, "limit": 5}
            }, timeout=15)
            log("产品经理-获取需求列表", "POST", r.status_code, r.status_code == 200)
        except Exception as e:
            log("产品经理-获取需求列表", "POST", 0, False, str(e))

        # 获取计划列表
        try:
            r = requests.post(f"{AGENT_URL}/product_manager/execute", json={
                "action": "get_plans",
                "params": {"product_id": product_id, "page": 1, "limit": 5}
            }, timeout=15)
            log("产品经理-获取计划列表", "POST", r.status_code, r.status_code == 200)
        except Exception as e:
            log("产品经理-获取计划列表", "POST", 0, False, str(e))


def test_agent_create_operations():
    """测试Agent创建操作"""
    print("\n=== 7. Agent创建操作测试 ===")

    today = datetime.now().strftime("%Y-%m-%d")
    next_month = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    ts = datetime.now().strftime('%H%M%S')

    product_id = created_ids.get("product_id", 1)

    # 项目经理创建项目
    try:
        r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
            "action": "create_project",
            "params": {
                "name": f"Agent测试项目_{ts}",
                "model": "scrum",
                "begin": today,
                "end": next_month,
                "products": [product_id]
            }
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        pm_result = data.get("results", {}).get("project_manager", {})
        success = pm_result.get("success", False)
        log("项目经理-创建项目", "POST", r.status_code, ok and success,
            f"inner_success={success}")
        if success and pm_result.get("data"):
            created_ids["new_project_id"] = pm_result["data"].get("id")
    except Exception as e:
        log("项目经理-创建项目", "POST", 0, False, str(e))

    # 项目经理创建执行
    new_project_id = created_ids.get("new_project_id")
    if new_project_id:
        try:
            r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
                "action": "create_execution",
                "params": {
                    "project": new_project_id,
                    "name": f"Agent测试迭代_{ts}",
                    "begin": today,
                    "end": next_month
                }
            }, timeout=15)
            ok = r.status_code == 200
            data = r.json() if ok else {}
            pm_result = data.get("results", {}).get("project_manager", {})
            success = pm_result.get("success", False)
            log("项目经理-创建执行", "POST", r.status_code, ok and success,
                f"inner_success={success}")
            if success and pm_result.get("data"):
                created_ids["new_execution_id"] = pm_result["data"].get("id")
            # 如果返回为空(禅道已知问题)，通过查询获取执行ID
            if not created_ids.get("new_execution_id"):
                token = AGENT_TOKENS.get("project_manager")
                if token:
                    r2 = requests.get(f"{ZENTAO_URL}/projects/{new_project_id}/executions",
                                      params={"token": token, "limit": 5}, timeout=15)
                    if r2.status_code == 200:
                        execs = r2.json().get("executions", [])
                        if execs:
                            created_ids["new_execution_id"] = execs[-1].get("id")
                # 回退到已有执行
                if not created_ids.get("new_execution_id"):
                    created_ids["new_execution_id"] = 2  # 使用已有执行
        except Exception as e:
            log("项目经理-创建执行", "POST", 0, False, str(e))

    # 项目经理创建任务
    execution_id = created_ids.get("new_execution_id")
    if execution_id:
        try:
            r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
                "action": "create_task",
                "params": {
                    "executionID": execution_id,
                    "name": f"Agent测试任务_{ts}",
                    "type": "devel",
                    "estimate": 8
                }
            }, timeout=15)
            ok = r.status_code == 200
            data = r.json() if ok else {}
            pm_result = data.get("results", {}).get("project_manager", {})
            success = pm_result.get("success", False)
            log("项目经理-创建任务", "POST", r.status_code, ok and success,
                f"inner_success={success}")
            if success and pm_result.get("data"):
                created_ids["new_task_id"] = pm_result["data"].get("id")
        except Exception as e:
            log("项目经理-创建任务", "POST", 0, False, str(e))

    # 产品经理创建产品
    try:
        r = requests.post(f"{AGENT_URL}/product_manager/execute", json={
            "action": "create_product",
            "params": {
                "name": f"Agent测试产品_{ts}",
                "type": "normal"
            }
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        pm_result = data.get("results", {}).get("product_manager", {})
        success = pm_result.get("success", False)
        log("产品经理-创建产品", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("产品经理-创建产品", "POST", 0, False, str(e))

    # 测试工程师创建Bug
    try:
        r = requests.post(f"{AGENT_URL}/test_engineer/execute", json={
            "action": "create_bug",
            "params": {
                "productID": product_id,
                "title": f"Agent测试Bug_{ts}",
                "openedBuild": ["trunk"],
                "steps": "Agent自动化测试创建"
            }
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        te_result = data.get("results", {}).get("test_engineer", {})
        success = te_result.get("success", False)
        log("测试工程师-创建Bug", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("测试工程师-创建Bug", "POST", 0, False, str(e))

    # ===== 前端工程师操作 (frontend) =====

    # 前端工程师创建Bug
    try:
        r = requests.post(f"{AGENT_URL}/frontend_engineer/execute", json={
            "action": "create_bug",
            "params": {
                "productID": product_id,
                "title": f"前端Bug_{ts}",
                "openedBuild": ["trunk"],
                "steps": "前端工程师创建的Bug"
            }
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        fe_result = data.get("results", {}).get("frontend_engineer", {})
        success = fe_result.get("success", False)
        log("前端工程师-创建Bug(frontend)", "POST", r.status_code, ok and success,
            f"inner_success={success}")
        if success and fe_result.get("data"):
            created_ids["frontend_bug_id"] = fe_result["data"].get("id")
    except Exception as e:
        log("前端工程师-创建Bug(frontend)", "POST", 0, False, str(e))

    # 前端工程师获取Bug列表
    try:
        r = requests.post(f"{AGENT_URL}/frontend_engineer/execute", json={
            "action": "get_bugs",
            "params": {"product_id": product_id, "page": 1, "limit": 5}
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        fe_result = data.get("results", {}).get("frontend_engineer", {})
        success = fe_result.get("success", False)
        log("前端工程师-获取Bug列表(frontend)", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("前端工程师-获取Bug列表(frontend)", "POST", 0, False, str(e))

    # ===== 后端工程师操作 (backend) =====

    # 后端工程师创建Bug
    try:
        r = requests.post(f"{AGENT_URL}/backend_engineer/execute", json={
            "action": "create_bug",
            "params": {
                "productID": product_id,
                "title": f"后端Bug_{ts}",
                "openedBuild": ["trunk"],
                "steps": "后端工程师创建的Bug"
            }
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        be_result = data.get("results", {}).get("backend_engineer", {})
        success = be_result.get("success", False)
        log("后端工程师-创建Bug(backend)", "POST", r.status_code, ok and success,
            f"inner_success={success}")
        if success and be_result.get("data"):
            created_ids["backend_bug_id"] = be_result["data"].get("id")
    except Exception as e:
        log("后端工程师-创建Bug(backend)", "POST", 0, False, str(e))

    # 后端工程师获取Bug列表
    try:
        r = requests.post(f"{AGENT_URL}/backend_engineer/execute", json={
            "action": "get_bugs",
            "params": {"product_id": product_id, "page": 1, "limit": 5}
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        be_result = data.get("results", {}).get("backend_engineer", {})
        success = be_result.get("success", False)
        log("后端工程师-获取Bug列表(backend)", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("后端工程师-获取Bug列表(backend)", "POST", 0, False, str(e))

    # ===== UI设计师操作 (ui_designer) =====

    # UI设计师创建设计任务
    execution_id = created_ids.get("new_execution_id")
    if execution_id:
        try:
            r = requests.post(f"{AGENT_URL}/ui_designer/execute", json={
                "action": "create_design_task",
                "params": {
                    "executionID": execution_id,
                    "name": f"UI设计任务_{ts}",
                    "type": "design",
                    "estimate": 4
                }
            }, timeout=15)
            ok = r.status_code == 200
            data = r.json() if ok else {}
            ui_result = data.get("results", {}).get("ui_designer", {})
            success = ui_result.get("success", False)
            log("UI设计师-创建设计任务(ui_designer)", "POST", r.status_code, ok and success,
                f"inner_success={success}")
            if success and ui_result.get("data"):
                created_ids["design_task_id"] = ui_result["data"].get("id")
        except Exception as e:
            log("UI设计师-创建设计任务(ui_designer)", "POST", 0, False, str(e))

    # UI设计师获取设计任务
    design_task_id = created_ids.get("design_task_id")
    if design_task_id:
        try:
            r = requests.post(f"{AGENT_URL}/ui_designer/execute", json={
                "action": "get_design_task",
                "params": {"task_id": design_task_id}
            }, timeout=15)
            ok = r.status_code == 200
            data = r.json() if ok else {}
            ui_result = data.get("results", {}).get("ui_designer", {})
            success = ui_result.get("success", False)
            log("UI设计师-获取设计任务(ui_designer)", "POST", r.status_code, ok and success,
                f"inner_success={success}")
        except Exception as e:
            log("UI设计师-获取设计任务(ui_designer)", "POST", 0, False, str(e))


def test_agent_task_lifecycle():
    """测试Agent任务生命周期"""
    print("\n=== 8. Agent任务生命周期测试 ===")

    task_id = created_ids.get("new_task_id")
    if not task_id:
        print("  [SKIP] 没有新建任务，跳过生命周期测试")
        return

    # 启动任务
    try:
        r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
            "action": "start_task",
            "params": {"task_id": task_id}
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        pm_result = data.get("results", {}).get("project_manager", {})
        success = pm_result.get("success", False)
        log("项目经理-启动任务", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("项目经理-启动任务", "POST", 0, False, str(e))

    # 完成任务
    try:
        r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
            "action": "finish_task",
            "params": {"task_id": task_id, "currentConsumed": 4, "consumed": 4}
        }, timeout=15)
        ok = r.status_code == 200
        data = r.json() if ok else {}
        pm_result = data.get("results", {}).get("project_manager", {})
        success = pm_result.get("success", False)
        log("项目经理-完成任务", "POST", r.status_code, ok and success,
            f"inner_success={success}")
    except Exception as e:
        log("项目经理-完成任务", "POST", 0, False, str(e))


def test_parallel_execute():
    """测试并行执行"""
    print("\n=== 9. 并行执行测试 ===")

    try:
        r = requests.post(f"{AGENT_URL}/execute-parallel", json={
            "tasks": [
                {
                    "agents": ["project_manager"],
                    "action": "get_projects",
                    "params": {"page": 1, "limit": 3}
                },
                {
                    "agents": ["product_manager"],
                    "action": "get_products",
                    "params": {"page": 1, "limit": 3}
                }
            ],
            "timeout": 30
        }, timeout=30)
        ok = r.status_code == 200
        log("并行执行(项目经理+产品经理)", "POST", r.status_code, ok)
    except Exception as e:
        log("并行执行(项目经理+产品经理)", "POST", 0, False, str(e))


def test_error_handling():
    """测试错误处理"""
    print("\n=== 10. 错误处理测试 ===")

    # 不存在的Agent
    try:
        r = requests.get(f"{AGENT_URL}/nonexistent_agent", timeout=15)
        log("访问不存在的Agent", "GET", r.status_code, r.status_code == 404)
    except Exception as e:
        log("访问不存在的Agent", "GET", 0, False, str(e))

    # 不支持的action
    try:
        r = requests.post(f"{AGENT_URL}/project_manager/execute", json={
            "action": "nonexistent_action",
            "params": {}
        }, timeout=15)
        log("执行不支持的action", "POST", r.status_code, r.status_code == 400)
    except Exception as e:
        log("执行不支持的action", "POST", 0, False, str(e))


def test_each_agent_with_own_account():
    """测试每个Agent用各自账号通过禅道API操作"""
    print("\n=== 11. 各Agent用自己账号操作禅道API ===")

    today = datetime.now().strftime("%Y-%m-%d")
    next_month = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    ts = datetime.now().strftime('%H%M%S')

    # 项目经理(pm) - 创建项目
    token = AGENT_TOKENS.get("project_manager")
    if token:
        try:
            r = requests.post(f"{ZENTAO_URL}/projects", json={
                "name": f"pm创建项目_{ts}", "model": "scrum",
                "begin": today, "end": next_month, "products": [1],
                "token": token
            }, timeout=15)
            ok = r.status_code in (200, 201)
            log("pm账号-创建项目", "POST", r.status_code, ok)
            if ok:
                created_ids["pm_project_id"] = r.json().get("id")
        except Exception as e:
            log("pm账号-创建项目", "POST", 0, False, str(e))

    # 产品经理(pm_sub) - 获取产品列表
    token = AGENT_TOKENS.get("product_manager")
    if token:
        try:
            r = requests.get(f"{ZENTAO_URL}/products", params={"token": token}, timeout=15)
            log("pm_sub账号-获取产品列表", "GET", r.status_code, r.status_code == 200)
        except Exception as e:
            log("pm_sub账号-获取产品列表", "GET", 0, False, str(e))

    # 前端工程师(frontend) - 获取项目列表
    token = AGENT_TOKENS.get("frontend_engineer")
    if token:
        try:
            r = requests.get(f"{ZENTAO_URL}/projects", params={"token": token}, timeout=15)
            log("frontend账号-获取项目列表", "GET", r.status_code, r.status_code == 200)
        except Exception as e:
            log("frontend账号-获取项目列表", "GET", 0, False, str(e))

    # 后端工程师(backend) - 获取项目列表
    token = AGENT_TOKENS.get("backend_engineer")
    if token:
        try:
            r = requests.get(f"{ZENTAO_URL}/projects", params={"token": token}, timeout=15)
            log("backend账号-获取项目列表", "GET", r.status_code, r.status_code == 200)
        except Exception as e:
            log("backend账号-获取项目列表", "GET", 0, False, str(e))

    # UI设计师(ui_designer) - 获取项目列表
    token = AGENT_TOKENS.get("ui_designer")
    if token:
        try:
            r = requests.get(f"{ZENTAO_URL}/projects", params={"token": token}, timeout=15)
            log("ui_designer账号-获取项目列表", "GET", r.status_code, r.status_code == 200)
        except Exception as e:
            log("ui_designer账号-获取项目列表", "GET", 0, False, str(e))

    # 测试工程师(qa) - 创建Bug
    token = AGENT_TOKENS.get("test_engineer")
    if token:
        try:
            r = requests.post(f"{ZENTAO_URL}/bugs", json={
                "productID": 1, "title": f"qa创建Bug_{ts}",
                "openedBuild": ["trunk"], "steps": "QA账号测试",
                "token": token
            }, timeout=15)
            ok = r.status_code in (200, 201)
            log("qa账号-创建Bug", "POST", r.status_code, ok)
        except Exception as e:
            log("qa账号-创建Bug", "POST", 0, False, str(e))


def test_verify_agent_accounts():
    """验证Agent execute操作确实使用了各自的账号"""
    print("\n=== 12. 验证Agent操作账号归属 ===")

    token = AGENT_TOKENS.get("project_manager")
    if not token:
        print("  [SKIP] 无token，跳过验证")
        return

    # 验证项目经理创建的项目 -> openedBy=pm
    proj_id = created_ids.get("new_project_id")
    if proj_id:
        try:
            r = requests.get(f"{ZENTAO_URL}/projects/{proj_id}", params={"token": token}, timeout=15)
            proj = r.json().get("project", r.json()) if r.status_code == 200 else {}
            opened_by = proj.get("openedBy", "N/A")
            ok = opened_by == "pm"
            log(f"项目(id={proj_id})创建者=pm?", "GET", r.status_code, ok, f"openedBy={opened_by}")
        except Exception as e:
            log(f"项目(id={proj_id})创建者验证", "GET", 0, False, str(e))

    # 验证产品经理创建的产品 -> createdBy=pm_sub
    try:
        r = requests.get(f"{ZENTAO_URL}/products", params={"token": token, "limit": 50}, timeout=15)
        products = r.json().get("products", []) if r.status_code == 200 else []
        if products:
            latest = max(products, key=lambda x: x.get("id", 0))
            created_by = latest.get("createdBy", "N/A")
            ok = created_by == "pm_sub"
            log(f"最新产品(id={latest['id']})创建者=pm_sub?", "GET", r.status_code, ok,
                f"createdBy={created_by}")
    except Exception as e:
        log("产品创建者验证", "GET", 0, False, str(e))

    # 验证前端工程师创建的Bug -> openedBy=frontend
    fe_bug_id = created_ids.get("frontend_bug_id")
    if fe_bug_id:
        try:
            r = requests.get(f"{ZENTAO_URL}/bugs/{fe_bug_id}", params={"token": token}, timeout=15)
            bug = r.json().get("bug", r.json()) if r.status_code == 200 else {}
            opened_by = bug.get("openedBy", "N/A")
            ok = opened_by == "frontend"
            log(f"前端Bug(id={fe_bug_id})创建者=frontend?", "GET", r.status_code, ok,
                f"openedBy={opened_by}")
        except Exception as e:
            log("前端Bug创建者验证", "GET", 0, False, str(e))

    # 验证后端工程师创建的Bug -> openedBy=backend
    be_bug_id = created_ids.get("backend_bug_id")
    if be_bug_id:
        try:
            r = requests.get(f"{ZENTAO_URL}/bugs/{be_bug_id}", params={"token": token}, timeout=15)
            bug = r.json().get("bug", r.json()) if r.status_code == 200 else {}
            opened_by = bug.get("openedBy", "N/A")
            ok = opened_by == "backend"
            log(f"后端Bug(id={be_bug_id})创建者=backend?", "GET", r.status_code, ok,
                f"openedBy={opened_by}")
        except Exception as e:
            log("后端Bug创建者验证", "GET", 0, False, str(e))

    # 验证UI设计师创建的任务 -> openedBy=ui_designer
    design_task_id = created_ids.get("design_task_id")
    if design_task_id:
        try:
            r = requests.post(f"{AGENT_URL}/ui_designer/execute", json={
                "action": "get_design_task",
                "params": {"task_id": design_task_id}
            }, timeout=15)
            ui_result = r.json().get("results", {}).get("ui_designer", {})
            task_data = ui_result.get("data", {})
            if isinstance(task_data, dict) and "task" in task_data:
                task_data = task_data["task"]
            opened_by = task_data.get("openedBy", "N/A")
            ok = opened_by == "ui_designer"
            log(f"设计任务(id={design_task_id})创建者=ui_designer?", "POST", r.status_code, ok,
                f"openedBy={opened_by}")
        except Exception as e:
            log(f"设计任务创建者验证", "POST", 0, False, str(e))


def print_summary():
    """打印测试汇总"""
    print("\n" + "=" * 70)
    print("Agent接口测试汇总")
    print("=" * 70)

    passed = sum(1 for r in results if r["ok"])
    failed = sum(1 for r in results if not r["ok"])
    total = len(results)

    print(f"总计: {total} 个测试")
    print(f"通过: {passed} 个")
    print(f"失败: {failed} 个")
    print(f"通过率: {passed/total*100:.1f}%" if total > 0 else "N/A")

    if failed > 0:
        print("\n失败的测试:")
        for r in results:
            if not r["ok"]:
                d = f" | {r['detail']}" if r['detail'] else ""
                print(f"  - {r['name']} status={r['status']}{d}")

    print(f"\n创建的资源ID: {json.dumps(created_ids, indent=2)}")


def main():
    print("=" * 70)
    print("Agent接口全面测试")
    print(f"服务器: {BASE_URL}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 检查服务器
    try:
        r = requests.get(f"{BASE_URL.rsplit('/api', 1)[0]}/health", timeout=5)
        if r.status_code != 200:
            print("服务器不可用")
            sys.exit(1)
    except Exception:
        print("服务器不可用，请确认服务已启动")
        sys.exit(1)

    # 执行测试
    test_agent_auth()
    test_agent_list()
    test_agent_info()
    test_agent_history()
    test_agent_context()
    test_project_manager_execute()
    test_product_manager_execute()
    test_agent_create_operations()
    test_agent_task_lifecycle()
    test_parallel_execute()
    test_error_handling()
    test_each_agent_with_own_account()
    test_verify_agent_accounts()

    # 汇总
    print_summary()

    failed = sum(1 for r in results if not r["ok"])
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
