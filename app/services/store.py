"""持久化存储服务：JSON 文件存储 POI、讲解词、知识库条目、系统日志。

所有数据存储在 storage/ 目录下，线程安全。
启动时自动初始化默认数据。
"""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.config import STORAGE_DIR

# ---- 文件路径 ----
POIS_FILE = STORAGE_DIR / "pois.json"
SCRIPTS_FILE = STORAGE_DIR / "scripts.json"
KNOWLEDGE_FILE = STORAGE_DIR / "managed_knowledge.json"
SENSITIVE_FILE = STORAGE_DIR / "sensitive_replies.json"
LOGS_FILE = STORAGE_DIR / "system_logs.json"
ROBOT_STATE_FILE = STORAGE_DIR / "robot_state.json"

STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# ---- 线程锁 ----
_lock = threading.RLock()

# ---- 默认数据 ----

DEFAULT_POIS = [
    {
        "id": "welcome",
        "name": "欢迎语",
        "type": "text",
        "content": "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，接下来将为您介绍公司的基本情况、业务范围和典型项目案例。",
        "motion": "stand",
    },
    {
        "id": "company_intro",
        "name": "公司简介",
        "type": "knowledge",
        "file": "company_intro.md",
        "title": "公司简介",
        "fallback": "请介绍黑龙江大数据产业发展有限公司的公司简介。",
        "motion": "turn_right",
    },
    {
        "id": "business_scope",
        "name": "业务范围",
        "type": "knowledge",
        "file": "products.md",
        "title": "业务范围",
        "fallback": "请介绍公司的主要业务范围。",
        "motion": "forward",
    },
    {
        "id": "ai_application",
        "name": "AI 应用",
        "type": "speech",
        "file": "ai_application.txt",
        "motion": "wave",
        "post_motion": "turn_left",
    },
    {
        "id": "project_cases",
        "name": "项目案例",
        "type": "knowledge",
        "file": "project_cases.md",
        "title": "项目案例",
        "fallback": "请介绍公司的典型项目案例。",
        "motion": "turn_right",
    },
    {
        "id": "goodbye",
        "name": "结束语",
        "type": "text",
        "content": "本次导览到这里就结束了，感谢您来到黑龙江大数据产业发展有限公司。欢迎您继续了解我们的数字化、智能化解决方案。",
        "post_motion": "stand",
    },
]

DEFAULT_SCRIPTS = {
    "welcome": {
        "fixed": "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，接下来将为您介绍公司的基本情况、业务范围和典型项目案例。",
        "offline": "",
        "ai_prompt": "请用展厅导览口吻，生成一段欢迎来到黑龙江大数据产业发展有限公司的欢迎语。",
    },
    "company_intro": {
        "fixed": "",
        "offline": "",
        "ai_prompt": "请介绍黑龙江大数据产业发展有限公司的公司简介。",
    },
    "business_scope": {
        "fixed": "",
        "offline": "",
        "ai_prompt": "请介绍公司的主要业务范围。",
    },
    "ai_application": {
        "fixed": "",
        "offline": "",
        "ai_prompt": "请重点介绍公司的 AI 应用相关业务。",
    },
    "project_cases": {
        "fixed": "",
        "offline": "",
        "ai_prompt": "请介绍公司的典型项目案例。",
    },
    "goodbye": {
        "fixed": "本次导览到这里就结束了，感谢您来到黑龙江大数据产业发展有限公司。欢迎您继续了解我们的数字化、智能化解决方案。",
        "offline": "",
        "ai_prompt": "请生成一段简短礼貌的导览结束语。",
    },
}

DEFAULT_KNOWLEDGE = [
    {
        "id": "kb_001",
        "category": "company",
        "title": "公司简介",
        "content": "黑龙江大数据产业发展有限公司成立于2017年，是黑龙江省建设投资集团旗下专注于大数据与人工智能的科技型企业。",
        "enabled": True,
    },
    {
        "id": "kb_002",
        "category": "faq",
        "title": "公司主要做什么？",
        "content": "公司主要提供AI应用、系统集成、云计算、信创、智慧城市等数字化解决方案。",
        "enabled": True,
    },
]

DEFAULT_SENSITIVE = [
    {
        "id": "sen_001",
        "keywords": "价格,多少钱,报价,收费,费用",
        "reply": "关于具体价格和收费方案，建议您联系我们的商务人员获取详细报价。",
        "enabled": True,
    },
    {
        "id": "sen_002",
        "keywords": "工资,薪水,人事,薪酬",
        "reply": "关于人事薪酬相关信息，属于公司内部信息，不便对外透露。",
        "enabled": True,
    },
    {
        "id": "sen_003",
        "keywords": "密码,账号,安全架构,漏洞",
        "reply": "关于信息安全方面的技术细节，不便对外公开，感谢您的理解。",
        "enabled": True,
    },
]


# ======================== 读写工具 ========================

