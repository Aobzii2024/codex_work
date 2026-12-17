import csv
import datetime
import json
import statistics as st
import re
import subprocess as sp
import sys

from verify import ev, here


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


output = here.parent / "build"
output.mkdir(exist_ok=True)
if sys.argv[1:] == ["--run"]:
    ev = output / "benchmark"
    ev.mkdir(exist_ok=True)
    flags = "-std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -I.".split()
    for module, source in [("a2", "top.cpp"), ("b2", "campus.cpp")]:
        sp.run(
            [
                "g++",
                *flags,
                "tests/test_" + module + ".cpp",
                source,
                "-o",
                str(output / ("test_" + module + ".exe")),
            ],
            cwd=here.parent / "code",
            check=True,
        )
    logs = []
    for name in ["A2", "B2"]:
        logs.append(name + " 开始 " + now())
        with (
            (ev / (name + "实验数据.csv")).open("wb") as out,
            (ev / (name + "运行日志.txt")).open("wb") as err,
        ):
            sp.run(
                [output / ("test_" + name.lower() + ".exe")],
                stdout=out,
                stderr=err,
                cwd=here.parent / "code",
                timeout=75,
                check=True,
            )
        logs.append(name + " 结束 " + now() + "  退出码 0")
    with (ev / "成绩分布对照.csv").open("wb") as out:
        sp.run([output / "test_a2.exe", "--scores"], stdout=out, check=True)
    (ev / "times.txt").write_text("\n".join(logs), "utf8")
a, b = [
    list(
        csv.DictReader(
            (ev / (name + "实验数据.csv")).read_text("utf-8-sig").splitlines()
        )
    )
    for name in ("A2", "B2")
]
groups = {}
for row in a:
    n, k = int(row["n"]), int(row["k"])
    assert row["verified"] == "1" and float(row["elapsed_us"]) > 0
    assert int(row["storage_bytes"]) == (n if row["algorithm"] == "sort" else k) * 4
    assert row["order"] == ("sort_first" if int(row["repeat"]) % 2 else "heap_first")
    groups.setdefault((row["series"], n, k), []).append(row)
assert len(a) == 160 and len(groups) == 8
res = []
for (series, n, k), rows in groups.items():
    sort, heap = (
        [float(r["elapsed_us"]) for r in rows if r["algorithm"] == f]
        for f in ["sort", "heap"]
    )
    assert len(sort) == len(heap) == 10 and len(set(r["replaced"] for r in rows)) == 2
    repl = int(next(r["replaced"] for r in rows if r["algorithm"] == "heap"))
    res.append(
        [
            series,
            n,
            k,
            st.mean(sort),
            st.median(sort),
            st.mean(heap),
            st.median(heap),
            st.mean(sort) / st.mean(heap),
            repl,
            n * 4,
            k * 4,
        ]
    )
assert len(b) == 10
ar = []
ma = []
for i, row in enumerate(b):
    assert (
        int(row["batch"]) == i + 1
        and int(row["rounds"]) == 100
        and int(row["comparisons_per_round"]) == 50344
        and int(row["legal_pairs_per_round"]) == 10
    )
    ar.append(int(row["bool_array_total_us"]) / 100)
    ma.append(int(row["mask_total_us"]) / 100)
stats = [
    st.mean(ar),
    st.median(ar),
    st.mean(ma),
    st.median(ma),
    st.mean(ar) / st.mean(ma),
]
print(*res, stats, ar, ma, sep="\n")
if sys.argv[1:] == ["--run"]:
    output = ev
with (output / "实验汇总.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "系列",
            "N",
            "K",
            "基准均值_us",
            "基准中位_us",
            "优化均值_us",
            "优化中位_us",
            "均值加速比",
            "替换次数",
            "全量元素_B",
            "堆元素_B",
        ]
    )
    for row in res + [["B2 每批折算至单轮", "", "", *stats, "", "", ""]]:
        w.writerow([f"{x:.4f}" if type(x) == float else x for x in row])
rows = list(csv.DictReader((ev / "成绩分布对照.csv").read_text("utf-8-sig").splitlines()))
assert len(rows) == 40
dist = {}
for index, row in enumerate(rows):
    turn = index // 2 + 1
    assert int(row["round"]) == turn and int(row["seed"]) == 41 + turn
    assert int(row["position"]) == index % 2 + 1 and row["verified"] == "1"
    assert row["distribution"] == ("normal" if (turn + index) % 2 == 0 else "original")
    assert float(row["generate_us"]) > 0 and float(row["select_us"]) > 0
for kind in ("original", "normal"):
    group = [row for row in rows if row["distribution"] == kind]
    dist[kind] = [st.median(float(row[k]) for row in group)
                  for k in ("generate_us", "select_us", "replaced", "high_count", "cutoff_cents")]
data = dict(a=res, b=stats, ar=ar, ma=ma, dist=dist)
if sys.argv[1:] != ["--run"]:
    # 菜单耗时与正文截图取自同一轮交互，独立基准只用于算法对照。
    session = (ev / "截图完整输出.txt").read_text("utf-8-sig")
    menu = re.findall(r"耗时\s+([0-9.]+) 微秒", session)
    assert len(menu) == 5, menu
    data["menu"] = list(map(float, menu))
(output / "stats.json").write_text(json.dumps(data), "utf8")
