#!/usr/bin/env python3
import os
import sys
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime

import requests

from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.g1.loco.g1_loco_client import LocoClient


BASE_DIR = Path.home() / "g1_guide_robot"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "qa_log.txt"

LOG_DIR.mkdir(parents=True, exist_ok=True)


def read_text(name):
    path = KNOWLEDGE_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def load_knowledge():
    files = ["company_intro.md", "products.md", "faq.md", "forbidden.md"]
    return "\n".join([f"\n--- {name} ---\n{read_text(name)}" for name in files])


def save_log(question, answer):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n[{now}]\n")
        f.write(f"来客：{question}\n")
        f.write(f"机器人：{answer}\n")


def ask_deepseek(knowledge, question):
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("LLM_MODEL", "deepseek-chat")

    if not api_key:
        print("未检测到 DEEPSEEK_API_KEY，请先执行：")
        print("export DEEPSEEK_API_KEY='你的公司API_KEY'")
        sys.exit(1)

    system_prompt = f"""
你是黑龙江大数据产业发展有限公司展厅的智能导览机器人。

回答要求：
1. 只根据公司资料回答。
2. 回答要简洁、礼貌、专业，适合对外来访客户。
3. 不要编造资料中没有的信息。
4. 如果问题涉及财务、合同、客户隐私、内部价格、未公开产品、人事薪酬、账号密码、安全架构细节等内容，请拒绝回答，并建议联系工作人员。
5. 回答尽量控制在 150 字以内，适合后续语音播报。

公司资料：
{knowledge}
"""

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


def speak_optional(text):
    if os.getenv("ENABLE_TTS", "0") != "1":
        return

    audio_file = LOG_DIR / "guide_answer.mp3"
    cmd = [
        "edge-tts",
        "--text", text,
        "--voice", "zh-CN-XiaoxiaoNeural",
        "--write-media", str(audio_file),
    ]

    try:
        subprocess.run(cmd, check=True)
        subprocess.run(["mpg123", "-q", str(audio_file)], check=False)
    except Exception as e:
        print("语音播报失败，已跳过：", e)


def init_robot(network_interface):
    print("初始化 G1，网卡：", network_interface)
    ChannelFactoryInitialize(0, network_interface)

    client = LocoClient()
    client.SetTimeout(10.0)
    client.Init()

    return client


def robot_stand(client):
    print("G1 站立 Squat2StandUp")
    ret = client.Squat2StandUp()
    print("Squat2StandUp ret =", ret)
    time.sleep(4.0)


def robot_sit(client):
    print("G1 坐下 StandUp2Squat")
    ret = client.StandUp2Squat()
    print("StandUp2Squat ret =", ret)
    time.sleep(3.0)


def main():
    if len(sys.argv) < 2:
        print("用法：python3 scripts/guide_robot_stand.py 网卡名")
        print("示例：python3 scripts/guide_robot_stand.py ens33")
        sys.exit(1)

    network_interface = sys.argv[1]

    print("加载公司资料...")
    knowledge = load_knowledge()

    client = init_robot(network_interface)

    try:
        robot_stand(client)

        welcome = "您好，欢迎来到黑龙江大数据产业发展有限公司。我是智能导览助手，您可以向我询问公司介绍、业务范围和项目案例。"
        print("机器人：", welcome)
        speak_optional(welcome)

        while True:
            question = input("\n来客问题，输入 q 退出：").strip()

            if question.lower() in ["q", "quit", "exit", "退出", "结束"]:
                bye = "本次导览结束，感谢您的来访。"
                print("机器人：", bye)
                speak_optional(bye)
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
            speak_optional(answer)

    except KeyboardInterrupt:
        print("\n检测到 Ctrl+C，准备退出")

    finally:
        robot_sit(client)
        print("导览结束")


if __name__ == "__main__":
    main()
