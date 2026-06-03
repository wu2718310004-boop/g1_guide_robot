#!/usr/bin/env python3
"""固定路线导览演示（按预设点位顺序讲解）。"""
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.guide import do_route_point, ROUTE
from app.services.speech import speak


def main():
    print("开始固定路线导览演示。")
    print("每到一个点位前，需要按 Enter 继续。")

    for index, point in enumerate(ROUTE):
        print(f"\n========== 点位 {index + 1}：{point['name']} ==========")
        input("按 Enter 开始讲解该点位...")

        print("正在生成讲解词...")
        content = do_route_point(index)
        print("机器人：", content)
        speak(content)
        time.sleep(1)

    print("\n固定路线导览演示结束。")


if __name__ == "__main__":
    main()
