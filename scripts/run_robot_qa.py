#!/usr/bin/env python3
"""G1 站立 + 知识库问答（需要连机器人网线）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.robot import init_robot, robot_stand, robot_sit
from app.services.qa import ask_deepseek
from app.services.speech import speak
from app.services.guide import save_qa_log, get_welcome_text, get_bye_text
from app.utils.knowledge import load_knowledge


def main():
    if len(sys.argv) < 2:
        print("用法：python3 scripts/run_robot_qa.py 网卡名 [--no-sit]")
        print("示例：python3 scripts/run_robot_qa.py ens33")
        sys.exit(1)

    network_interface = sys.argv[1]
    no_sit = "--no-sit" in sys.argv

    print("加载公司资料...")
    knowledge = load_knowledge()

    client = init_robot(network_interface)

    try:
        robot_stand(client)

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

    except KeyboardInterrupt:
        print("\n检测到 Ctrl+C，准备退出")

    finally:
        if not no_sit:
            robot_sit(client)
        print("导览结束")


if __name__ == "__main__":
    main()
