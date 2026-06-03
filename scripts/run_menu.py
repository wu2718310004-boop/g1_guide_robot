#!/usr/bin/env python3
"""菜单式导览演示。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.guide import (
    do_section_summary,
    do_qa,
    read_qa_log,
    save_qa_log,
    get_welcome_text,
    get_bye_text,
)
from app.services.speech import speak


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
            speak(get_welcome_text())

        elif choice == "2":
            do_section_summary("公司简介", "company_intro.md", "请介绍公司简介。")

        elif choice == "3":
            do_section_summary("业务范围", "products.md", "请介绍公司业务范围。")

        elif choice == "4":
            do_section_summary("项目案例", "project_cases.md", "请介绍公司项目案例。")

        elif choice == "5":
            question = input("\n请输入来客问题：").strip()
            if not question:
                continue
            print("正在思考...")
            answer = do_qa(question)
            speak(answer)

        elif choice == "6":
            print("\n========== 问答日志 ==========")
            print(read_qa_log())
            print("========== 日志结束 ==========")

        elif choice in ["q", "quit", "exit", "退出"]:
            speak(get_bye_text())
            break

        else:
            print("无效选择，请重新输入。")


if __name__ == "__main__":
    main()
