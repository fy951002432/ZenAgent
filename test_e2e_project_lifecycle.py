#!/usr/bin/env python3
"""
端到端集成测试：6角色Agent协作完成完整项目生命周期

模拟真实生产环境中的项目管理流程：
  Phase 1: 项目初始化（项目经理）
  Phase 2: 需求梳理（产品经理）
  Phase 3: 任务规划与分配（项目经理）
  Phase 4: UI设计（UI设计师）
  Phase 5: 后端开发（后端工程师）
  Phase 6: 前端开发（前端工程师）
  Phase 7: 测试阶段（测试工程师）
  Phase 8: 部署与验收
  Phase 9: 项目收尾
"""
import requests
import json
import sys
from datetime import datetime, timedelta

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://localhost:8000/api/v1"
AGENT_URL = f"{BASE_URL}/agents"
ZENTAO_URL = f"{BASE_URL}/zentao"

TODAY = datetime.now().strftime("%Y-%m-%d")
NEXT_MONTH = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
NEXT_QUARTER = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
TS = datetime.now().strftime("%H%M%S")

# 全局数据存储
created = {}  # 存储创建的资源ID
results = []  # 测试结果
agent_stats = {}  # 各Agent操作统计

# Agent凭据（用于直接API验证）
AGENT_CREDENTIALS = {
    "project_manager":  {"account": "pm",          "password": "os.environ.get("AGENT_PM_PASSWORD", "")"},
    "product_manager":  {"account": "pm_sub",      "password": "os.environ.get("AGENT_PM_SUB_PASSWORD", "")"},
    "frontend_engineer":{"account": "frontend",    "password": "os.environ.get("AGENT_FRONTEND_PASSWORD", "")"},
    "backend_engineer": {"account": "backend",     "password": "os.environ.get("AGENT_BACKEND_PASSWORD", "")"},
    "ui_designer":      {"account": "ui_designer", "password": "os.environ.get("AGENT_DESIGNER_PASSWORD", "")"},
    "test_engineer":    {"account": "qa",          "password": "os.environ.get("AGENT_QA_PASSWORD", "")"},
}

# ============================================================
# 工具函数
# ============================================================

def agent_execute(agent_name: str, action: str, params: dict) -> dict:
    """调用Agent Execute API"""
    try:
        r = requests.post(f"{AGENT_URL}/{agent_name}/execute", json={
            "action": action,
            "params": params
        }, timeout=30)
        data = r.json() if r.status_code == 200 else {}
        agent_result = data.get("results", {}).get(agent_name, {})
        # 统计
        agent_stats.setdefault(agent_name, {"total": 0, "success": 0, "fail": 0})
        agent_stats[agent_name]["total"] += 1
        if agent_result.get("success"):
            agent_stats[agent_name]["success"] += 1
        else:
            agent_stats[agent_name]["fail"] += 1
        return {
            "http_ok": r.status_code == 200,
            "success": agent_result.get("success", False),
            "data": agent_result.get("data"),
            "error": agent_result.get("error"),
        }
    except Exception as e:
        return {"http_ok": False, "success": False, "data": None, "error": str(e)}


def get_token(agent_name: str) -> str:
    """获取Agent对应账号的Token"""
    creds = AGENT_CREDENTIALS.get(agent_name, {})
    try:
        r = requests.post(f"{ZENTAO_URL}/auth/login", json=creds, timeout=15)
        if r.status_code == 200:
            return r.json().get("token")
    except Exception:
        pass
    return None


def zentao_get(path: str, token: str) -> dict:
    """直接调用禅道API查询"""
    try:
        r = requests.get(f"{ZENTAO_URL}{path}", params={"token": token}, timeout=15)
        return r.json() if r.status_code == 200 else {}
    except Exception:
        return {}


def log(phase: str, desc: str, ok: bool, detail: str = ""):
    """记录测试结果"""
    tag = "PASS" if ok else "FAIL"
    results.append({"phase": phase, "desc": desc, "ok": ok, "detail": detail})
    d = f" | {detail}" if detail else ""
    print(f"  [{tag}] {desc}{d}")