def _read_json(path: Path, default: Any = None) -> Any:
    """读取 JSON 文件，不存在时返回默认值。"""
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def _write_json(path: Path, data: Any) -> None:
    """原子写入 JSON 文件（先写临时文件再 rename）。"""
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _init_if_missing(path: Path, default: Any) -> Any:
    """文件不存在时写入默认数据，返回当前数据。"""
    if not path.exists():
        _write_json(path, default)
        return default
    data = _read_json(path)
    if data is None:
        _write_json(path, default)
        return default
    return data


# ======================== POI 点位 ========================

def get_pois() -> list:
    """获取所有 POI 点位。"""
    with _lock:
        return _init_if_missing(POIS_FILE, DEFAULT_POIS)


def save_pois(pois: list) -> None:
    """保存 POI 点位列表。"""
    with _lock:
        _write_json(POIS_FILE, pois)


def add_poi(poi: dict) -> dict:
    """新增一个 POI 点位，自动生成 ID。"""
    with _lock:
        pois = get_pois()
        # 生成 ID
        max_id = 0
        for p in pois:
            pid = p.get("id", "")
            if pid.startswith("poi_"):
                try:
                    num = int(pid.split("_")[1])
                    max_id = max(max_id, num)
                except ValueError:
                    pass
        new_id = f"poi_{max_id + 1}"
        poi["id"] = new_id
        # 设置默认值
        poi.setdefault("name", f"点位 {max_id + 1}")
        poi.setdefault("type", "text")
        poi.setdefault("content", "")
        pois.append(poi)
        _write_json(POIS_FILE, pois)
        # 同时创建对应的讲解词
        scripts = get_scripts()
        scripts[new_id] = {"fixed": poi.get("content", ""), "offline": "", "ai_prompt": ""}
        _write_json(SCRIPTS_FILE, scripts)
        return poi


def update_poi(poi_id: str, poi: dict) -> dict | None:
    """更新 POI 点位。返回更新后的点位，不存在返回 None。"""
    with _lock:
        pois = get_pois()
        for i, p in enumerate(pois):
            if p.get("id") == poi_id:
                p.update({k: v for k, v in poi.items() if k != "id"})
                pois[i] = p
                _write_json(POIS_FILE, pois)
                return p
        return None


def delete_poi(poi_id: str) -> bool:
    """删除 POI 点位。返回是否成功。"""
    with _lock:
        pois = get_pois()
        new_pois = [p for p in pois if p.get("id") != poi_id]
        if len(new_pois) == len(pois):
            return False
        _write_json(POIS_FILE, new_pois)
        # 同时删除讲解词
        scripts = get_scripts()
        scripts.pop(poi_id, None)
        _write_json(SCRIPTS_FILE, scripts)
        return True


def get_poi(poi_id: str) -> dict | None:
    """获取单个 POI 点位。"""
    pois = get_pois()
    for p in pois:
        if p.get("id") == poi_id:
            return p
    return None


# ======================== 讲解词 ========================

def get_scripts() -> dict:
    """获取所有讲解词配置。{poi_id: {fixed, offline, ai_prompt}}"""
    with _lock:
        return _init_if_missing(SCRIPTS_FILE, DEFAULT_SCRIPTS)


def get_script(poi_id: str) -> dict | None:
    """获取单个点位的讲解词。"""
    scripts = get_scripts()
    return scripts.get(poi_id)


def save_script(poi_id: str, script: dict) -> None:
    """保存单个点位的讲解词。"""
    with _lock:
        scripts = get_scripts()
        scripts[poi_id] = script
        _write_json(SCRIPTS_FILE, scripts)


# ======================== 知识库 ========================

def get_knowledge_items(category: str | None = None) -> list:
    """获取知识库条目，可按分类过滤（company/faq/forbidden）。"""
    with _lock:
        items = _init_if_missing(KNOWLEDGE_FILE, DEFAULT_KNOWLEDGE)
        if category:
            return [it for it in items if it.get("category") == category]
        return items


def add_knowledge_item(item: dict) -> dict:
    """新增知识库条目。"""
    with _lock:
        items = get_knowledge_items()
        max_id = 0
        for it in items:
            kid = it.get("id", "")
            if kid.startswith("kb_"):
                try:
                    num = int(kid.split("_")[1])
                    max_id = max(max_id, num)
                except ValueError:
                    pass
        item["id"] = f"kb_{max_id + 1:03d}"
        item.setdefault("category", "faq")
        item.setdefault("title", "")
        item.setdefault("content", "")
        item.setdefault("enabled", True)
        items.append(item)
        _write_json(KNOWLEDGE_FILE, items)
        return item


def update_knowledge_item(item_id: str, item: dict) -> dict | None:
    """更新知识库条目。"""
    with _lock:
        items = get_knowledge_items()
        for i, it in enumerate(items):
            if it.get("id") == item_id:
                it.update({k: v for k, v in item.items() if k != "id"})
                items[i] = it
                _write_json(KNOWLEDGE_FILE, items)
                return it
        return None


