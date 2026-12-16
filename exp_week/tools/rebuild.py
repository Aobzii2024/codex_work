"""从已归档的正式实验数据重建文档。输出在 build，不替换已提交的报告。"""

import argparse
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument(
    "--word", action="store_true", help="用桌面 Word 渲染并检查评分页、源码、表格和分页"
)
args = parser.parse_args()
tools = Path(__file__).resolve().parent
steps = ["bench", "draw", "report", "guide"]
if args.word:
    steps += ["render", "check_report"]
for step in steps:
    subprocess.run(
        [sys.executable, "-X", "utf8", str(tools / (step + ".py"))],
        cwd=tools.parent,
        check=True,
    )