def extract_id(result: dict) -> int:
    """从Agent返回结果中提取ID"""
    data = result.get("data")
    if isinstance(data, dict):
        return data.get("id")
    return None


# ============================================================
# Phase 1: 项目初始化（项目经理 pm）
# ============================================================

def phase_1_project_init():
    print("\n" + "=" * 60)
    print("Phase 1: 项目初始化（项目经理 pm）")
    print("=" * 60)

    # 1.1 创建产品
    r = agent_execute("project_manager", "create_project", {
        "name": f"智能影像诊断平台",
        "model": "scrum",
        "begin": TODAY,
        "end": NEXT_QUARTER,
        "products": []
    })
    # 项目经理没有create_product，用product_manager创建
    rp = agent_execute("product_manager", "create_product", {
        "name": f"智能影像诊断平台_{TS}",
        "type": "normal",
        "desc": "基于AI的医疗影像智能诊断平台"
    })
    product_id = extract_id(rp)
    created["product_id"] = product_id
    log("P1", f"产品经理创建产品「智能影像诊断平台」", rp["success"], f"product_id={product_id}")

    # 1.2 创建项目（关联产品，acl=open确保团队成员可访问）
    r = agent_execute("project_manager", "create_project", {
        "name": f"智能影像诊断平台项目_{TS}",
        "model": "scrum",
        "begin": TODAY,
        "end": NEXT_QUARTER,
        "products": [product_id] if product_id else [],
        "acl": "open"
    })
    project_id = extract_id(r)
    created["project_id"] = project_id
    log("P1", f"项目经理创建项目", r["success"], f"project_id={project_id}")

    # 1.3 创建产品计划
    if product_id:
        r = agent_execute("product_manager", "create_plan", {
            "productID": product_id,
            "title": f"v1.0版本计划_{TS}",
            "begin": TODAY,
            "end": NEXT_QUARTER,
            "desc": "第一版本：完成核心功能开发"
        })
        plan_id = extract_id(r)
        created["plan_id"] = plan_id
        log("P1", f"产品经理创建计划「v1.0版本计划」", r["success"], f"plan_id={plan_id}")

    # 验证：查询产品和项目
    if product_id:
        token = get_token("project_manager")
        if token:
            proj = zentao_get(f"/projects/{project_id}", token)
            opened_by = proj.get("project", {}).get("openedBy", "N/A")
            log("P1", f"验证项目创建者", opened_by == "pm", f"openedBy={opened_by}")



# ============================================================
# Phase 2: 需求梳理（产品经理 pm_sub）
# ============================================================

def phase_2_requirements():
    print("\n" + "=" * 60)
    print("Phase 2: 需求梳理（产品经理 pm_sub）")
    print("=" * 60)

    product_id = created.get("product_id")
    if not product_id:
        print("  [SKIP] 无product_id，跳过")
        return

    # 2.1 产品经理获取产品列表
    r = agent_execute("product_manager", "get_products", {"page": 1, "limit": 50})
    log("P2", "产品经理获取产品列表", r["success"])

    # 2.2 创建需求
    stories = [
        {"title": "用户登录与权限管理模块", "spec": "实现用户注册、登录、角色权限管理，支持LDAP集成", "pri": 1, "estimate": 13},
        {"title": "医疗影像上传与预处理", "spec": "支持DICOM格式上传，自动预处理和格式转换，存储到对象存储", "pri": 1, "estimate": 21},
        {"title": "AI诊断报告自动生成", "spec": "调用AI模型对影像进行分析，生成结构化诊断报告，支持医生审核修改", "pri": 2, "estimate": 34},
        {"title": "数据统计仪表盘", "spec": "展示诊断量、准确率、响应时间等关键指标，支持按时间维度筛选", "pri": 3, "estimate": 8},
    ]

    created["story_ids"] = []
    for story in stories:
        r = agent_execute("product_manager", "create_story", {
            "productID": product_id,
            **story
        })
        sid = extract_id(r)
        if sid:
            created["story_ids"].append(sid)
        log("P2", f"创建需求「{story['title'][:10]}...」", r["success"], f"story_id={sid}")

    # 2.3 验证需求列表
    r = agent_execute("product_manager", "get_stories", {"product_id": product_id, "page": 1, "limit": 50})
    log("P2", "验证需求列表", r["success"],
        f"共{len(r.get('data', {}).get('stories', []))}个需求" if r["success"] else r.get("error", ""))


