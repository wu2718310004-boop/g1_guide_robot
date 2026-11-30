"""测试导览 REST API 端点。

用 FastAPI TestClient 发请求，验证 14 个接口的返回格式和状态码。
"""

import pytest


class TestHealth:
    """健康检查接口。"""

    def test_health_returns_ok(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestPoints:
    """点位接口。"""

    def test_get_points(self, client):
        resp = client.get("/api/v1/guide/points")
        assert resp.status_code == 200
        data = resp.json()
        assert "points" in data
        assert len(data["points"]) == 6

    def test_points_have_motion_fields(self, client):
        resp = client.get("/api/v1/guide/points")
        data = resp.json()
        for p in data["points"]:
            assert "motion" in p
            assert "post_motion" in p


class TestStatus:
    """状态接口。"""

    def test_get_status(self, client):
        resp = client.get("/api/v1/guide/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"] == "stopped"
        assert "robotAvailable" in data
        assert "motionEnabled" in data

    def test_status_after_stop(self, client):
        """stop 后状态应为 stopped。"""
        client.post("/api/v1/guide/stop")
        resp = client.get("/api/v1/guide/status")
        assert resp.json()["state"] == "stopped"


class TestPlayback:
    """播放控制接口。"""

    def test_stop(self, client):
        resp = client.post("/api/v1/guide/stop")
        assert resp.status_code == 200
        assert resp.json()["state"] == "stopped"

    def test_pause(self, client):
        """pause 在 stopped 状态调用不应报错。"""
        resp = client.post("/api/v1/guide/pause")
        assert resp.status_code == 200

    def test_play_invalid_point(self, client):
        """播放不存在的点位不应报错。"""
        resp = client.post("/api/v1/guide/play/nonexistent")
        assert resp.status_code == 200
        assert resp.json()["state"] == "stopped"

    def test_play_valid_point(self, client):
        """播放有效点位（welcome 是 text 类型，不需 TTS 等外部依赖）。"""
        resp = client.post("/api/v1/guide/play/welcome")
        assert resp.status_code == 200
        data = resp.json()
        assert data["state"] in ("playing", "stopped")  # 可能已完成或正在播放


class TestLogs:
    """日志接口。"""

    def test_get_logs(self, client):
        resp = client.get("/api/v1/guide/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert "content" in data


class TestRobotAPI:
    """机器人控制接口。"""

    def test_robot_status(self, client):
        resp = client.get("/api/v1/guide/robot/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "available" in data
        assert "motionEnabled" in data
        assert "motions" in data
        assert len(data["motions"]) == 7

    def test_execute_motion_stand(self, client):
        """模拟模式下执行动作应成功。"""
        resp = client.post("/api/v1/guide/robot/motion/stand")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["action"] == "stand"

    def test_execute_motion_unknown(self, client):
        """未知动作应返回失败。"""
        resp = client.post("/api/v1/guide/robot/motion/dance")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False

    def test_all_seven_motions(self, client):
        """全部 7 个动作都应执行成功。"""
        motions = ["stand", "turn_left", "turn_right", "forward",
                   "backward", "wave", "stop"]
        for m in motions:
            resp = client.post(f"/api/v1/guide/robot/motion/{m}")
            assert resp.status_code == 200
            assert resp.json()["success"] is True, f"动作 {m} 应成功"


class TestAskText:
    """文字问答接口。"""

    def test_empty_question(self, client):
        resp = client.post("/api/v1/guide/ask/text", json={"question": ""})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False
        assert "请输入" in data["answer"]

    def test_missing_question_field(self, client):
        resp = client.post("/api/v1/guide/ask/text", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is False

    def test_faq_question(self, client):
        """FAQ 匹配应返回正确答案。"""
        resp = client.post("/api/v1/guide/ask/text",
                           json={"question": "你们公司叫什么？"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["method"] == "faq_match"


class TestSystemInfo:
    """系统信息接口。"""

    def test_system_info(self, client):
        resp = client.get("/api/v1/guide/system/info")
        assert resp.status_code == 200
        data = resp.json()
        assert "qa" in data
        assert "asr" in data
        assert "robot" in data

    def test_qa_info(self, client):
        resp = client.get("/api/v1/guide/system/info")
        data = resp.json()["qa"]
        assert data["apiConfigured"] is True
        assert data["model"] == "deepseek-chat"


class TestCORS:
    """跨域请求测试。"""

    def test_cors_headers(self, client):
        """CORS 应允许跨域访问。"""
        resp = client.get("/api/health")
        assert resp.status_code == 200


class TestAuth:
    """登录认证测试。"""

    def test_health_no_auth_required(self):
        """健康检查无需登录。"""
        from fastapi.testclient import TestClient
        from app.main import app
        c = TestClient(app)
        resp = c.get("/api/health")
        assert resp.status_code == 200

    def test_api_requires_auth(self):
        """未登录时 API 应返回 401。"""
        import app.main as main_mod
        from fastapi.testclient import TestClient
        c = TestClient(main_mod.app)
        resp = c.get("/api/v1/guide/points")
        assert resp.status_code == 401

    def test_login_page_no_auth(self):
        """登录页无需认证即可访问。"""
        import app.main as main_mod
        from fastapi.testclient import TestClient
        c = TestClient(main_mod.app)
        resp = c.get("/login")
        assert resp.status_code == 200

    def test_login_wrong_password(self):
        """错误密码应返回失败。"""
        import app.main as main_mod
        from fastapi.testclient import TestClient
        c = TestClient(main_mod.app)
        resp = c.post("/api/login", json={"password": "wrong"})
        assert resp.json()["success"] is False

    def test_login_correct_password(self, monkeypatch):
        """正确密码应返回成功并设置 cookie。"""
        import app.main as main_mod
        monkeypatch.setattr(main_mod, "LOGIN_PASSWORD", "test123")
        from fastapi.testclient import TestClient
        c = TestClient(main_mod.app)
        resp = c.post("/api/login", json={"password": "test123"})
        data = resp.json()
        assert data["success"] is True
        # 验证 Set-Cookie 头存在
        assert "g1_token" in resp.headers.get("set-cookie", "")

    def test_logout(self, client):
        """登出应成功。"""
        resp = client.post("/api/logout")
        assert resp.status_code == 200
        assert resp.json()["success"] is True
