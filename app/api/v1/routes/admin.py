"""展厅交付版后台管理 API 路由。

提供：
- POI 点位 CRUD
- 讲解词管理
- 知识库管理（公司资料、FAQ、敏感问题回复）
- 运行日志查询
- 机器人状态查询
- 一键急停
"""
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, HTTPException, Request

from app.services.store import (
    get_pois,
    add_poi,
    update_poi,
    delete_poi,
    get_poi,
    get_scripts,
    get_script,
    save_script,
    get_knowledge_items,
    add_knowledge_item,
    update_knowledge_item,
    delete_knowledge_item,
    get_sensitive_replies,
    add_sensitive_reply,
    update_sensitive_reply,
    delete_sensitive_reply,
    get_logs,
    clear_logs,
    add_log,
    get_robot_state,
    update_robot_state,
    set_robot_mode,
)
from app.services.robot import (
    execute_motion,
    get_motion_list,
    is_available as robot_available,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

# ======================== POI 点位管理 ========================


@router.get("/pois")
def list_pois():
    """获取所有导览点位。"""
    pois = get_pois()
    scripts = get_scripts()
    # 附加讲解词信息
    for p in pois:
        pid = p.get("id", "")
        if pid in scripts:
            p["scripts"] = scripts[pid]
        else:
            p["scripts"] = {"fixed": "", "offline": "", "ai_prompt": ""}
    return {"pois": pois, "total": len(pois)}


@router.post("/pois")
def create_poi(body: dict):
    """新增导览点位。"""
    required = ["name"]
    for field in required:
        if field not in body or not body[field]:
            raise HTTPException(status_code=400, detail=f"缺少必要字段: {field}")

    poi = add_poi(body)
    add_log("system", f"新增导览点位: {poi['name']} (ID: {poi['id']})")
    return {"success": True, "poi": poi}


@router.put("/pois/{poi_id}")
def edit_poi(poi_id: str, body: dict):
    """编辑导览点位。"""
    existing = get_poi(poi_id)
    if not existing:
        raise HTTPException(status_code=404, detail="点位不存在")

    updated = update_poi(poi_id, body)
    if updated is None:
        raise HTTPException(status_code=404, detail="更新失败")
    
    add_log("system", f"编辑导览点位: {updated.get('name', poi_id)}")
    return {"success": True, "poi": updated}


@router.delete("/pois/{poi_id}")
def remove_poi(poi_id: str):
    """删除导览点位。"""
    ok = delete_poi(poi_id)
    if not ok:
        raise HTTPException(status_code=404, detail="点位不存在")

    add_log("system", f"删除导览点位: {poi_id}")
    return {"success": True}


# ======================== 讲解词管理 ========================


@router.get("/pois/{poi_id}/script")
def get_poi_script(poi_id: str):
    """获取某个点位的讲解词配置。"""
    script = get_script(poi_id)
    if script is None:
        raise HTTPException(status_code=404, detail="点位不存在或未配置讲解词")
    return {"poiId": poi_id, "script": script}


@router.put("/pois/{poi_id}/script")
def update_poi_script(poi_id: str, body: dict):
    """更新某个点位的讲解词配置。"""
    existing = get_poi(poi_id)
    if not existing:
        raise HTTPException(status_code=404, detail="点位不存在")

    script = {
        "fixed": body.get("fixed", ""),
        "offline": body.get("offline", ""),
        "ai_prompt": body.get("ai_prompt", ""),
    }
    save_script(poi_id, script)
    add_log("system", f"更新讲解词: {existing.get('name', poi_id)}")
    return {"success": True, "poiId": poi_id, "script": script}


# ======================== 知识库管理 ========================


@router.get("/knowledge")
def list_knowledge(category: Optional[str] = None):
    """获取知识库条目。category: company/faq/forbidden，不传则返回全部。"""
    items = get_knowledge_items(category)
    return {"items": items, "total": len(items)}


@router.post("/knowledge")
def create_knowledge(body: dict):
    """新增知识库条目。"""
    if not body.get("title") or not body.get("content"):
        raise HTTPException(status_code=400, detail="标题和内容不能为空")

    item = add_knowledge_item(body)
    add_log("system", f"新增知识库条目: {item['title']}")
    return {"success": True, "item": item}


@router.put("/knowledge/{item_id}")
def edit_knowledge(item_id: str, body: dict):
    """编辑知识库条目。"""
    updated = update_knowledge_item(item_id, body)
    if not updated:
        raise HTTPException(status_code=404, detail="条目不存在")

    add_log("system", f"编辑知识库条目: {updated.get('title', item_id)}")
    return {"success": True, "item": updated}


@router.delete("/knowledge/{item_id}")
def remove_knowledge(item_id: str):
    """删除知识库条目。"""
    ok = delete_knowledge_item(item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="条目不存在")

    add_log("system", f"删除知识库条目: {item_id}")
    return {"success": True}


# ======================== 敏感问题管理 ========================


@router.get("/sensitive-replies")
def list_sensitive():
    """获取敏感问题固定回复列表。"""
    items = get_sensitive_replies()
    return {"items": items, "total": len(items)}


@router.post("/sensitive-replies")
def create_sensitive(body: dict):
    """新增敏感回复。"""
    if not body.get("keywords") or not body.get("reply"):
        raise HTTPException(status_code=400, detail="关键词和回复内容不能为空")

    item = add_sensitive_reply(body)
    add_log("system", f"新增敏感回复: {item['keywords']}")
    return {"success": True, "item": item}


@router.put("/sensitive-replies/{item_id}")
def edit_sensitive(item_id: str, body: dict):
    """编辑敏感回复。"""
    updated = update_sensitive_reply(item_id, body)
    if not updated:
        raise HTTPException(status_code=404, detail="条目不存在")

    add_log("system", f"编辑敏感回复: {updated.get('keywords', item_id)}")
    return {"success": True, "item": updated}


@router.delete("/sensitive-replies/{item_id}")
def remove_sensitive(item_id: str):
    """删除敏感回复。"""
    ok = delete_sensitive_reply(item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="条目不存在")

    add_log("system", f"删除敏感回复: {item_id}")
    return {"success": True}


# ======================== 运行日志 ========================


@router.get("/logs")
def view_logs(log_type: Optional[str] = None, limit: int = 100):
    """获取运行日志。
    
    参数:
    - log_type: tour/qa/motion/error/system，不传返回全部
    - limit: 每种类型最多返回条数
    """
    logs = get_logs(log_type, min(limit, 500))
    return {"logs": logs, "filters": ["tour", "qa", "motion", "error", "system"]}


@router.delete("/logs")
def wipe_logs(log_type: Optional[str] = None):
    """清除日志。log_type 为空则清除全部。"""
    clear_logs(log_type)
    add_log("system", "日志已清除")
    return {"success": True}


# ======================== 机器人状态 ========================


@router.get("/robot/status")
def view_robot_status():
    """获取机器人详细状态。"""
    state = get_robot_state()
    # 补充实时连接状态
    state["connected"] = robot_available()
    state["motions"] = get_motion_list()
    return state


@router.put("/robot/mode")
def change_robot_mode(body: dict):
    """切换机器人模式: simulated / real。"""
    mode = body.get("mode", "")
    if mode not in ("simulated", "real"):
        raise HTTPException(status_code=400, detail="模式必须是 simulated 或 real")
    
    set_robot_mode(mode)
    add_log("system", f"机器人模式切换为: {mode}")
    return {"success": True, "mode": mode}


@router.put("/robot/motion-toggle")
def toggle_motion(body: dict):
    """开关动作联动。"""
    enabled = body.get("enabled", False)
    update_robot_state({"motionEnabled": enabled})
    add_log("system", f"动作联动已{'开启' if enabled else '关闭'}")
    return {"success": True, "motionEnabled": enabled}


# ======================== 一键急停 ========================


@router.post("/emergency-stop")
def emergency_stop():
    """一键急停：停止所有导览播放和机器人运动。"""
    import threading

    # 1. 停止导览播放
    try:
        from app.services.guide import stop as guide_stop
        guide_stop()
    except Exception as e:
        add_log("error", f"急停 - 导览停止失败: {e}", "error")

    # 2. 停止机器人运动
    try:
        result = execute_motion("stop")
        update_robot_state({
            "lastMotion": "stop",
            "lastMotionSuccess": result.get("success", False),
            "lastMotionTime": __import__("datetime").datetime.now().strftime("%H:%M:%S"),
        })
    except Exception as e:
        add_log("error", f"急停 - 机器人停止失败: {e}", "error")

    # 3. 广播急停事件
    try:
        from app.main import broadcast
        broadcast("emergency_stop", {
            "message": "紧急停止已触发",
            "time": __import__("datetime").datetime.now().strftime("%H:%M:%S"),
        })
    except Exception:
        pass

    add_log("system", "⚠️ 一键急停已触发", "warning")
    return {"success": True, "message": "紧急停止已触发，所有导览和机器人动作已中止"}


# ======================== 仪表盘概览 ========================


@router.get("/dashboard")
def dashboard():
    """后台仪表盘概览数据。"""
    pois = get_pois()
    knowledge = get_knowledge_items()
    sensitive = get_sensitive_replies()
    robot_state = get_robot_state()
    robot_state["connected"] = robot_available()

    logs = get_logs(limit=5)

    return {
        "poiCount": len(pois),
        "knowledgeCount": len(knowledge),
        "sensitiveCount": len(sensitive),
        "robot": robot_state,
        "recentLogs": logs,
    }