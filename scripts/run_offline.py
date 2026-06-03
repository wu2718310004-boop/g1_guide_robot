#!/usr/bin/env python3
"""离线固定讲解演示（读预写稿，不调 LLM）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.guide import do_offline_item, OFFLINE_ITEMS
from app.services.speech import speak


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
    title, _ = OFFLINE_ITEMS[index]
    print(f"\n========== {title} ==========")
    text = do_offline_item(index)
    print("机器人：", text)
    speak(text)


def main():
    while True:
        print_menu()
        choice = input("请选择：").strip().lower()

        if choice in ["1", "2", "3", "4", "5", "6"]:
            play_item(int(choice) - 1)

        elif choice == "a":
            for i in range(len(OFFLINE_ITEMS)):
                input(f"\n按 Enter 播放：{OFFLINE_ITEMS[i][0]}")
                play_item(i)

        elif choice in ["q", "quit", "exit", "退出"]:
            print("离线演示结束。")
            break

        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()