# ============================================================
# Phase 3: 任务规划与分配（项目经理 pm）
# ============================================================

def phase_3_task_planning():
    print("\n" + "=" * 60)
    print("Phase 3: 任务规划与分配（项目经理 pm）")
    print("=" * 60)

    project_id = created.get("project_id")
    if not project_id:
        print("  [SKIP] 无project_id，跳过")
        return

    # 3.1 创建迭代（hasProduct项目需要传products参数）
    product_id = created.get("product_id")
    r = agent_execute("project_manager", "create_execution", {
        "project": project_id,
        "name": f"Sprint-1_{TS}",
        "begin": TODAY,
        "end": NEXT_MONTH,
        "products": [product_id] if product_id else []
    })
    execution_id = extract_id(r)

    # 执行创建可能返回空（禅道已知问题），回退查询
    if not execution_id:
        token = get_token("project_manager")
        if token:
            data = zentao_get(f"/projects/{project_id}/executions", token)
            execs = data.get("executions", [])
            if execs:
                execution_id = execs[-1].get("id")

    created["execution_id"] = execution_id
    log("P3", f"创建迭代 Sprint-1", execution_id is not None, f"execution_id={execution_id}")

    if not execution_id:
        print("  [SKIP] 无execution_id，无法创建任务")
        return

    # 3.2 创建并分配任务
    tasks_to_create = [
        {"key": "ui_task_id",       "name": "UI界面设计与交互原型",     "type": "design", "assignedTo": "ui_designer", "estimate": 16},
        {"key": "db_task_id",       "name": "数据库设计与建模",         "type": "devel",  "assignedTo": "backend",     "estimate": 12},
        {"key": "api_task_id",      "name": "后端API接口开发",          "type": "devel",  "assignedTo": "backend",     "estimate": 24},
        {"key": "fe_task_id",       "name": "前端页面开发与联调",       "type": "devel",  "assignedTo": "frontend",    "estimate": 20},
        {"key": "testcase_task_id", "name": "编写测试用例",             "type": "test",   "assignedTo": "qa",          "estimate": 8},
        {"key": "inttest_task_id",  "name": "集成测试与回归测试",       "type": "test",   "assignedTo": "qa",          "estimate": 12},
    ]

    for t in tasks_to_create:
        r = agent_execute("project_manager", "create_task", {
            "executionID": execution_id,
            "name": t["name"],
            "type": t["type"],
            "assignedTo": t["assignedTo"],
            "estimate": t["estimate"],
            "pri": 2,
            "estStarted": TODAY,
            "deadline": NEXT_MONTH,
        })
        tid = extract_id(r)
        created[t["key"]] = tid
        log("P3", f"创建任务「{t['name'][:8]}...」→ {t['assignedTo']}", tid is not None,
            f"task_id={tid}")

    # 3.3 验证任务列表，同时回填缺失的task_id
    r = agent_execute("project_manager", "get_tasks", {"execution_id": execution_id, "page": 1, "limit": 50})
    if r["success"]:
        tasks = r.get("data", {}).get("tasks", [])
        log("P3", f"验证任务列表", len(tasks) > 0, f"共{len(tasks)}个任务")
        # 回填：如果创建时没拿到ID，从任务列表中按名称匹配
        name_to_key = {t["name"]: t["key"] for t in tasks_to_create}
        for task in tasks:
            for tname, tkey in name_to_key.items():
                if tname in task.get("name", "") and created.get(tkey) is None:
                    created[tkey] = task.get("id")
                    print(f"    [回填] {tkey}={task.get('id')} (from task list)")
    else:
        log("P3", "验证任务列表", False, r.get("error", ""))



