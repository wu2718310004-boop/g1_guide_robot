#!/usr/bin/env python3
import os
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime

import requests


BASE_DIR = Path.home() / "g1_guide_robot"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "route_log.txt"

LOG_DIR.mkdir(parents=True, exist_ok=True)


ROUTE = [
    {
        "name": "欢迎区",
        "question": "请用展厅导览口吻，生成一段欢迎来到黑龙江大数据产业发展有限公司的欢迎语。",
    },
    {
        "name": "公司简介区",
        "question": "请介绍黑龙江大数据产业发展有限公司的公司简介。",
    },
    {
        "name": "业务范围区",
        "question": "请介绍公司的主要业务范围。",
    },
    {
        "name": "AI 应用区",
        "question": "请重点介绍公司的 AI 应用相关业务。",
    },
    {
        "name": "项目案例区",
        "question": "请介绍公司的典型项目案例。",
    },
    {
        "name": "结束区",
        "question": "请生成一段简短礼貌的导览结束语。",
    },
]


def read_text(name):
    path = KNOWLEDGE_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def load_all_knowledge():
    files = ["company_intro.md", "products.md", "faq.md", "forbidden.md", "project_cases.md"]
    return "\n".join([f"\n--- {name} ---\n{read_text(name)}" for name in files])


def save_route_log(point_name, content):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}] {point_name}\n")
        f.write(f"{content}\n")


def ask_deepseek(question):
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("LLM_MODEL", "deepseek-chat")

    if not api_key:
        return "未检测到 DEEPSEEK_API_KEY，请先设置公司 API Key。"

    knowledge = load_all_knowledge()

    system_prompt = f"""
你是黑龙江大数据产业发展有限公司展厅的智能导览机器人。

回答要求：
1. 只根据公司资料回答。
2. 简洁、礼貌、专业，适合展厅语音讲解。
3. 不要编造资料中没有的信息。
4. 涉及保密内容时，请拒绝回答并建议联系工作人员。
5. 每段讲解控制在 120 字以内。

公司资料：
{knowledge}
"""

    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            data=json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
                "temperature": 0.3,
            }),
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"抱歉，当前无法连接问答服务。错误信息是：{e}"


def speak(text):
    print("\n机器人：", text)

    if os.getenv("ENABLE_TTS", "0") != "1":
        return

    try:
        subprocess.run(["espeak-ng", "-v", "zh", text], check=False)
    except Exception as e:
        print("语音播报失败，已跳过：", e)


def main():
    print("开始固定路线导览演示。")
    print("每到一个点位前，需要按 Enter 继续。")

    for index, point in enumerate(ROUTE, start=1):
        print(f"\n========== 点位 {index}：{point['name']} ==========")
        input("按 Enter 开始讲解该点位...")

        print("正在生成讲解词...")
        content = ask_deepseek(point["question"])
        speak(content)
        save_route_log(point["name"], content)

        time.sleep(1)

    print("\n固定路线导览演示结束。")
    print("日志保存位置：", LOG_FILE)


if __name__ == "__main__":
    main()
