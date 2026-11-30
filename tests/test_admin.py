"""测试展厅交付版后台管理 API。

覆盖：
- POI 点位 CRUD
- 讲解词管理
- 知识库管理
- 敏感问题回复管理
- 运行日志
- 机器人状态
- 一键急停
- 仪表盘概览
"""

import pytest
import json
from pathlib import Path


# ======================== POI 点位管理 ========================

class TestPoiCRUD:
    """点位增删改查。"""

    def test_list_pois(self, client):
        """列出现有点位（默认 6 个）。"""
        resp = client.get("/api/v1/admin/pois")
        assert resp.status_code == 200
        data = resp.json()
        assert "pois" in data
        assert "total" in data
        assert data["total"] >= 6
        # 每个点位应附加讲解词
        for p in data["pois"]:
            assert "scripts" in p
            assert "fixed" in p["scripts"]
            assert "offline" in p["scripts"]
            assert "ai_prompt" in p["scripts"]

    def test_create_poi(self, client):
        """新增点位。"""
        resp = client.post("/api/v1/admin/pois", json={
            "name": "测试点位",
            "type": "text",
            "content": "这是测试内容",
            "motion": "wave",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        poi = data["poi"]
        assert poi["name"] == "测试点位"
        assert poi["type"] == "text"
        assert "poi_" in poi["id"]
        assert poi["content"] == "这是测试内容"
        assert poi["motion"] == "wave"

    def test_create_poi_missing_name(self, client):
        """缺少名称应返回 400。"""
        resp = client.post("/api/v1/admin/pois", json={"type": "text"})
        assert resp.status_code == 400

    def test_update_poi(self, client):
        """更新点位信息。"""
        resp = client.put("/api/v1/admin/pois/welcome", json={
            "name": "欢迎语(已修改)",
            "content": "新的欢迎内容",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["poi"]["name"] == "欢迎语(已修改)"
        assert data["poi"]["content"] == "新的欢迎内容"

    def test_update_nonexistent_poi(self, client):
        """更新不存在的点位应返回 404。"""
        resp = client.put("/api/v1/admin/pois/no_such_id", json={"name": "x"})
        assert resp.status_code == 404

    def test_delete_poi(self, client):
        """删除点位应成功。"""
        # 先创建一个测试点位
        create_resp = client.post("/api/v1/admin/pois", json={
            "name": "待删除点位",
            "type": "text",
            "content": "将被删除",
        })
        poi_id = create_resp.json()["poi"]["id"]

        # 删除
        delete_resp = client.delete(f"/api/v1/admin/pois/{poi_id}")
        assert delete_resp.status_code == 200
        assert delete_resp.json()["success"] is True

        # 确认已被删除
        list_resp = client.get("/api/v1/admin/pois")
        ids = [p["id"] for p in list_resp.json()["pois"]]
        assert poi_id not in ids

    def test_delete_nonexistent_poi(self, client):
        """删除不存在的点位应返回 404。"""
        resp = client.delete("/api/v1/admin/pois/not_real")
        assert resp.status_code == 404


# ======================== 讲解词管理 ========================

class TestScripts:
    """讲解词配置。"""

    def test_get_poi_script(self, client):
        """获取某个点位的讲解词。"""
        resp = client.get("/api/v1/admin/pois/welcome/script")
        assert resp.status_code == 200
        data = resp.json()
        assert data["poiId"] == "welcome"
        assert "fixed" in data["script"]
        assert "offline" in data["script"]
        assert "ai_prompt" in data["script"]

    def test_update_poi_script(self, client):
        """更新某个点位的讲解词。"""
        resp = client.put("/api/v1/admin/pois/welcome/script", json={
            "fixed": "新固定词",
            "offline": "新离线词",
            "ai_prompt": "新AI提示",
        })
        assert resp.status_code == 200
        assert resp.json()["success"] is True

        # 验证更新结果
        get_resp = client.get("/api/v1/admin/pois/welcome/script")
        script = get_resp.json()["script"]
        assert script["fixed"] == "新固定词"
        assert script["offline"] == "新离线词"
        assert script["ai_prompt"] == "新AI提示"

    def test_get_nonexistent_poi_script(self, client):
        """不存在的点位返回 404。"""
        resp = client.get("/api/v1/admin/pois/nope/script")
        assert resp.status_code == 404

    def test_update_nonexistent_poi_script(self, client):
        """更新不存在点位的讲解词应返回 404。"""
        resp = client.put("/api/v1/admin/pois/ghost/script", json={
            "fixed": "x", "offline": "", "ai_prompt": "",
        })
        assert resp.status_code == 404


# ======================== 知识库管理 ========================

class TestKnowledge:
    """知识库增删改查。"""

    def test_list_knowledge(self, client):
        """列出知识库条目。"""
        resp = client.get("/api/v1/admin/knowledge")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 2  # 默认 2 条

    def test_list_knowledge_by_category(self, client):
        """按分类过滤。"""
        resp = client.get("/api/v1/admin/knowledge?category=company")
        assert resp.status_code == 200
        items = resp.json()["items"]
        for item in items:
            assert item["category"] == "company"

    def test_create_knowledge(self, client):
        """新增知识库条目。"""
        resp = client.post("/api/v1/admin/knowledge", json={
            "title": "测试条目",
            "content": "测试内容",
            "category": "faq",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["item"]["title"] == "测试条目"
        assert data["item"]["category"] == "faq"
        assert "kb_" in data["item"]["id"]

    def test_create_knowledge_missing_fields(self, client):
        """缺少必要字段返回 400。"""
        resp = client.post("/api/v1/admin/knowledge", json={"title": ""})
        assert resp.status_code == 400

    def test_update_knowledge(self, client):
        """更新知识库条目。"""
        # 先创建一条
        create = client.post("/api/v1/admin/knowledge", json={
            "title": "待更新", "content": "旧内容", "category": "faq",
        })
        kid = create.json()["item"]["id"]

        # 更新
        resp = client.put(f"/api/v1/admin/knowledge/{kid}", json={
            "title": "已更新", "content": "新内容",
        })
        assert resp.status_code == 200
        assert resp.json()["success"] is True
        assert resp.json()["item"]["title"] == "已更新"
        assert resp.json()["item"]["content"] == "新内容"

    def test_delete_knowledge(self, client):
        """删除知识库条目。"""
        create = client.post("/api/v1/admin/knowledge", json={
            "title": "待删除", "content": "删除内容", "category": "faq",
        })
        kid = create.json()["item"]["id"]

        resp = client.delete(f"/api/v1/admin/knowledge/{kid}")
        assert resp.status_code == 200
        assert resp.json()["success"] is True


# ======================== 敏感回复管理 ========================

class TestSensitiveReplies:
    """敏感回复增删改查。"""

    def test_list_sensitive(self, client):
        """列出敏感回复。"""
        resp = client.get("/api/v1/admin/sensitive-replies")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 3  # 默认 3 条

    def test_create_sensitive(self, client):
        """新增敏感回复。"""
        resp = client.post("/api/v1/admin/sensitive-replies", json={
            "keywords": "测试关键词,敏感内容",
            "reply": "这是测试回复",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "sen_" in data["item"]["id"]
        assert data["item"]["keywords"] == "测试关键词,敏感内容"

    def test_create_sensitive_missing_fields(self, client):
        """缺少必要字段返回 400。"""
        resp = client.post("/api/v1/admin/sensitive-replies", json={"keywords": ""})
        assert resp.status_code == 400

    def test_update_sensitive(self, client):
        """更新敏感回复。"""
        create = client.post("/api/v1/admin/sensitive-replies", json={
            "keywords": "待更新关键词", "reply": "旧回复",
        })
        sid = create.json()["item"]["id"]

        resp = client.put(f"/api/v1/admin/sensitive-replies/{sid}", json={
            "keywords": "新关键词", "reply": "新回复",
        })
        assert resp.status_code == 200
        assert resp.json()["item"]["reply"] == "新回复"

    def test_delete_sensitive(self, client):
        """删除敏感回复。"""
        create = client.post("/api/v1/admin/sensitive-replies", json={
            "keywords": "删除关键词", "reply": "删除回复",
        })
        sid = create.json()["item"]["id"]

        resp = client.delete(f"/api/v1/admin/sensitive-replies/{sid}")
        assert resp.status_code == 200
        assert resp.json()["success"] is True


# ======================== 运行日志 ========================

class TestLogs:
    """运行日志接口。"""

    def test_get_all_logs(self, client):
        """获取所有日志。"""
        resp = client.get("/api/v1/admin/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert "logs" in data
        assert "filters" in data

    def test_get_logs_by_type(self, client):
        """按类型获取日志。"""
        resp = client.get("/api/v1/admin/logs?log_type=system")
        assert resp.status_code == 200
        data = resp.json()
        assert "system" in data["logs"]

    def test_logs_after_poi_operation(self, client):
        """POI 操作后系统日志应有记录。"""
        # 执行操作
        client.post("/api/v1/admin/pois", json={
            "name": "日志测试点位", "type": "text",
        })
        # 检查日志
        resp = client.get("/api/v1/admin/logs?log_type=system&limit=5")
        logs = resp.json()["logs"].get("system", [])
        assert len(logs) > 0
        # 至少有一条关于创建点位的日志
        found = False
        for entry in logs:
            if "新增导览点位: 日志测试点位" in entry["content"]:
                found = True
                break
        assert found, f"未找到创建点位的日志，现有日志: {logs}"

    def test_clear_logs(self, client):
        """清空日志。"""
        resp = client.delete("/api/v1/admin/logs")
        assert resp.status_code == 200
        assert resp.json()["success"] is True


# ======================== 机器人状态 ========================

class TestRobotStatus:
    """机器人状态接口。"""

    def test_robot_status(self, client):
        """获取机器人状态。"""
        resp = client.get("/api/v1/admin/robot/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "mode" in data
        assert "connected" in data
        assert "motionEnabled" in data
        assert "lastMotion" in data
        assert "motions" in data
        assert data["mode"] in ("simulated", "real")

    def test_set_robot_mode(self, client):
        """切换机器人模式。"""
        resp = client.put("/api/v1/admin/robot/mode", json={"mode": "simulated"})
        assert resp.status_code == 200
        assert resp.json()["success"] is True
        assert resp.json()["mode"] == "simulated"

    def test_set_invalid_robot_mode(self, client):
        """无效模式应返回 400。"""
        resp = client.put("/api/v1/admin/robot/mode", json={"mode": "magic"})
        assert resp.status_code == 400

    def test_toggle_motion(self, client):
        """开关动作联动。"""
        resp = client.put("/api/v1/admin/robot/motion-toggle", json={"enabled": True})
        assert resp.status_code == 200
        assert resp.json()["success"] is True
        assert resp.json()["motionEnabled"] is True

        resp2 = client.put("/api/v1/admin/robot/motion-toggle", json={"enabled": False})
        assert resp2.json()["motionEnabled"] is False


# ======================== 一键急停 ========================

class TestEmergencyStop:
    """急停功能。"""

    def test_emergency_stop(self, client):
        """急停应成功返回。"""
        resp = client.post("/api/v1/admin/emergency-stop")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "紧急停止" in data["message"] or "急停" in data["message"]

    def test_emergency_stop_no_auth(self):
        """急停无需登录即可调用（这是安全需求）。"""
        import app.main as main_mod
        from fastapi.testclient import TestClient
        c = TestClient(main_mod.app)
        resp = c.post("/api/v1/admin/emergency-stop")
        assert resp.status_code == 200
        assert resp.json()["success"] is True


# ======================== 仪表盘 ========================

class TestDashboard:
    """仪表盘概览。"""

    def test_dashboard(self, client):
        """获取仪表盘数据。"""
        resp = client.get("/api/v1/admin/dashboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "poiCount" in data
        assert "knowledgeCount" in data
        assert "sensitiveCount" in data
        assert "robot" in data
        assert "recentLogs" in data


# ======================== 兼容性：旧接口不受影响 ========================

class TestCompatibility:
    """验证旧 guide API 仍然正常工作。"""

    def test_old_points_route(self, client):
        """旧 /api/v1/guide/points 仍可用。"""
        resp = client.get("/api/v1/guide/points")
        assert resp.status_code == 200
        assert len(resp.json()["points"]) >= 6

    def test_old_play_route(self, client):
        """旧 play 接口仍可用。"""
        resp = client.post("/api/v1/guide/play/welcome")
        assert resp.status_code == 200
        # 清理播放状态
        client.post("/api/v1/guide/stop")

    def test_old_status_route(self, client):
        """旧 status 接口仍可用。"""
        resp = client.get("/api/v1/guide/status")
        assert resp.status_code == 200
        assert resp.json()["state"] == "stopped"

    def test_old_robot_status_route(self, client):
        """旧 robot/status 接口仍可用。"""
        resp = client.get("/api/v1/guide/robot/status")
        assert resp.status_code == 200
        assert len(resp.json()["motions"]) == 7

    def test_old_ask_text_route(self, client):
        """旧文字问答接口仍可用。"""
        resp = client.post("/api/v1/guide/ask/text", json={
            "question": "你们公司叫什么？",
        })
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    def test_old_stop_route(self, client):
        """旧 stop 接口仍可用。"""
        resp = client.post("/api/v1/guide/stop")
        assert resp.status_code == 200
        assert resp.json()["state"] == "stopped"

    def test_old_system_info_route(self, client):
        """旧 system/info 接口仍可用。"""
        resp = client.get("/api/v1/guide/system/info")
        assert resp.status_code == 200
        assert "qa" in resp.json()
        assert "robot" in resp.json()


# ======================== Store 服务层 ========================

class TestStore:
    """store 服务层测试（直接调函数，不走 HTTP）。"""

    def test_get_pois_returns_list(self):
        """get_pois 返回列表。"""
        from app.services.store import get_pois
        pois = get_pois()
        assert isinstance(pois, list)
        assert len(pois) >= 6

    def test_add_and_delete_poi(self):
        """添加和删除点位的事务测试。"""
        from app.services.store import add_poi, delete_poi, get_poi
        poi = add_poi({"name": "Store测试", "type": "text", "content": "x"})
        assert poi["name"] == "Store测试"
        assert poi["id"].startswith("poi_")

        retrieved = get_poi(poi["id"])
        assert retrieved is not None

        ok = delete_poi(poi["id"])
        assert ok is True

        assert get_poi(poi["id"]) is None

    def test_get_scripts(self):
        """获取讲解词配置。"""
        from app.services.store import get_scripts, get_script
        scripts = get_scripts()
        assert isinstance(scripts, dict)
        assert "welcome" in scripts

        scr = get_script("welcome")
        assert "fixed" in scr

    def test_knowledge_crud(self):
        """知识库增删改查。"""
        from app.services.store import (
            get_knowledge_items, add_knowledge_item,
            update_knowledge_item, delete_knowledge_item,
        )
        init = get_knowledge_items()
        assert len(init) >= 2

        item = add_knowledge_item({"title": "T", "content": "C", "category": "faq"})
        assert item["id"].startswith("kb_")

        updated = update_knowledge_item(item["id"], {"title": "T2"})
        assert updated["title"] == "T2"

        ok = delete_knowledge_item(item["id"])
        assert ok is True

    def test_sensitive_crud(self):
        """敏感回复增删改查。"""
        from app.services.store import (
            get_sensitive_replies, add_sensitive_reply,
            update_sensitive_reply, delete_sensitive_reply,
        )
        init = get_sensitive_replies()
        assert len(init) >= 3

        item = add_sensitive_reply({"keywords": "k", "reply": "r"})
        assert item["id"].startswith("sen_")

        updated = update_sensitive_reply(item["id"], {"reply": "r2"})
        assert updated["reply"] == "r2"

        ok = delete_sensitive_reply(item["id"])
        assert ok is True

    def test_logs(self):
        """日志读写。"""
        from app.services.store import add_log, get_logs, clear_logs
        add_log("test_type", "测试日志内容")
        logs = get_logs("test_type")
        assert len(logs.get("test_type", [])) > 0

        add_log("system", "系统测试")
        logs2 = get_logs("system")
        assert len(logs2.get("system", [])) > 0

        clear_logs()
        logs3 = get_logs()
        total = sum(len(v) for v in logs3.values())
        assert total == 0

        # 恢复：添加一条日志避免后续测试受影响
        add_log("system", "测试后恢复")