# ============================================================
# Phase 4: UI设计（UI设计师 ui_designer）
# ============================================================

def phase_4_ui_design():
    print("\n" + "=" * 60)
    print("Phase 4: UI设计（UI设计师 ui_designer）")
    print("=" * 60)

    task_id = created.get("ui_task_id")
    if not task_id:
        print("  [SKIP] 无ui_task_id，跳过")
        return

    # 4.1 获取设计任务
    r = agent_execute("ui_designer", "get_design_task", {"task_id": task_id})
    log("P4", "UI设计师获取设计任务", r["success"])

    # 4.2 开始设计（更新状态）
    r = agent_execute("ui_designer", "update_design_task", {
        "task_id": task_id,
        "comment": "开始UI界面设计，预计完成交互原型和视觉稿"
    })
    log("P4", "UI设计师开始设计", r["success"])

    # 4.3 提交设计评审
    r = agent_execute("ui_designer", "submit_design_review", {
        "task_id": task_id,
        "comment": "UI设计初稿完成，提交团队评审。包含：登录页、主界面、影像查看器、报告页面"
    })
    log("P4", "UI设计师提交设计评审", r["success"])

    # 4.4 完成设计
    r = agent_execute("ui_designer", "update_design_status", {
        "task_id": task_id,
        "status": "completed",
        "comment": "设计评审通过，UI设计完成"
    })
    log("P4", "UI设计师完成设计任务", r["success"])


# ============================================================
# Phase 5: 后端开发（后端工程师 backend）
# ============================================================

def phase_5_backend_dev():
    print("\n" + "=" * 60)
    print("Phase 5: 后端开发（后端工程师 backend）")
    print("=" * 60)

    # 5.1 数据库设计任务
    db_task_id = created.get("db_task_id")
    if db_task_id:
        r = agent_execute("backend_engineer", "get_task", {"task_id": db_task_id})
        log("P5", "后端获取数据库设计任务", r["success"])

        r = agent_execute("backend_engineer", "start_task", {"task_id": db_task_id})
        log("P5", "后端开始数据库设计", r["success"])

        r = agent_execute("backend_engineer", "finish_task", {
            "task_id": db_task_id,
            "currentConsumed": 12,
            "comment": "数据库设计完成：用户表、影像表、报告表、权限表等核心表结构"
        })
        log("P5", "后端完成数据库设计", r["success"])
    else:
        print("  [SKIP] 无db_task_id")

    # 5.2 API开发任务
    api_task_id = created.get("api_task_id")
    if api_task_id:
        r = agent_execute("backend_engineer", "get_task", {"task_id": api_task_id})
        log("P5", "后端获取API开发任务", r["success"])

        r = agent_execute("backend_engineer", "start_task", {"task_id": api_task_id})
        log("P5", "后端开始API开发", r["success"])

        r = agent_execute("backend_engineer", "finish_task", {
            "task_id": api_task_id,
            "currentConsumed": 24,
            "comment": "后端API开发完成：用户认证、影像上传、AI诊断、报告生成等接口"
        })
        log("P5", "后端完成API开发", r["success"])
    else:
        print("  [SKIP] 无api_task_id")


# ============================================================
# Phase 6: 前端开发（前端工程师 frontend）
# ============================================================

