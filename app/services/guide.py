"""导览编排服务：菜单式导览、固定路线导览、离线讲解、Web 后台状态管理。"""
from __future__ import annotations
import os
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from app.core.config import SPEECHES_DIR, LOG_DIR, AUDIO_DIR
from app.utils.knowledge import load_knowledge, read_text
from app.services.qa import ask_deepseek
from app.services.speech import speak

# 动作联动开关（环境变量 ENABLE_MOTION=1 开启）
ENABLE_MOTION = os.getenv("ENABLE_MOTION", "0") == "1"


QA_LOG_FILE = LOG_DIR / "qa_log.txt"
ROUTE_LOG_FILE = LOG_DIR / "route_log.txt"
TOUR_LOG_FILE = LOG_DIR / "tour_log.txt"      # 讲解点位日志
AUDIO_FILE = AUDIO_DIR / "guide_answer.mp3"

# 固定路线点位
ROUTE = [
    {"name": "欢迎区", "question": "请用展厅导览口吻，生成一段欢迎来到黑龙江大数据产业发展有限公司的欢迎语。"},
    {"name": "公司简介区", "question": "请介绍黑龙江大数据产业发展有限公司的公司简介。"},
    {"name": "业务范围区", "question": "请介绍公司的主要业务范围。"},
    {"name": "AI 应用区", "question": "请重点介绍公司的 AI 应用相关业务。"},
    {"name": "项目案例区", "question": "请介绍公司的典型项目案例。"},
    {"name": "结束区", "question": "请生成一段简短礼貌的导览结束语。"},
]

# 离线讲解项
OFFLINE_ITEMS = [
    ("欢迎语", "welcome.txt"),
    ("公司简介", "company_intro.txt"),
    ("业务范围", "business_scope.txt"),
    ("AI 应用", "ai_application.txt"),
    ("项目案例", "project_cases.txt"),
    ("结束语", "goodbye.txt"),
]

# ======================== Web 后台用：导览点位定义 ========================

GUIDE_POINTS = [
    {
        "id": "welcome",
        "name": "欢迎语",
        "type": "text",
        "content": "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，接下来将为您介绍公司的基本情况、业务范围和典型项目案例。",
        "motion": "stand",                  # 讲解前：站立
    },
    {
        "id": "company_intro",
        "name": "公司简介",
        "type": "knowledge",
        "file": "company_intro.md",
        "title": "公司简介",
        "fallback": "请介绍黑龙江大数据产业发展有限公司的公司简介。",
        "motion": "turn_right",             # 讲解前：转身面向访客
    },
    {
        "id": "business_scope",
        "name": "业务范围",
        "type": "knowledge",
        "file": "products.md",
        "title": "业务范围",
        "fallback": "请介绍公司的主要业务范围。",
        "motion": "forward",                # 讲解前：向前半步靠近展板
    },
    {
        "id": "ai_application",
        "name": "AI 应用",
        "type": "speech",
        "file": "ai_application.txt",
        "motion": "wave",                   # 讲解前：挥手吸引注意
        "post_motion": "turn_left",         # 讲解后：转向下一个展区
    },
    {
        "id": "project_cases",
        "name": "项目案例",
        "type": "knowledge",
        "file": "project_cases.md",
        "title": "项目案例",
        "fallback": "请介绍公司的典型项目案例。",
        "motion": "turn_right",             # 讲解前：面向案例展板
    },
    {
        "id": "goodbye",
        "name": "结束语",
        "type": "text",
        "content": "本次导览到这里就结束了，感谢您来到黑龙江大数据产业发展有限公司。欢迎您继续了解我们的数字化、智能化解决方案。",
        "post_motion": "stand",             # 讲解后：站立致意
    },
]


# ======================== 播放状态管理 ========================

class _PlayState:
    """导览播放状态机（模块级单例）。"""
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"

    def __init__(self):
        self.state: str = self.STOPPED
        self.current_point_id: str | None = None
        self._stop_event = threading.Event()
        self._mpg123_proc: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        self._auto_play: bool = False
        self._auto_index: int = 0

    def reset(self):
        self._stop_event.clear()


_state = _PlayState()


# ======================== 后台播放函数 ========================

def _kill_audio():
    """杀掉正在播放的音频进程。"""
    if _state._mpg123_proc is not None:
        try:
            _state._mpg123_proc.kill()
        except Exception:
            pass
        _state._mpg123_proc = None


