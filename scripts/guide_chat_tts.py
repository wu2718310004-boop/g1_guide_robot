#!/usr/bin/env python3
import os
import sys
import asyncio
import subprocess
from pathlib import Path
from datetime import datetime

import requests
import edge_tts


BASE_DIR = Path.home() / "g1_guide_robot"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
LOG_DIR = BASE_DIR / "logs"
AUDIO_FILE = LOG_DIR / "guide_answer.mp3"

LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "qa_log.txt"


def save_log(question, answer):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}]\n")
        f.write(f"来客：{question}\n")
        f.write(f"机器人：{answer}\n")

def read_text(name):
    path = KNOWLEDGE_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def load_knowledge():
    files = ["company_intro.md", "products.md", "faq.md", "forbidden.md"]
    return "\n".join([f"\n--- {name} ---\n{read_text(name)}" for name in files])


def ask_deepseek(knowledge, question):
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")

    if not api_key:
        print("未检测到 API Key，请先执行：")
        print("export DEEPSEEK_API_KEY='你的公司API_KEY'")
        sys.exit(1)

    system_prompt = f"""
你是黑龙江大数据产业发展有限公司展厅的智能导览机器人。

要求：
1. 只根据公司资料回答。
2. 回答简洁、礼貌、专业，适合语音播报。
3. 不要编造资料里没有的信息。
4. 涉及财务、合同、客户隐私、内部价格、未公开产品等内容时，请拒绝回答，并建议联系工作人员。

公司资料：
{knowledge}
"""

    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": os.getenv("LLM_MODEL", "deepseek-chat"),
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            "temperature": 0.4,
        },
        timeout=60,
    )

    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


async def speak(text):
    try:
        communicate = edge_tts.Communicate(
            text=text,
            voice="zh-CN-XiaoxiaoNeural",
        )
        await communicate.save(str(AUDIO_FILE))
        subprocess.run(["mpg123", "-q", str(AUDIO_FILE)])
    except Exception as e:
        print("语音播报失败，已跳过：", e)


def main():
    print("加载公司资料...")
    knowledge = load_knowledge()

    welcome = "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，您可以向我询问公司介绍、业务范围和项目案例。"
    print("机器人：", welcome)
    asyncio.run(speak(welcome))

    while True:
        question = input("\n来客问题，输入 q 退出：").strip()

        if question.lower() in ["q", "quit", "exit", "退出", "结束"]:
            bye = "本次导览结束，感谢您的来访。"
            print("机器人：", bye)
            asyncio.run(speak(bye))
            break

        if not question:
            continue

        print("正在思考...")
        try:
            answer = ask_deepseek(knowledge, question)
        except Exception as e:
            answer = f"抱歉，我现在暂时无法连接问答服务。错误信息是：{e}"

        print("\n机器人：", answer)
        save_log(question, answer)
        asyncio.run(speak(answer))

if __name__ == "__main__":
    main()
