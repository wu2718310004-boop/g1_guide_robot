#!/usr/bin/env python3
import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime

import requests


BASE_DIR = Path.home() / "g1_guide_robot"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "qa_log.txt"

LOG_DIR.mkdir(parents=True, exist_ok=True)


def read_text(name):
    path = KNOWLEDGE_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def save_log(question, answer):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}]\n")
        f.write(f"来客：{question}\n")
        f.write(f"机器人：{answer}\n")


def speak(text):
    print("\n机器人：", text)

    if os.getenv("ENABLE_TTS", "0") != "1":
        return

    try:
        subprocess.run(["espeak-ng", "-v", "zh", text], check=False)
    except Exception as e:
        print("语音播报失败，已跳过：", e)


def load_all_knowledge():
    files = ["company_intro.md", "products.md", "faq.md", "forbidden.md"]
    return "\n".join([f"\n--- {name} ---\n{read_text(name)}" for name in files])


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
2. 简洁、礼貌、专业，适合对外来访客户。
3. 不要编造资料中没有的信息。
4. 涉及财务、合同、客户隐私、内部价格、未公开产品、人事薪酬、账号密码、安全架构细节等内容时，请拒绝回答，并建议联系工作人员。
5. 回答控制在 150 字以内，适合语音播报。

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
        return f"抱歉，我现在暂时无法连接问答服务。错误信息是：{e}"


def section_summary(title, filename, fallback_question):
    content = read_text(filename).strip()

    if not content:
        answer = ask_deepseek(fallback_question)
        speak(answer)
        save_log(fallback_question, answer)
        return

    question = f"请基于以下资料，用适合展厅导览播报的方式，简洁介绍：{title}\n\n{content}"
    answer = ask_deepseek(question)
    speak(answer)
    save_log(title, answer)


def show_log():
    if not LOG_FILE.exists():
        print("\n暂无问答日志。")
        return

    print("\n========== 问答日志 ==========")
    print(LOG_FILE.read_text(encoding="utf-8"))
    print("========== 日志结束 ==========")


def print_menu():
    print("""
========== G1 公司导览演示菜单 ==========

1. 播放欢迎语
2. 公司简介讲解
3. 业务范围讲解
4. 项目案例讲解
5. 自由问答
6. 查看问答日志
q. 退出

========================================
""")


def main():
    while True:
        print_menu()
        choice = input("请选择：").strip().lower()

        if choice == "1":
            speak("您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，接下来可以为您介绍公司情况、业务范围和项目案例。")

        elif choice == "2":
            section_summary("公司简介", "company_intro.md", "请介绍公司简介。")

        elif choice == "3":
            section_summary("业务范围", "products.md", "请介绍公司业务范围。")

        elif choice == "4":
            section_summary("项目案例", "project_cases.md", "请介绍公司项目案例。")

        elif choice == "5":
            question = input("\n请输入来客问题：").strip()
            if not question:
                continue
            print("正在思考...")
            answer = ask_deepseek(question)
            speak(answer)
            save_log(question, answer)

        elif choice == "6":
            show_log()

        elif choice in ["q", "quit", "exit", "退出"]:
            speak("本次导览演示结束，感谢您的观看。")
            break

        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()