def _generate_and_play(text: str):
    """生成语音文件并播放。用 mpg123 播放，可被 kill 中断。"""
    import subprocess as sp
    # 1. 生成 mp3
    audio_path = str(AUDIO_FILE)
    cmd_gen = [
        "edge-tts",
        "--text", text,
        "--voice", "zh-CN-XiaoxiaoNeural",
        "--write-media", audio_path,
    ]
    try:
        sp.run(cmd_gen, check=True, capture_output=True)
    except Exception:
        return

    # 2. 检查是否已被停止
    if _state._stop_event.is_set():
        return

    # 3. 播放
    try:
        _state._mpg123_proc = sp.Popen(
            ["mpg123", "-q", audio_path],
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )
        _state._mpg123_proc.wait()
    except Exception:
        pass
    finally:
        _state._mpg123_proc = None


def _run_point(point: dict):
    """在后台线程中执行单个点位的讲解（讲解前触发动作，讲解后触发收尾动作）。"""
    if _state._stop_event.is_set():
        return

    # 讲解前动作
    motion = point.get("motion", "")
    if motion:
        _do_motion(motion)

    if _state._stop_event.is_set():
        return

    text = _build_text(point)
    if not text:
        return

    print(f"[导览] 播放点位：{point['name']}")
    _save_tour_log(point["name"], text)
    _generate_and_play(text)

    # 讲解后动作
    post_motion = point.get("post_motion", "")
    if post_motion:
        _do_motion(post_motion)


def _do_motion(motion_type: str):
    """执行机器人动作。动作失败不影响讲解流程。"""
    if not ENABLE_MOTION:
        return
    try:
        from app.services.robot import execute_motion
        result = execute_motion(motion_type)
        if not result.get("success"):
            print(f"[导览] 动作失败：{motion_type}，继续讲解")
    except Exception as e:
        print(f"[导览] 动作异常：{motion_type}，{e}，继续讲解")


