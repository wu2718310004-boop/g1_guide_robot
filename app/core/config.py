"""
统一配置：路径、API、模型参数。
所有模块从这里读取配置，不再硬编码路径。
"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 子目录
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"
SPEECHES_DIR = PROJECT_ROOT / "speeches"
STORAGE_DIR = PROJECT_ROOT / "storage"
LOG_DIR = STORAGE_DIR / "logs"
AUDIO_DIR = STORAGE_DIR / "audio"

# 运行时产物
LOG_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# LLM 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# TTS 配置
ENABLE_TTS = os.getenv("ENABLE_TTS", "0") == "1"
TTS_ENGINE = os.getenv("TTS_ENGINE", "edge-tts")  # edge-tts 或 espeak

# 知识库文件列表
KNOWLEDGE_FILES = ["company_intro.md", "products.md", "faq.md", "forbidden.md"]
