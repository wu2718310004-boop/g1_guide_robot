"""知识库加载工具。"""
from typing import List, Optional
from app.core.config import KNOWLEDGE_DIR, KNOWLEDGE_FILES


def read_text(filename: str) -> str:
    """读取 knowledge/ 下的单个文件，不存在则返回空字符串。"""
    path = KNOWLEDGE_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def load_knowledge(files: Optional[List[str]] = None) -> str:
    """加载知识库所有文件，拼接为一段完整文本供 LLM 使用。"""
    file_list = files or KNOWLEDGE_FILES
    parts = []
    for name in file_list:
        content = read_text(name)
        if content:
            parts.append(f"\n--- {name} ---\n{content}")
    return "\n".join(parts)