def _save_tour_log(point_name: str, content: str) -> None:
    """记录讲解日志。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with TOUR_LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}] {point_name}\n{content}\n")


def read_tour_log() -> str:
    """读取讲解日志。"""
    if not TOUR_LOG_FILE.exists():
        return ""
    return TOUR_LOG_FILE.read_text(encoding="utf-8")


def _build_text(point: dict) -> str:
    """根据点位类型生成讲解文本。AI 不可用时自动降级到本地稿。"""
    ptype = point.get("type", "text")

    if ptype == "text":
        return point.get("content", "")

    if ptype == "speech":
        # 读预写稿
        filename = point.get("file", "")
        content = read_text(filename).strip()
        return content

    if ptype == "knowledge":
        # 先尝试 AI 生成，失败则降级到本地演讲稿
        title = point.get("title", point.get("name", ""))
        filename = point.get("file", "")
        fallback = point.get("fallback", f"请介绍{title}。")

        # 1. 尝试 DeepSeek
        try:
            content = read_text(filename).strip()
            if content:
                question = f"请基于以下资料，用适合展厅导览播报的方式，简洁介绍：{title}\n\n{content}"
            else:
                question = fallback
            knowledge = load_knowledge()
            return ask_deepseek(question, knowledge)
        except Exception:
            pass

        # 2. AI 不可用，尝试本地演讲稿
        speech_text = _try_speech_fallback(filename)
        if speech_text:
            return speech_text

        # 3. 演讲稿也没有，返回固定文本
        fixed = point.get("content", "")
        if fixed:
            return fixed
        return f"欢迎了解：{title}。"

    return ""


def _try_speech_fallback(knowledge_filename: str) -> str:
    """AI 不可用时，尝试从 speeches/ 目录读取同名演讲稿。"""
    # knowledge/company_intro.md → speeches/company_intro.txt
    speech_path = SPEECHES_DIR / knowledge_filename
    if speech_path.exists():
        content = speech_path.read_text(encoding="utf-8").strip()
        if content:
            return content
    # 再尝试去掉扩展名匹配
    stem = Path(knowledge_filename).stem
    for f in SPEECHES_DIR.glob("*.txt"):
        if f.stem == stem:
            content = f.read_text(encoding="utf-8").strip()
            if content:
                return content
    return ""


def _auto_play_loop():
    """自动播放：按顺序走完所有点位。"""
    for i, point in enumerate(GUIDE_POINTS):
        if _state._stop_event.is_set():
            break
        _state.state = _PlayState.PLAYING
        _state.current_point_id = point["id"]
        _state._auto_index = i
        _run_point(point)
    # 播放完毕
    if not _state._stop_event.is_set():
        _state.state = _PlayState.STOPPED
        _state.current_point_id = None


# ======================== Web API 调用的控制函数 ========================

def play_point(point_id: str) -> dict:
    """播放指定点位。返回操作后的状态。"""
    # 先停止当前播放
    stop()

    point = _find_point(point_id)
    if point is None:
        return _status_dict()

    _state.reset()
    _state.state = _PlayState.PLAYING
    _state.current_point_id = point_id

    _state._thread = threading.Thread(target=_run_point, args=(point,), daemon=True)
    _state._thread.start()

    # 等线程结束更新状态
    def _waiter():
        _state._thread.join()
        if _state.state == _PlayState.PLAYING:
            _state.state = _PlayState.STOPPED
            _state.current_point_id = None

    threading.Thread(target=_waiter, daemon=True).start()
    return _status_dict()


def play_auto() -> dict:
    """自动按顺序播放所有点位。"""
    stop()
    _state.reset()
    _state._auto_play = True
    _state._thread = threading.Thread(target=_auto_play_loop, daemon=True)
    _state._thread.start()
    return _status_dict()


def pause() -> dict:
    """暂停当前播放。"""
    if _state.state == _PlayState.PLAYING:
        _kill_audio()
        _state.state = _PlayState.PAUSED
    return _status_dict()


def resume() -> dict:
    """继续播放。如果之前暂停了，重新播放当前点位。"""
    if _state.state != _PlayState.PAUSED:
        return _status_dict()

    point = _find_point(_state.current_point_id)
    if point is None:
        _state.state = _PlayState.STOPPED
        return _status_dict()

    _state.reset()
    _state.state = _PlayState.PLAYING
    _state._thread = threading.Thread(target=_run_point, args=(point,), daemon=True)
    _state._thread.start()

    def _waiter():
        _state._thread.join()
        if _state.state == _PlayState.PLAYING:
            _state.state = _PlayState.STOPPED
            _state.current_point_id = None

    threading.Thread(target=_waiter, daemon=True).start()
    return _status_dict()


def stop() -> dict:
    """停止播放。"""
    _state._stop_event.set()
    _kill_audio()
    _state.state = _PlayState.STOPPED
    _state.current_point_id = None
    _state._auto_play = False
    _state._auto_index = 0
    return _status_dict()


def get_status() -> dict:
    """获取当前播放状态。"""
    return _status_dict()


def get_points() -> list:
    """获取所有导览点位列表（含动作信息）。"""
    return [
        {
            "id": p["id"],
            "name": p["name"],
            "type": p["type"],
            "motion": p.get("motion", ""),
            "post_motion": p.get("post_motion", ""),
        }
        for p in GUIDE_POINTS
    ]


# ======================== 内部辅助 ========================

def _find_point(point_id: str) -> dict | None:
    for p in GUIDE_POINTS:
        if p["id"] == point_id:
            return p
    return None


def _status_dict() -> dict:
    robot_ok = False
    try:
        from app.services.robot import is_available
        robot_ok = is_available()
    except Exception:
        pass

    return {
        "state": _state.state,
        "currentPointId": _state.current_point_id,
        "autoPlay": _state._auto_play,
        "autoIndex": _state._auto_index,
        "robotAvailable": robot_ok,
        "motionEnabled": ENABLE_MOTION,
    }


def save_qa_log(question: str, answer: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with QA_LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}]\n来客：{question}\n机器人：{answer}\n")


def save_route_log(point_name: str, content: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with ROUTE_LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}] {point_name}\n{content}\n")


def read_qa_log() -> str:
    if not QA_LOG_FILE.exists():
        return "暂无问答日志。"
    return QA_LOG_FILE.read_text(encoding="utf-8")


def do_qa(question: str) -> str:
    """执行一次问答：加载知识库 → 调 LLM → 保存日志 → 返回回答。"""
    knowledge = load_knowledge()
    answer = ask_deepseek(question, knowledge)
    save_qa_log(question, answer)
    return answer


def do_section_summary(title: str, filename: str, fallback_question: str) -> None:
    """讲解某个展区：有稿子用稿子，没稿子调 LLM 生成。"""
    content = read_text(filename).strip()
    if not content:
        answer = do_qa(fallback_question)
        speak(answer)
        return
    question = f"请基于以下资料，用适合展厅导览播报的方式，简洁介绍：{title}\n\n{content}"
    answer = do_qa(question)
    speak(answer)


def do_route_point(index: int) -> str:
    """执行固定路线的一个点位讲解，返回讲解内容。"""
    point = ROUTE[index]
    knowledge = load_knowledge()
    content = ask_deepseek(point["question"], knowledge)
    save_route_log(point["name"], content)
    return content


def do_offline_item(index: int) -> str:
    """读取离线讲解稿的一项。"""
    title, filename = OFFLINE_ITEMS[index]
    path = SPEECHES_DIR / filename
    return path.read_text(encoding="utf-8").strip()


def get_welcome_text() -> str:
    return "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，您可以向我询问公司介绍、业务范围和项目案例。"


def get_bye_text() -> str:
    return "本次导览结束，感谢您的来访。"
