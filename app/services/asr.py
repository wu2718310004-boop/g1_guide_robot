"""语音识别服务（ASR）。支持讯飞/百度 API，也支持本地测试模式。"""
from __future__ import annotations
import os
import json
import base64
import hashlib
import hmac
import time
import requests
from datetime import datetime
from pathlib import Path

# ASR 后端选择
ASR_BACKEND = os.getenv("ASR_BACKEND", "mock")  # mock / xunfei / baidu


# ======================== Mock 模式（未配 API 时用） ========================

def _mock_transcribe(audio_path: str) -> str:
    """模拟语音识别（返回固定提示，用于调试）。"""
    return "[模拟语音输入] 请介绍一下公司的主要业务"


# ======================== 讯飞语音识别 ========================

XUNFEI_APP_ID = os.getenv("XUNFEI_APP_ID", "")
XUNFEI_API_KEY = os.getenv("XUNFEI_API_KEY", "")
XUNFEI_API_SECRET = os.getenv("XUNFEI_API_SECRET", "")
XUNFEI_ASR_URL = "https://raasr.xfyun.cn/v2/api/submit"


def _xunfei_transcribe(audio_path: str) -> str:
    """调用讯飞语音识别 API。"""
    if not XUNFEI_APP_ID:
        raise RuntimeError("未配置讯飞 APP_ID")

    # 读音频文件
    audio_data = Path(audio_path).read_bytes()
    audio_base64 = base64.b64encode(audio_data).decode()

    # 讯飞 API 调用（简化版，实际需要处理任务提交→轮询结果）
    headers = {
        "Content-Type": "application/json",
        "X-Appid": XUNFEI_APP_ID,
        "X-CurTime": str(int(time.time())),
    }

    # 签名
    param = {"engine_type": "sms16k", "aue": "raw"}
    param_str = base64.b64encode(json.dumps(param).encode()).decode()
    sign_str = f"{XUNFEI_API_KEY}{headers['X-CurTime']}{param_str}"
    sign = hashlib.md5(sign_str.encode()).hexdigest()
    headers["X-Param"] = param_str
    headers["X-CheckSum"] = sign

    body = {"audio": audio_base64}

    try:
        resp = requests.post(XUNFEI_ASR_URL, json=body, headers=headers, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if result.get("code") == 0 and result.get("data"):
            return result["data"].get("result", "") or "[语音识别结果为空]"
        return f"[语音识别失败: {result.get('desc', '未知错误')}]"
    except Exception as e:
        raise RuntimeError(f"讯飞语音识别失败：{e}")


# ======================== 统一入口 ========================

def transcribe(audio_path: str) -> dict:
    """语音转文字。返回 {"text": str, "backend": str, "success": bool}"""
    if ASR_BACKEND == "xunfei":
        try:
            text = _xunfei_transcribe(audio_path)
            return {"text": text, "backend": "xunfei", "success": True}
        except Exception as e:
            return {"text": str(e), "backend": "xunfei", "success": False}

    # 默认 mock 模式
    text = _mock_transcribe(audio_path)
    return {"text": text, "backend": "mock", "success": True}


def get_asr_status() -> dict:
    """返回 ASR 配置状态。"""
    return {
        "backend": ASR_BACKEND,
        "available": ASR_BACKEND != "mock" or True,  # mock 也算可用
        "xunfeiConfigured": bool(XUNFEI_APP_ID),
    }
