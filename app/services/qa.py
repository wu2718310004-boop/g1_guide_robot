"""DeepSeek 问答服务（RAG 增强版）。"""
import json
import requests
from app.core.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, LLM_MODEL
from app.services.knowledge_store import (
    faq_match,
    retrieve_context,
    get_store_stats,
)
from app.utils.knowledge import load_knowledge

SYSTEM_PROMPT_RAG = """你是黑龙江大数据产业发展有限公司展厅的智能导览机器人。

回答要求：
1. 只根据下方【参考资料】回答，不要编造。
2. 回答要简洁、礼貌、专业，适合对外来访客户。
3. 如果问题涉及财务、合同、客户隐私、内部价格、未公开产品、人事薪酬、账号密码、安全架构细节等内容，请拒绝回答，并建议联系工作人员。
4. 回答尽量控制在 150 字以内，适合后续语音播报。
5. 如果参考资料不足以回答问题，请礼貌地说"这个问题我需要确认一下，建议您联系工作人员了解更多"。

参考资料：
{knowledge}"""

SYSTEM_PROMPT_FULL = """你是黑龙江大数据产业发展有限公司展厅的智能导览机器人。

回答要求：
1. 只根据公司资料回答。
2. 回答要简洁、礼貌、专业，适合对外来访客户。
3. 不要编造资料中没有的信息。
4. 如果问题涉及财务、合同、客户隐私、内部价格、未公开产品、人事薪酬、账号密码、安全架构细节等内容，请拒绝回答，并建议联系工作人员。
5. 回答尽量控制在 150 字以内，适合后续语音播报。

公司资料：
{knowledge}"""


def ask_deepseek(question: str, knowledge: str) -> str:
    """调用 DeepSeek API 生成回答。无 API Key 时抛出异常，方便上层降级。"""
    if not DEEPSEEK_API_KEY:
        raise RuntimeError("未检测到 DEEPSEEK_API_KEY，请先设置环境变量。")

    # 根据知识量选择 prompt
    if len(knowledge) < 500:
        template = SYSTEM_PROMPT_RAG
    else:
        template = SYSTEM_PROMPT_FULL

    system_prompt = template.format(knowledge=knowledge)

    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/chat/completions",
        headers={
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            "temperature": 0.3,
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


def ask_rag(question: str) -> dict:
    """RAG 增强问答：FAQ 匹配 → 知识库检索 → LLM 生成。

    返回 {"answer": str, "source": str, "method": str}
    """
    # 1. FAQ 精确匹配（最快）
    faq_answer = faq_match(question)
    if faq_answer:
        return {
            "answer": faq_answer,
            "source": "faq",
            "method": "faq_match",
        }

    # 2. RAG 检索（精准）
    context = retrieve_context(question, top_k=3)
    if context:
        try:
            answer = ask_deepseek(question, context)
            return {
                "answer": answer,
                "source": "knowledge_base",
                "method": "rag",
            }
        except Exception:
            pass  # RAG 失败，降级到全量知识库

    # 3. 全量知识库（兜底）
    try:
        full_knowledge = load_knowledge()
        answer = ask_deepseek(question, full_knowledge)
        return {
            "answer": answer,
            "source": "full_knowledge",
            "method": "full",
        }
    except Exception as e:
        raise RuntimeError(f"问答服务不可用：{e}")


def get_qa_stats() -> dict:
    """返回问答系统统计信息。"""
    store_stats = get_store_stats()
    return {
        "apiConfigured": bool(DEEPSEEK_API_KEY),
        "model": LLM_MODEL,
        "knowledgeBase": store_stats,
    }