def phase_6_frontend_dev():
    print("\n" + "=" * 60)
    print("Phase 6: 前端开发（前端工程师 frontend）")
    print("=" * 60)

    fe_task_id = created.get("fe_task_id")
    if not fe_task_id:
        print("  [SKIP] 无fe_task_id")
        return

    r = agent_execute("frontend_engineer", "get_task", {"task_id": fe_task_id})
    log("P6", "前端获取页面开发任务", r["success"])

    r = agent_execute("frontend_engineer", "start_task", {"task_id": fe_task_id})
    log("P6", "前端开始页面开发", r["success"])

    r = agent_execute("frontend_engineer", "finish_task", {
        "task_id": fe_task_id,
        "currentConsumed": 20,
        "comment": "前端开发完成：登录页、影像上传、查看器、报告页面、仪表盘"
    })
    log("P6", "前端完成页面开发", r["success"])



# ============================================================
# Phase 7: 测试阶段（测试工程师 qa）
# ============================================================

def phase_7_testing():
    print("\n" + "=" * 60)
    print("Phase 7: 测试阶段（测试工程师 qa）")
    print("=" * 60)

    product_id = created.get("product_id")
    execution_id = created.get("execution_id")

    # 7.1 创建测试任务
    if execution_id:
        r = agent_execute("test_engineer", "create_test_task", {
            "execution_id": execution_id,
            "name": f"智能影像平台v1.0集成测试_{TS}",
            "build": "trunk"
        })
        log("P7", "测试工程师创建测试任务", r["success"])

    # 7.2 测试发现Bug1 - 后端接口问题
    if product_id:
        r = agent_execute("test_engineer", "create_bug", {
            "productID": product_id,
            "title": f"登录接口在并发场景下返回500_{TS}",
            "severity": 2,
            "pri": 1,
            "steps": "1. 使用JMeter模拟50并发登录\n2. 约10%请求返回500\n3. 查看日志发现数据库连接池耗尽",
            "openedBuild": ["trunk"],
            "assignedTo": "backend"
        })
        bug1_id = extract_id(r)
        created["bug1_id"] = bug1_id
        log("P7", "测试发现Bug「登录接口并发500」→ backend", r["success"], f"bug_id={bug1_id}")

        # 7.3 测试发现Bug2 - 前端样式问题
        r = agent_execute("test_engineer", "create_bug", {
            "productID": product_id,
            "title": f"影像查看器在Safari浏览器下样式错位_{TS}",
            "severity": 3,
            "pri": 2,
            "steps": "1. 使用Safari 17打开影像查看器\n2. 工具栏按钮重叠\n3. 缩放滑块无法拖动",
            "openedBuild": ["trunk"],
            "assignedTo": "frontend"
        })
        bug2_id = extract_id(r)
        created["bug2_id"] = bug2_id
        log("P7", "测试发现Bug「Safari样式错位」→ frontend", r["success"], f"bug_id={bug2_id}")

    # 7.4 后端修复Bug1
    bug1_id = created.get("bug1_id")
    if bug1_id:
        r = agent_execute("backend_engineer", "resolve_bug", {
            "bug_id": bug1_id,
            "resolution": "fixed",
            "comment": "已优化数据库连接池配置，增加最大连接数到100，添加连接超时重试"
        })
        log("P7", "后端修复Bug「登录接口并发500」", r["success"])

    # 7.5 前端修复Bug2
    bug2_id = created.get("bug2_id")
    if bug2_id:
        r = agent_execute("frontend_engineer", "resolve_bug", {
            "bug_id": bug2_id,
            "resolution": "fixed",
            "comment": "已修复Safari兼容性问题，使用标准CSS替代webkit前缀属性"
        })
        log("P7", "前端修复Bug「Safari样式错位」", r["success"])

    # 7.6 测试验证Bug
    if bug1_id:
        r = agent_execute("test_engineer", "verify_bug", {
            "bug_id": bug1_id,
            "comment": "回归测试通过，并发场景下登录接口稳定"
        })
        log("P7", "测试验证Bug1已修复", r["success"])

    if bug2_id:
        r = agent_execute("test_engineer", "verify_bug", {
            "bug_id": bug2_id,
            "comment": "Safari浏览器下样式显示正常"
        })
        log("P7", "测试验证Bug2已修复", r["success"])

    # 7.7 验证Bug归属
    token = get_token("project_manager")
    if token and bug1_id:
        bug_data = zentao_get(f"/bugs/{bug1_id}", token)
        bug = bug_data.get("bug", {})
        log("P7", f"验证Bug1创建者=qa", bug.get("openedBy") == "qa",
            f"openedBy={bug.get('openedBy', 'N/A')}")


