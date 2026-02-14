#!/usr/bin/env python3
"""禅道API全接口测试脚本"""
import requests
import json
import sys
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:8001/api/v1/zentao"
AUTH = {"account": "pm", "password": "os.environ.get("AGENT_PM_PASSWORD", "")"}
TOKEN = None

# 测试过程中创建的资源ID，用于后续测试
created_ids = {}

results = []

def log(name, method, url, status, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    results.append({"name": name, "method": method, "ok": ok, "status": status, "detail": detail})
    print(f"  [{tag}] {method:6s} {name:40s} status={status} {detail}")

def get(name, path, params=None):
    try:
        r = requests.get(f"{BASE_URL}{path}", params={**(params or {}), "token": TOKEN}, timeout=15)
        ok = r.status_code == 200
        log(name, "GET", path, r.status_code, ok)
        return r
    except Exception as e:
        log(name, "GET", path, 0, False, str(e))
        return None

def post(name, path, data):
    try:
        data_with_token = {**data, "token": TOKEN}
        r = requests.post(f"{BASE_URL}{path}", json=data_with_token, timeout=15)
        ok = r.status_code in (200, 201)
        log(name, "POST", path, r.status_code, ok)
        return r
    except Exception as e:
        log(name, "POST", path, 0, False, str(e))
        return None

def put(name, path, data=None):
    try:
        data_with_token = {**(data or {}), "token": TOKEN}
        r = requests.put(f"{BASE_URL}{path}", json=data_with_token, timeout=15)
        ok = r.status_code == 200
        log(name, "PUT", path, r.status_code, ok)
        return r
    except Exception as e:
        log(name, "PUT", path, 0, False, str(e))
        return None


def test_auth():
    """测试认证接口"""
    global TOKEN
    print("\n=== 1. 认证接口测试 ===")
    try:
        r = requests.post(f"{BASE_URL}/auth/login", json=AUTH, timeout=15)
        if r.status_code == 200:
            data = r.json()
            TOKEN = data.get("token")
            log("登录获取Token", "POST", "/auth/login", r.status_code, bool(TOKEN))
            return bool(TOKEN)
        else:
            log("登录获取Token", "POST", "/auth/login", r.status_code, False, r.text[:100])
            return False
    except Exception as e:
        log("登录获取Token", "POST", "/auth/login", 0, False, str(e))
        return False


def test_products():
    """测试产品相关接口"""
    print("\n=== 2. 产品管理接口测试 ===")

    # 获取产品列表
    r = get("获取产品列表", "/products")
    product_id = None
    if r and r.status_code == 200:
        data = r.json()
        products = data.get("products", [])
        if products:
            product_id = products[0].get("id")
            created_ids["product_id"] = product_id

    # 如果有产品，测试详情接口
    if product_id:
        get("获取产品详情", f"/products/{product_id}")
        get("获取产品需求列表", f"/products/{product_id}/stories")
        get("获取产品Bug列表", f"/products/{product_id}/bugs")
        get("获取产品计划列表", f"/products/{product_id}/plans")
    else:
        print("  [SKIP] 没有产品数据，跳过产品详情测试")


def test_projects():
    """测试项目相关接口"""
    print("\n=== 3. 项目管理接口测试 ===")

    # 获取项目列表
    r = get("获取项目列表", "/projects")
    project_id = None
    if r and r.status_code == 200:
        data = r.json()
        projects = data.get("projects", [])
        if projects:
            project_id = projects[0].get("id")
            created_ids["project_id"] = project_id

    # 如果有项目，测试详情接口
    if project_id:
        get("获取项目详情", f"/projects/{project_id}")
        r = get("获取项目执行列表", f"/projects/{project_id}/executions")
        if r and r.status_code == 200:
            data = r.json()
            executions = data.get("executions", [])
            if executions:
                created_ids["execution_id"] = executions[0].get("id")
    else:
        print("  [SKIP] 没有项目数据，跳过项目详情测试")


def test_executions():
    """测试执行/迭代相关接口"""
    print("\n=== 4. 执行/迭代管理接口测试 ===")

    execution_id = created_ids.get("execution_id")
    if execution_id:
        get("获取执行详情", f"/executions/{execution_id}")
        r = get("获取执行任务列表", f"/executions/{execution_id}/tasks")
        if r and r.status_code == 200:
            data = r.json()
            tasks = data.get("tasks", [])
            if tasks:
                created_ids["task_id"] = tasks[0].get("id")
    else:
        print("  [SKIP] 没有执行数据，跳过执行详情测试")


def test_tasks():
    """测试任务相关接口"""
    print("\n=== 5. 任务管理接口测试 ===")

    task_id = created_ids.get("task_id")
    if task_id:
        get("获取任务详情", f"/tasks/{task_id}")
    else:
        print("  [SKIP] 没有任务数据，跳过任务详情测试")


def test_stories():
    """测试需求相关接口"""
    print("\n=== 6. 需求管理接口测试 ===")

    product_id = created_ids.get("product_id")
    if product_id:
        r = get("获取需求列表(via产品)", f"/products/{product_id}/stories")
        if r and r.status_code == 200:
            data = r.json()
            stories = data.get("stories", [])
            if stories:
                story_id = stories[0].get("id")
                get("获取需求详情", f"/stories/{story_id}")
            else:
                print("  [SKIP] 没有需求数据")
    else:
        print("  [SKIP] 没有产品数据，跳过需求测试")


def test_bugs():
    """测试Bug相关接口"""
    print("\n=== 7. Bug管理接口测试 ===")

    product_id = created_ids.get("product_id")
    if product_id:
        r = get("获取Bug列表(via产品)", f"/products/{product_id}/bugs")
        if r and r.status_code == 200:
            data = r.json()
            bugs = data.get("bugs", [])
            if bugs:
                bug_id = bugs[0].get("id")
                get("获取Bug详情", f"/bugs/{bug_id}")
            else:
                print("  [SKIP] 没有Bug数据")
    else:
        print("  [SKIP] 没有产品数据，跳过Bug测试")


def test_plans():
    """测试计划相关接口"""
    print("\n=== 8. 计划管理接口测试 ===")

    product_id = created_ids.get("product_id")
    if product_id:
        r = get("获取计划列表(via产品)", f"/products/{product_id}/plans")
        if r and r.status_code == 200:
            data = r.json()
            plans = data.get("plans", [])
            if plans:
                plan_id = plans[0].get("id")
                get("获取计划详情", f"/plans/{plan_id}")
            else:
                print("  [SKIP] 没有计划数据")
    else:
        print("  [SKIP] 没有产品数据，跳过计划测试")


def test_create_operations():
    """测试创建操作（写入接口）"""
    print("\n=== 9. 创建操作测试 ===")

    today = datetime.now().strftime("%Y-%m-%d")
    next_month = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    # 创建产品
    r = post("创建产品", "/products", {
        "name": f"API测试产品_{datetime.now().strftime('%H%M%S')}",
        "type": "normal",
        "desc": "API自动化测试创建"
    })
    if r and r.status_code in (200, 201):
        data = r.json()
        new_product_id = data.get("id")
        if new_product_id:
            created_ids["new_product_id"] = new_product_id

    # 创建项目
    r = post("创建项目", "/projects", {
        "name": f"API测试项目_{datetime.now().strftime('%H%M%S')}",
        "model": "scrum",
        "begin": today,
        "end": next_month,
        "products": [created_ids.get("product_id", 1)]  # 必填字段
    })
    if r and r.status_code in (200, 201):
        data = r.json()
        new_project_id = data.get("id")
        if new_project_id:
            created_ids["new_project_id"] = new_project_id

    # 创建执行（需要项目ID）
    project_id = created_ids.get("new_project_id") or created_ids.get("project_id")
    if project_id:
        r = post("创建执行/迭代", "/executions", {
            "project": project_id,
            "name": f"API测试迭代_{datetime.now().strftime('%H%M%S')}",
            "begin": today,
            "end": next_month
        })
        if r and r.status_code in (200, 201):
            data = r.json()
            new_execution_id = data.get("id")
            if new_execution_id:
                created_ids["new_execution_id"] = new_execution_id

    # 创建任务（需要执行ID）
    execution_id = created_ids.get("new_execution_id") or created_ids.get("execution_id")
    if execution_id:
        r = post("创建任务", "/tasks", {
            "executionID": execution_id,
            "name": f"API测试任务_{datetime.now().strftime('%H%M%S')}",
            "type": "devel",
            "estimate": 8
        })
        if r and r.status_code in (200, 201):
            data = r.json()
            new_task_id = data.get("id")
            if new_task_id:
                created_ids["new_task_id"] = new_task_id

    # 创建需求（需要产品ID）
    product_id = created_ids.get("new_product_id") or created_ids.get("product_id")
    if product_id:
        r = post("创建需求", "/stories", {
            "productID": product_id,
            "title": f"API测试需求_{datetime.now().strftime('%H%M%S')}",
            "spec": "这是API自动化测试创建的需求描述"  # 必填字段
        })
        if r and r.status_code in (200, 201):
            data = r.json()
            new_story_id = data.get("id")
            if new_story_id:
                created_ids["new_story_id"] = new_story_id

    # 创建Bug（需要产品ID）
    if product_id:
        r = post("创建Bug", "/bugs", {
            "productID": product_id,
            "title": f"API测试Bug_{datetime.now().strftime('%H%M%S')}",
            "openedBuild": ["trunk"],
            "steps": "1. 步骤一\n2. 步骤二"
        })
        if r and r.status_code in (200, 201):
            data = r.json()
            new_bug_id = data.get("id")
            if new_bug_id:
                created_ids["new_bug_id"] = new_bug_id

    # 创建计划（需要产品ID）
    if product_id:
        r = post("创建计划", "/plans", {
            "productID": product_id,
            "title": f"API测试计划_{datetime.now().strftime('%H%M%S')}",
            "begin": today,
            "end": next_month
        })
        if r and r.status_code in (200, 201):
            data = r.json()
            new_plan_id = data.get("id")
            if new_plan_id:
                created_ids["new_plan_id"] = new_plan_id


def test_task_actions():
    """测试任务操作接口"""
    print("\n=== 10. 任务操作接口测试 ===")

    task_id = created_ids.get("new_task_id")
    if task_id:
        put("启动任务", f"/tasks/{task_id}/start", {"realStarted": datetime.now().strftime("%Y-%m-%d")})
        put("完成任务", f"/tasks/{task_id}/finish", {"currentConsumed": 4, "consumed": 4})
        put("关闭任务", f"/tasks/{task_id}/close", {"comment": "API测试关闭"})
    else:
        print("  [SKIP] 没有新建任务，跳过任务操作测试")


def test_bug_actions():
    """测试Bug操作接口"""
    print("\n=== 11. Bug操作接口测试 ===")

    bug_id = created_ids.get("new_bug_id")
    if bug_id:
        put("解决Bug", f"/bugs/{bug_id}/resolve", {"resolution": "fixed"})
        put("关闭Bug", f"/bugs/{bug_id}/close", {"comment": "API测试关闭"})
    else:
        print("  [SKIP] 没有新建Bug，跳过Bug操作测试")


def print_summary():
    """打印测试汇总"""
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)

    passed = sum(1 for r in results if r["ok"])
    failed = sum(1 for r in results if not r["ok"])
    total = len(results)

    print(f"总计: {total} 个接口")
    print(f"通过: {passed} 个")
    print(f"失败: {failed} 个")
    print(f"通过率: {passed/total*100:.1f}%" if total > 0 else "N/A")

    if failed > 0:
        print("\n失败的接口:")
        for r in results:
            if not r["ok"]:
                print(f"  - {r['name']} ({r['method']}) status={r['status']} {r['detail']}")

    print("\n创建的资源ID:")
    for k, v in created_ids.items():
        print(f"  {k}: {v}")


def main():
    print("=" * 60)
    print("禅道API全接口测试")
    print(f"服务器: {BASE_URL}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 1. 认证
    if not test_auth():
        print("\n认证失败，无法继续测试")
        sys.exit(1)

    # 2-8. 读取接口测试
    test_products()
    test_projects()
    test_executions()
    test_tasks()
    test_stories()
    test_bugs()
    test_plans()

    # 9-11. 写入和操作接口测试
    test_create_operations()
    test_task_actions()
    test_bug_actions()

    # 汇总
    print_summary()

    # 返回码
    failed = sum(1 for r in results if not r["ok"])
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
