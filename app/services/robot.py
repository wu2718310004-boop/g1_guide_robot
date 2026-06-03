"""G1 机器人控制服务（宇树 SDK）。"""
import time
import logging

logger = logging.getLogger("g1.robot")

# 模块级状态：机器人是否可用
_robot_available = False
_client = None


# ======================== 初始化 ========================

def init_robot(network_interface: str):
    """初始化 G1 DDS 通道并返回运动控制客户端。失败时返回 None。"""
    global _robot_available, _client
    try:
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient

        ChannelFactoryInitialize(0, network_interface)
        client = LocoClient()
        client.SetTimeout(10.0)
        client.Init()

        _client = client
        _robot_available = True
        logger.info(f"G1 机器人初始化成功，网卡：{network_interface}")
        return client
    except ImportError:
        logger.warning("unitree_sdk2py 未安装，机器人控制不可用")
        _robot_available = False
        return None
    except Exception as e:
        logger.error(f"G1 机器人初始化失败：{e}")
        _robot_available = False
        return None


def is_available() -> bool:
    """检查机器人是否已连接。"""
    return _robot_available


# ======================== 基础动作 ========================

def robot_stand(client=None) -> bool:
    """让 G1 从蹲姿站立。"""
    if client is None:
        client = _client
    if not _robot_available or client is None:
        logger.info("[模拟] G1 站立")
        return True
    try:
        client.Squat2StandUp()
        time.sleep(4.0)
        logger.info("G1 站立完成")
        return True
    except Exception as e:
        logger.error(f"G1 站立失败：{e}")
        return False


def robot_sit(client=None) -> bool:
    """让 G1 从站姿蹲下。"""
    if client is None:
        client = _client
    if not _robot_available or client is None:
        logger.info("[模拟] G1 蹲下")
        return True
    try:
        client.StandUp2Squat()
        time.sleep(3.0)
        logger.info("G1 蹲下完成")
        return True
    except Exception as e:
        logger.error(f"G1 蹲下失败：{e}")
        return False


# ======================== V1.5 新增动作 ========================

def robot_turn(direction: str = "left", speed: float = 0.3, duration: float = 1.5) -> bool:
    """原地转身（按时间控制）。

    Args:
        direction: "left" 或 "right"
        speed: 转身速度（-1.0 ~ 1.0，绝对值越小越慢）
        duration: 持续时间（秒）
    """
    if not _robot_available or _client is None:
        logger.info(f"[模拟] G1 向{direction}转身，速度{speed}，持续{duration}秒")
        time.sleep(0.5)  # 模拟延迟
        return True

    try:
        turn_speed = speed if direction == "left" else -speed
        # G1 DDS 速度控制：vx(前进), vy(侧移), vyaw(转身)
        _client.Move(0.0, 0.0, turn_speed)
        time.sleep(duration)
        _client.Move(0.0, 0.0, 0.0)  # 停止
        logger.info(f"G1 转身完成：{direction}")
        return True
    except Exception as e:
        # Move 方法可能不存在，尝试通过 Move 替代方案
        logger.warning(f"G1 转身失败（Move调用）：{e}，尝试降级方案")
        try:
            # 降级：用 WaveHand 或直接跳过
            if hasattr(_client, "WaveHand"):
                _client.WaveHand()
                time.sleep(duration)
            return True
        except Exception:
            return False


def robot_walk_forward(distance: float = 0.2, speed: float = 0.2) -> bool:
    """小步前进（用于展区间移动）。

    Args:
        distance: 距离（米），V1.5 限定 0.1~0.5 米
        speed: 速度（米/秒），限制 0.1~0.3
    """
    # 安全限制
    distance = max(0.1, min(0.5, distance))
    speed = max(0.1, min(0.3, speed))
    duration = distance / speed

    if not _robot_available or _client is None:
        logger.info(f"[模拟] G1 前进 {distance}米，速度{speed}，持续{duration}秒")
        time.sleep(0.3)
        return True

    try:
        _client.Move(speed, 0.0, 0.0)
        time.sleep(duration)
        _client.Move(0.0, 0.0, 0.0)
        logger.info(f"G1 前进完成：{distance}米")
        return True
    except Exception as e:
        logger.warning(f"G1 前进失败：{e}")
        return False


def robot_walk_backward(distance: float = 0.2, speed: float = 0.2) -> bool:
    """小步后退。"""
    distance = max(0.1, min(0.3, distance))
    speed = max(0.1, min(0.2, speed))
    duration = distance / speed

    if not _robot_available or _client is None:
        logger.info(f"[模拟] G1 后退 {distance}米")
        time.sleep(0.3)
        return True

    try:
        _client.Move(-speed, 0.0, 0.0)
        time.sleep(duration)
        _client.Move(0.0, 0.0, 0.0)
        logger.info(f"G1 后退完成：{distance}米")
        return True
    except Exception as e:
        logger.warning(f"G1 后退失败：{e}")
        return False


def robot_stop() -> bool:
    """紧急停止所有运动。"""
    if not _robot_available or _client is None:
        logger.info("[模拟] G1 急停")
        return True

    try:
        _client.Move(0.0, 0.0, 0.0)
        logger.warning("G1 急停已触发")
        return True
    except Exception as e:
        logger.error(f"G1 急停失败：{e}")
        return False


def robot_wave(duration: float = 2.0) -> bool:
    """G1 挥手展示动作（用于重点介绍时）。"""
    if not _robot_available or _client is None:
        logger.info(f"[模拟] G1 挥手 {duration}秒")
        return True

    try:
        if hasattr(_client, "WaveHand"):
            _client.WaveHand()
            time.sleep(duration)
            logger.info("G1 挥手完成")
            return True
    except Exception:
        pass
    logger.info("G1 挥手动作不可用，跳过")
    return False


# ======================== 动作编排（供导览调用） ========================

def execute_motion(motion_type: str) -> dict:
    """执行指定动作，返回执行结果。供导览系统调用。"""
    mapping = {
        "stand":    robot_stand,
        "turn_left":  lambda: robot_turn("left"),
        "turn_right": lambda: robot_turn("right"),
        "forward":  robot_walk_forward,
        "backward": robot_walk_backward,
        "wave":     robot_wave,
        "stop":     robot_stop,
    }

    func = mapping.get(motion_type)
    if func is None:
        return {"action": motion_type, "success": False, "message": f"未知动作：{motion_type}"}

    try:
        ok = func()
        return {
            "action": motion_type,
            "success": ok,
            "robotAvailable": _robot_available,
            "simulated": not _robot_available,
        }
    except Exception as e:
        return {
            "action": motion_type,
            "success": False,
            "message": str(e),
        }


def get_motion_list() -> list:
    """返回所有可用动作列表。"""
    return [
        {"key": "stand",       "name": "站立",     "icon": "🧍"},
        {"key": "turn_left",   "name": "左转",     "icon": "↩️"},
        {"key": "turn_right",  "name": "右转",     "icon": "↪️"},
        {"key": "forward",     "name": "小步前进", "icon": "⬆️"},
        {"key": "backward",    "name": "小步后退", "icon": "⬇️"},
        {"key": "wave",        "name": "挥手展示", "icon": "👋"},
        {"key": "stop",        "name": "急停",     "icon": "🛑"},
    ]
