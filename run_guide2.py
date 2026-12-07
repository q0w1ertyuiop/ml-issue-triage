# -*- coding: utf-8 -*-
"""
一键运行指南二流水线
====================
双击本文件，或在 PowerShell 里运行：
    python run_guide2.py

它会依次执行 src/01 ~ src/05，跑完自动告诉你结果。
"""
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")

STEPS = [
    "01_inventory_and_quality.py",
    "02_merge_sources.py",
    "03_eda.py",
    "04_build_candidates.py",
    "05_finalize.py",
]

def main():
    python = sys.executable
    for step in STEPS:
        path = os.path.join(SRC, step)
        print("\n" + "=" * 60)
        print(f">>> 运行 {step}")
        print("=" * 60)
        r = subprocess.run([python, path], cwd=HERE)
        if r.returncode != 0:
            print(f"\n[失败] {step} 退出码 {r.returncode}")
            print("请把上面的报错信息发给 AI 助手修复。")
            input("按回车退出...")
            return
    print("\n" + "=" * 60)
    print("✅ 全部跑完！产物在 data/interim/, data/processed/, reports/")
    print("=" * 60)
    input("按回车退出...")

if __name__ == "__main__":
    main()
