#!/usr/bin/env python3
import os
import subprocess
from pathlib import Path


BASE_DIR = Path.home() / "g1_guide_robot"
SPEECH_DIR = BASE_DIR / "speeches"


ITEMS = [
    ("欢迎语", "welcome.txt"),
    ("公司简介", "company_intro.txt"),
    ("业务范围", "business_scope.txt"),
    ("AI 应用", "ai_application.txt"),
    ("项目案例", "project_cases.txt"),
    ("结束语", "goodbye.txt"),
]


def read_speech(filename):
    path = SPEECH_DIR / filename
    return path.read_text(encoding="utf-8").strip()


def speak(text):
    print("\n机器人：", text)

    if os.getenv("ENABLE_TTS", "1") != "1":
        return

    try:
        subprocess.run(["espeak-ng", "-v", "zh", text], check=False)
    except Exception as e:
        print("语音播报失败，已跳过：", e)


def print_menu():
    print("""
========== 离线固定讲解演示 ==========

1. 欢迎语
2. 公司简介
3. 业务范围
4. AI 应用
5. 项目案例
6. 结束语
a. 自动播放全部
q. 退出

====================================
""")


def play_item(index):
    title, filename = ITEMS[index]
    print(f"\n========== {title} ==========")
    text = read_speech(filename)
    speak(text)


def main():
    while True:
        print_menu()
        choice = input("请选择：").strip().lower()

        if choice in ["1", "2", "3", "4", "5", "6"]:
            play_item(int(choice) - 1)

        elif choice == "a":
            for i in range(len(ITEMS)):
                input(f"\n按 Enter 播放：{ITEMS[i][0]}")
                play_item(i)

        elif choice in ["q", "quit", "exit", "退出"]:
            print("离线演示结束。")
            break

        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()
