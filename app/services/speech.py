"""语音合成服务（TTS）。"""
import subprocess
import asyncio
import edge_tts
from app.core.config import AUDIO_DIR, ENABLE_TTS, TTS_ENGINE


AUDIO_FILE = AUDIO_DIR / "guide_answer.mp3"


def speak_espeak(text: str) -> None:
    """使用 espeak-ng 本地播报。"""
    try:
        subprocess.run(["espeak-ng", "-v", "zh", text], check=False)
    except Exception:
        pass


def speak_edge_tts_sync(text: str) -> None:
    """使用 Edge TTS 生成 mp3 并播放。"""
    try:
        cmd = [
            "edge-tts",
            "--text", text,
            "--voice", "zh-CN-XiaoxiaoNeural",
            "--write-media", str(AUDIO_FILE),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        subprocess.run(["mpg123", "-q", str(AUDIO_FILE)], check=False)
    except Exception:
        pass


async def speak_edge_tts_async(text: str) -> None:
    """使用 edge-tts Python 库异步合成并播放。"""
    try:
        communicate = edge_tts.Communicate(
            text=text,
            voice="zh-CN-XiaoxiaoNeural",
        )
        await communicate.save(str(AUDIO_FILE))
        subprocess.run(["mpg123", "-q", str(AUDIO_FILE)])
    except Exception:
        pass


def speak(text: str) -> None:
    """统一的语音播报入口。根据配置选择引擎。"""
    if not ENABLE_TTS:
        return

    if TTS_ENGINE == "edge-tts":
        speak_edge_tts_sync(text)
    else:
        speak_espeak(text)
