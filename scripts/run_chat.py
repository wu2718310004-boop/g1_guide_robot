#!/usr/bin/env python3
"""交互式知识库问答（命令行版）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.qa import ask_deepseek
from app.services.speech import speak
from app.services.guide import save_qa_log, get_welcome_text, get_bye_text
from app.utils.knowledge import load_knowledge


def main():
    print("加载公司资料...")
    knowledge = load_knowledge()

    welcome = get_welcome_text()
    print("机器人：", welcome)
    speak(welcome)

    while True:
        question = input("\n来客问题，输入 q 退出：").strip()
        if question.lower() in ["q", "quit", "exit", "退出", "结束"]:
            bye = get_bye_text()
            print("机器人：", bye)
            speak(bye)
            break
        if not question:
            continue

        print("正在思考...")
        try:
            answer = ask_deepseek(question, knowledge)
        except Exception as e:
            answer = f"抱歉，我现在暂时无法连接问答服务。错误信息是：{e}"

        print("\n机器人：", answer)
        save_qa_log(question, answer)
        speak(answer)


if __name__ == "__main__":
    main()
