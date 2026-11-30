"""导览控制 API 路由。"""
from fastapi import APIRouter, UploadFile, File

from app.services.guide import (
    play_point,
    play_auto,
    pause,
    resume,
    stop,
    get_status,
    get_points,
    read_tour_log,
    read_qa_log,
    ENABLE_MOTION,
    save_qa_log,
    _broadcast_qa,
)
from app.services.robot import (
    execute_motion,
    get_motion_list,
    is_available as robot_available,
)
from app.services.qa import ask_rag, get_qa_stats
from app.services.asr import transcribe, get_asr_status

router = APIRouter(prefix="/api/v1/guide", tags=["guide"])


# ======================== 点位 ========================

@router.get("/points")
def list_points():
    """获取所有导览点位列表。"""
    return {"points": get_points()}


# ======================== 播放控制 ========================

@router.post("/play/{point_id}")
def api_play_point(point_id: str):
    """播放指定点位。"""
    return play_point(point_id)


@router.post("/auto")
def api_play_auto():
    """自动按顺序播放全部点位。"""
    return play_auto()


@router.post("/pause")
def api_pause():
    """暂停当前播放。"""
    return pause()


@router.post("/resume")
def api_resume():
    """继续播放。"""
    return resume()


@router.post("/stop")
def api_stop():
    """停止播放。"""
    return stop()


# ======================== 状态 ========================

@router.get("/status")
def api_get_status():
    """获取当前播放状态。"""
    return get_status()


# ======================== 日志 ========================

@router.get("/logs")
def api_get_logs():
    """获取讲解和问答日志。"""
    tour = read_tour_log()
    qa = read_qa_log()
    parts = []
    if tour:
        parts.append("========== 讲解日志 ==========\n" + tour)
    if qa:
        parts.append("========== 问答日志 ==========\n" + qa)
    content = "\n\n".join(parts) if parts else ""
    return {"content": content}


# ======================== 机器人控制（V1.5） ========================

@router.get("/robot/status")
def api_robot_status():
    """获取机器人连接状态和可用动作。"""
    return {
        "available": robot_available(),
        "motionEnabled": ENABLE_MOTION,
        "motions": get_motion_list(),
    }


@router.post("/robot/motion/{motion_type}")
def api_execute_motion(motion_type: str):
    """执行机器人动作（stand / turn_left / turn_right / forward / backward / wave / stop）。"""
    result = execute_motion(motion_type)
    # 广播机器人状态变化
    try:
        from app.main import broadcast
        broadcast("robot_state", {
            "motion": motion_type,
            "success": result.get("success", False),
            "available": robot_available(),
        })
    except Exception:
        pass
    return result


# ======================== 语音问答（V2.0） ========================

@router.post("/ask/text")
def api_ask_text(body: dict):
    """文字问答（Web 页面输入）。"""
    question = body.get("question", "").strip()
    if not question:
        return {"success": False, "answer": "请输入问题"}

    try:
        result = ask_rag(question)
        save_qa_log(question, result["answer"])
        _broadcast_qa(question, result["answer"], result["method"])
        return {
            "success": True,
            "answer": result["answer"],
            "method": result["method"],
        }
    except Exception as e:
        return {"success": False, "answer": f"问答服务暂时不可用：{e}"}


@router.post("/ask/voice")
def api_ask_voice(file: UploadFile = File(...)):
    """语音问答（上传音频文件 → ASR → RAG → 返回回答）。"""
    # 保存上传的音频
    from app.core.config import AUDIO_DIR
    audio_path = AUDIO_DIR / f"voice_input_{int(__import__('time').time())}.wav"
    with open(audio_path, "wb") as f:
        f.write(file.file.read())

    # ASR 语音识别
    asr_result = transcribe(str(audio_path))
    if not asr_result["success"]:
        return {
            "success": False,
            "answer": f"语音识别失败：{asr_result['text']}",
            "asrText": "",
        }

    question = asr_result["text"]
    if not question.strip():
        return {"success": False, "answer": "未识别到语音内容", "asrText": ""}

    # RAG 问答
    try:
        result = ask_rag(question)
        save_qa_log(question, result["answer"])
        _broadcast_qa(question, result["answer"], result["method"])
        return {
            "success": True,
            "asrText": question,
            "answer": result["answer"],
            "method": result["method"],
        }
    except Exception as e:
        return {
            "success": False,
            "answer": f"问答服务暂时不可用：{e}",
            "asrText": question,
        }


@router.get("/system/info")
def api_system_info():
    """系统综合信息（知识库、ASR、机器人状态）。"""
    return {
        "qa": get_qa_stats(),
        "asr": get_asr_status(),
        "robot": {
            "available": robot_available(),
            "motionEnabled": ENABLE_MOTION,
        },
    }