# ============================================================
# Phase 8: 部署与验收
# ============================================================

def phase_8_deployment():
    print("\n" + "=" * 60)
    print("Phase 8: 部署与验收")
    print("=" * 60)

    execution_id = created.get("execution_id")
    product_id = created.get("product_id")

    if not execution_id:
        print("  [SKIP] 无execution_id")
        return

    # 8.1 项目经理创建部署相关任务
    deploy_tasks = [
        {"key": "deploy_doc_task_id", "name": "编写部署文档与运维手册", "type": "misc", "assignedTo": "backend", "estimate": 8},
        {"key": "deploy_test_task_id", "name": "部署测试与验收", "type": "test", "assignedTo": "qa", "estimate": 6},
    ]

    for t in deploy_tasks:
        r = agent_execute("project_manager", "create_task", {
            "executionID": execution_id,
            "name": t["name"],
            "type": t["type"],
            "assignedTo": t["assignedTo"],
            "estimate": t["estimate"],
            "pri": 1,
        })
        tid = extract_id(r)
        created[t["key"]] = tid
        log("P8", f"PM创建任务「{t['name'][:8]}...」→ {t['assignedTo']}", r["success"],
            f"task_id={tid}")

    # 8.2 后端完成部署文档
    doc_task_id = created.get("deploy_doc_task_id")
    if doc_task_id:
        r = agent_execute("backend_engineer", "start_task", {"task_id": doc_task_id})
        log("P8", "后端开始编写部署文档", r["success"])

        r = agent_execute("backend_engineer", "finish_task", {
            "task_id": doc_task_id,
            "currentConsumed": 8,
            "comment": "部署文档完成：Docker部署方案、环境配置、数据库迁移脚本、监控配置"
        })
        log("P8", "后端完成部署文档", r["success"])

    # 8.3 测试工程师进行部署测试
    if execution_id:
        r = agent_execute("test_engineer", "create_test_task", {
            "execution_id": execution_id,
            "name": f"部署验证测试_{TS}",
            "build": "trunk"
        })
        log("P8", "测试创建部署验证测试任务", r["success"])

    # 8.4 生成测试报告
    if execution_id and product_id:
        r = agent_execute("test_engineer", "generate_test_report", {
            "execution_id": execution_id,
            "product_id": product_id,
            "timestamp": datetime.now().isoformat()
        })
        log("P8", "测试生成部署测试报告", r["success"])



# ============================================================
# Phase 9: 项目收尾
# ============================================================

def phase_9_completion():
    print("\n" + "=" * 60)
    print("Phase 9: 项目收尾")
    print("=" * 60)

    execution_id = created.get("execution_id")
    product_id = created.get("product_id")

    # 9.1 项目经理检查所有任务状态
    if execution_id:
        r = agent_execute("project_manager", "get_tasks", {
            "execution_id": execution_id,
            "page": 1,
            "limit": 50
        })
        if r["success"]:
            tasks = r.get("data", {}).get("tasks", [])
            done_count = sum(1 for t in tasks if t.get("status") == "done")
            total = len(tasks)
            log("P9", f"PM检查任务完成情况", True, f"完成{done_count}/{total}")
        else:
            log("P9", "PM检查任务完成情况", False, r.get("error", ""))

    # 9.2 生成最终测试报告
    if execution_id and product_id:
        r = agent_execute("test_engineer", "generate_test_report", {
            "execution_id": execution_id,
            "product_id": product_id,
            "timestamp": datetime.now().isoformat()
        })
        if r["success"]:
            report = r.get("data", {})
            log("P9", "测试生成最终报告", True,
                f"任务数={report.get('total_tasks', 0)}, Bug数={report.get('total_bugs', 0)}")
        else:
            log("P9", "测试生成最终报告", False, r.get("error", ""))

    # 9.3 验证各Agent操作归属
    token = get_token("project_manager")
    if token:
        # 验证产品创建者
        if product_id:
            data = zentao_get(f"/products", token)
            products = data.get("products", [])
            our_product = next((p for p in products if p.get("id") == product_id), {})
            created_by = our_product.get("createdBy", "N/A")
            log("P9", f"验证产品创建者=pm_sub", created_by == "pm_sub", f"createdBy={created_by}")

        # 验证Bug创建者
        bug1_id = created.get("bug1_id")
        if bug1_id:
            bug_data = zentao_get(f"/bugs/{bug1_id}", token)
            bug = bug_data.get("bug", {})
            log("P9", f"验证Bug创建者=qa", bug.get("openedBy") == "qa",
                f"openedBy={bug.get('openedBy', 'N/A')}")


