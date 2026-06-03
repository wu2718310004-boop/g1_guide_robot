"""RAG 知识库服务：文档切片、向量检索、上下文组装。
不依赖 ChromaDB，使用轻量级 TF-IDF + 关键词匹配。
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import List, Dict

from app.core.config import KNOWLEDGE_DIR, KNOWLEDGE_FILES, STORAGE_DIR

# 向量索引缓存文件
INDEX_FILE = STORAGE_DIR / "knowledge_index.json"


# ======================== 文档切片 ========================

def _split_document(content: str, source: str) -> List[Dict]:
    """把一篇文档按标题和段落切成小块。"""
    chunks = []
    # 按 ## 标题分割
    sections = re.split(r'\n(?=##?\s)', content)

    for section in sections:
        section = section.strip()
        if not section:
            continue

        # 提取标题
        title_match = re.match(r'^##?\s*(.+)', section)
        title = title_match.group(1).strip() if title_match else source

        # 去掉太短的片段
        text = section
        if len(text) < 20:
            continue

        # 如果片段太长（>500字），按段落再切一次
        if len(text) > 500:
            paragraphs = text.split('\n\n')
            for para in paragraphs:
                para = para.strip()
                if len(para) >= 20:
                    chunks.append({
                        "source": source,
                        "title": title,
                        "text": para,
                    })
        else:
            chunks.append({
                "source": source,
                "title": title,
                "text": text,
            })

    return chunks


def load_and_chunk() -> List[Dict]:
    """加载所有知识库文件并切成小块。"""
    all_chunks = []
    for filename in KNOWLEDGE_FILES:
        filepath = KNOWLEDGE_DIR / filename
        if not filepath.exists():
            continue
        content = filepath.read_text(encoding="utf-8")
        chunks = _split_document(content, filename)
        all_chunks.extend(chunks)
    return all_chunks


# ======================== 关键词检索 ========================

def _tokenize(text: str) -> set:
    """中文分词（简易版：按标点和空格分割，提取2-4字词组）。"""
    # 去标点
    clean = re.sub(r'[^一-鿿\w]', ' ', text.lower())
    words = clean.split()
    tokens = set(words)
    # 加 2-gram（中文词组）
    chars = re.sub(r'\s+', '', clean)
    for i in range(len(chars) - 1):
        tokens.add(chars[i:i+2])
    for i in range(len(chars) - 2):
        tokens.add(chars[i:i+3])
    return tokens


def _keyword_score(query_tokens: set, chunk_tokens: set) -> float:
    """计算查询和文档片段的关键词匹配得分。"""
    if not query_tokens:
        return 0.0
    overlap = query_tokens & chunk_tokens
    return len(overlap) / len(query_tokens)


def retrieve(query: str, top_k: int = 3) -> List[Dict]:
    """根据查询检索最相关的知识库片段。"""
    chunks = load_and_chunk()
    if not chunks:
        return []

    query_tokens = _tokenize(query)

    scored = []
    for chunk in chunks:
        chunk_tokens = _tokenize(chunk["text"])
        score = _keyword_score(query_tokens, chunk_tokens)
        if score > 0:
            scored.append((score, chunk))

    # 按得分排序，取 top_k
    scored.sort(key=lambda x: x[0], reverse=True)

    return [c for _, c in scored[:top_k]]


def retrieve_context(query: str, top_k: int = 3) -> str:
    """检索并组装为 LLM 上下文。"""
    chunks = retrieve(query, top_k)
    if not chunks:
        return ""

    parts = []
    for i, chunk in enumerate(chunks, 1):
        parts.append(f"[资料{i}] 来源：{chunk['title']}\n{chunk['text']}")

    return "\n\n".join(parts)


# ======================== FAQ 精确匹配 ========================


def _load_faq() -> List[Dict]:
    """解析 FAQ 文档中的 Q&A 对。"""
    faq_path = KNOWLEDGE_DIR / "faq.md"
    if not faq_path.exists():
        return []

    content = faq_path.read_text(encoding="utf-8")
    pairs = []
    # 匹配 Q: ... A: ... 模式
    pattern = re.compile(r'Q:\s*(.+?)\nA:\s*(.+?)(?=\n\n|\nQ:|\Z)', re.DOTALL)
    for match in pattern.finditer(content):
        question = match.group(1).strip()
        answer = match.group(2).strip()
        pairs.append({"question": question, "answer": answer})

    return pairs


def faq_match(query: str) -> str | None:
    """精确匹配 FAQ 中的问题。匹配成功返回答案，否则返回 None。"""
    faq = _load_faq()
    query_clean = query.strip().lower()

    # 精确匹配
    for item in faq:
        if item["question"].lower() in query_clean or query_clean in item["question"].lower():
            return item["answer"]

    # 关键词重叠匹配（需高度重叠才采用）
    query_tokens = _tokenize(query)
    for item in faq:
        item_tokens = _tokenize(item["question"])
        overlap = len(query_tokens & item_tokens)
        if overlap >= 3 and overlap / len(item_tokens) > 0.5:
            return item["answer"]

    return None


# ======================== 统计 ========================

def get_store_stats() -> dict:
    """返回知识库统计信息。"""
    chunks = load_and_chunk()
    faq = _load_faq()
    return {
        "totalFiles": len(KNOWLEDGE_FILES),
        "totalChunks": len(chunks),
        "faqPairs": len(faq),
        "files": [f for f in KNOWLEDGE_FILES],
    }
