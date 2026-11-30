"""测试 G1 机器人控制服务。

覆盖：
- 初始状态（未连接时 is_available=False）
- 模拟模式（未连接时所有动作返回 success=True）
- 未知动作处理
- execute_motion 返回结构
- get_motion_list 返回结构
"""

import pytest


class TestRobotInit:
    """初始化和状态测试。"""

    def test_initial_not_available(self, robot_module):
        """未连接 G1 时 is_available 应返回 False。"""
        assert robot_module.is_available() is False

    def test_initial_client_is_none(self, robot_module):
        """未连接时 _client 应为 None。"""
        assert robot_module._client is None


class TestMotionSimulation:
    """模拟模式测试（不连 G1 时全部走模拟）。"""

    def test_stand_simulated(self, robot_module):
        result = robot_module.robot_stand()
        assert result is True

    def test_sit_simulated(self, robot_module):
        result = robot_module.robot_sit()
        assert result is True

    def test_turn_left_simulated(self, robot_module):
        result = robot_module.robot_turn("left")
        assert result is True

    def test_turn_right_simulated(self, robot_module):
        result = robot_module.robot_turn("right")
        assert result is True

    def test_walk_forward_simulated(self, robot_module):
        result = robot_module.robot_walk_forward()
        assert result is True

    def test_walk_forward_safety_limit(self, robot_module):
        """前进距离超限应被安全限制。"""
        # robot_walk_forward 内部调用了 max(0.1, min(0.5, distance))
        # 不应抛出异常
        result = robot_module.robot_walk_forward(distance=10.0)
        assert result is True

    def test_walk_backward_simulated(self, robot_module):
        result = robot_module.robot_walk_backward()
        assert result is True

    def test_walk_backward_safety_limit(self, robot_module):
        """后退距离超限应被安全限制（最大 0.3m）。"""
        result = robot_module.robot_walk_backward(distance=10.0)
        assert result is True

    def test_stop_simulated(self, robot_module):
        result = robot_module.robot_stop()
        assert result is True

    def test_wave_simulated(self, robot_module):
        result = robot_module.robot_wave()
        assert result is True


class TestExecuteMotion:
    """execute_motion 统一入口测试。"""

    def test_return_structure(self, robot_module):
        """返回值应包含 action, success, robotAvailable, simulated 字段。"""
        result = robot_module.execute_motion("stand")
        assert "action" in result
        assert "success" in result
        assert "robotAvailable" in result
        assert "simulated" in result

    def test_all_valid_motions_success(self, robot_module):
        """模拟模式下所有 7 个有效动作都应成功。"""
        valid = ["stand", "turn_left", "turn_right", "forward", "backward", "wave", "stop"]
        for motion in valid:
            result = robot_module.execute_motion(motion)
            assert result["success"] is True, f"动作 {motion} 应成功"
            assert result["action"] == motion
            assert result["simulated"] is True  # 未连接 = 模拟

    def test_unknown_motion(self, robot_module):
        """未知动作应返回 success=False 和错误消息。"""
        result = robot_module.execute_motion("dance")
        assert result["success"] is False
        assert "未知" in result.get("message", "")

    def test_motion_list_count(self, robot_module):
        """get_motion_list 应返回 7 个动作。"""
        motions = robot_module.get_motion_list()
        assert len(motions) == 7

    def test_motion_list_keys(self, robot_module):
        """每个动作应包含 key, name, icon 字段。"""
        motions = robot_module.get_motion_list()
        for m in motions:
            assert "key" in m
            assert "name" in m
            assert "icon" in m

    def test_all_keys_in_motion_list(self, robot_module):
        """所有 7 个动作 key 应在 get_motion_list 中。"""
        keys = {m["key"] for m in robot_module.get_motion_list()}
        expected = {"stand", "turn_left", "turn_right", "forward", "backward", "wave", "stop"}
        assert keys == expected