# ============================================================
# 汇总报告
# ============================================================

def print_summary():
    print("\n" + "=" * 70)
    print("E2E 项目生命周期测试汇总")
    print("=" * 70)

    passed = sum(1 for r in results if r["ok"])
    failed = sum(1 for r in results if not r["ok"])
    total = len(results)
    rate = (passed / total * 100) if total > 0 else 0

    print(f"\n总计: {total} 个测试")
    print(f"通过: {passed} 个")
    print(f"失败: {failed} 个")
    print(f"通过率: {rate:.1f}%")

    # 按阶段统计
    print("\n--- 各阶段统计 ---")
    phases = {}
    for r in results:
        p = r["phase"]
        phases.setdefault(p, {"pass": 0, "fail": 0})
        if r["ok"]:
            phases[p]["pass"] += 1
        else:
            phases[p]["fail"] += 1

    phase_names = {
        "P1": "项目初始化", "P2": "需求梳理", "P3": "任务规划",
        "P4": "UI设计", "P5": "后端开发", "P6": "前端开发",
        "P7": "测试阶段", "P8": "部署验收", "P9": "项目收尾"
    }
    for p, stats in phases.items():
        name = phase_names.get(p, p)
        total_p = stats["pass"] + stats["fail"]
        print(f"  {p} {name}: {stats['pass']}/{total_p} 通过")

    # 各Agent操作统计
    print("\n--- 各Agent操作统计 ---")
    agent_names = {
        "project_manager": "项目经理(pm)",
        "product_manager": "产品经理(pm_sub)",
        "frontend_engineer": "前端工程师(frontend)",
        "backend_engineer": "后端工程师(backend)",
        "ui_designer": "UI设计师(ui_designer)",
        "test_engineer": "测试工程师(qa)",
    }
    for agent, stats in agent_stats.items():
        name = agent_names.get(agent, agent)
        print(f"  {name}: {stats['total']}次操作, 成功{stats['success']}次, 失败{stats['fail']}次")

    # 创建的资源
    print(f"\n--- 创建的资源 ---")
    print(f"  {json.dumps(created, ensure_ascii=False, indent=4)}")

    # 失败的测试
    if failed > 0:
        print(f"\n--- 失败的测试 ---")
        for r in results:
            if not r["ok"]:
                d = f" | {r['detail']}" if r["detail"] else ""
                print(f"  [{r['phase']}] {r['desc']}{d}")


# ============================================================
# 主函数
# ============================================================

def main():
    print("=" * 70)
    print("E2E 项目生命周期集成测试")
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

    # 执行9个阶段
    phase_1_project_init()
    phase_2_requirements()
    phase_3_task_planning()
    phase_4_ui_design()
    phase_5_backend_dev()
    phase_6_frontend_dev()
    phase_7_testing()
    phase_8_deployment()
    phase_9_completion()

    # 汇总
    print_summary()

    failed = sum(1 for r in results if not r["ok"])
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