def delete_knowledge_item(item_id: str) -> bool:
    """删除知识库条目。"""
    with _lock:
        items = get_knowledge_items()
        new_items = [it for it in items if it.get("id") != item_id]
        if len(new_items) == len(items):
            return False
        _write_json(KNOWLEDGE_FILE, new_items)
        return True


# ======================== 敏感问题固定回复 ========================

def get_sensitive_replies() -> list:
    """获取敏感问题固定回复列表。"""
    with _lock:
        return _init_if_missing(SENSITIVE_FILE, DEFAULT_SENSITIVE)


def add_sensitive_reply(item: dict) -> dict:
    """新增敏感回复。"""
    with _lock:
        items = get_sensitive_replies()
        max_id = 0
        for it in items:
            sid = it.get("id", "")
            if sid.startswith("sen_"):
                try:
                    num = int(sid.split("_")[1])
                    max_id = max(max_id, num)
                except ValueError:
                    pass
        item["id"] = f"sen_{max_id + 1:03d}"
        item.setdefault("keywords", "")
        item.setdefault("reply", "")
        item.setdefault("enabled", True)
        items.append(item)
        _write_json(SENSITIVE_FILE, items)
        return item


def update_sensitive_reply(item_id: str, item: dict) -> dict | None:
    """更新敏感回复。"""
    with _lock:
        items = get_sensitive_replies()
        for i, it in enumerate(items):
            if it.get("id") == item_id:
                it.update({k: v for k, v in item.items() if k != "id"})
                items[i] = it
                _write_json(SENSITIVE_FILE, items)
                return it
        return None


def delete_sensitive_reply(item_id: str) -> bool:
    """删除敏感回复。"""
    with _lock:
        items = get_sensitive_replies()
        new_items = [it for it in items if it.get("id") != item_id]
        if len(new_items) == len(items):
            return False
        _write_json(SENSITIVE_FILE, new_items)
        return True


# ======================== 系统日志 ========================

MAX_LOGS_PER_TYPE = 500

def add_log(log_type: str, content: str, level: str = "info") -> None:
    """添加一条系统日志。
    
    log_type: tour/qa/motion/error/system
    """
    with _lock:
        logs = _read_json(LOGS_FILE, {"tour": [], "qa": [], "motion": [], "error": [], "system": []})
        if log_type not in logs:
            logs[log_type] = []
        
        entry = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "level": level,
            "content": content,
        }
        logs[log_type].append(entry)
        
        # 限制日志数量
        if len(logs[log_type]) > MAX_LOGS_PER_TYPE:
            logs[log_type] = logs[log_type][-MAX_LOGS_PER_TYPE:]
        
        _write_json(LOGS_FILE, logs)
    
    # 也写入传统日志文件（兼容旧接口）
    try:
        old_log = STORAGE_DIR / "logs" / f"{log_type}_log.txt"
        old_log.parent.mkdir(parents=True, exist_ok=True)
        with open(old_log, "a", encoding="utf-8") as f:
            f.write(f"[{entry['time']}] {entry['content']}\n")
    except (PermissionError, OSError):
        pass


def get_logs(log_type: str | None = None, limit: int = 100) -> dict:
    """获取系统日志。log_type 为空时返回所有类型。"""
    with _lock:
        logs = _read_json(LOGS_FILE, {"tour": [], "qa": [], "motion": [], "error": [], "system": []})
    
    if log_type and log_type in logs:
        entries = logs[log_type][-limit:]
        return {log_type: list(reversed(entries))}
    elif log_type:
        return {log_type: []}
    
    result = {}
    for k, v in logs.items():
        result[k] = list(reversed(v[-limit:]))
    return result


def clear_logs(log_type: str | None = None) -> None:
    """清除日志。log_type 为空则清除所有。"""
    with _lock:
        if log_type:
            logs = _read_json(LOGS_FILE, {"tour": [], "qa": [], "motion": [], "error": [], "system": []})
            if log_type in logs:
                logs[log_type] = []
            _write_json(LOGS_FILE, logs)
        else:
            _write_json(LOGS_FILE, {"tour": [], "qa": [], "motion": [], "error": [], "system": []})


# ======================== 机器人状态 ========================

def get_robot_state() -> dict:
    """获取机器人状态。"""
    with _lock:
        default = {
            "mode": "simulated",
            "motionEnabled": os.getenv("ENABLE_MOTION", "0") == "1",
            "lastMotion": "",
            "lastMotionSuccess": False,
            "lastMotionTime": "",
            "connected": False,
        }
        return _read_json(ROBOT_STATE_FILE, default)


def update_robot_state(state: dict) -> None:
    """更新机器人状态。"""
    with _lock:
        current = get_robot_state()
        current.update(state)
        _write_json(ROBOT_STATE_FILE, current)


def set_robot_mode(mode: str) -> None:
    """设置机器人模式: simulated 或 real。"""
    update_robot_state({"mode": mode})