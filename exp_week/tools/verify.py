import json
import math
import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
ev = here.parent / "report" / "实验记录"
names = "北门 南门 西门 东门 体育场 计算机学科楼 三食堂 二食堂 一食堂 图书馆 宿舍楼 教学楼 办公楼".split()


def path(x):
    return tuple(names.index(v.strip()) for v in x.strip().split("→"))


def norm(t):
    return t if t[0] < t[-1] else t[::-1]


def normal_scores(seed=42):
    """独立重放截断正态输入，以整数分档返回 10000 份成绩。"""
    def unit():
        nonlocal seed
        seed = (214013 * seed + 2531011) & 0xffffffff
        return (((seed >> 16) & 32767) + 0.5) / 32768
    for _ in range(10000):
        while True:
            mark = 60 + 12 * math.sqrt(-2 * math.log(unit())) * math.cos(math.tau * unit())
            if 0 <= mark <= 100:
                yield math.floor(mark * 100 + 0.5)
                break


def parse(filename, old=False):
    s = Path(filename).read_text("utf-8-sig")
    top = re.findall(r"(?m)^[ \t]*(\d+)\s+(\d{5})\s+(\d+\.\d\d)[ \t]*$", s)
    assert [int(k) for k, *_ in top] == list(range(1, 11)), top
    if old:
        assert top[-1][1:] == ("02796", "99.91")
    else:
        ranked = sorted(enumerate(normal_scores(), 1), key=lambda x: (-x[1], x[0]))
        assert top == [(str(i), f"{n:05}", f"{v/100:.2f}")
                       for i, (n, v) in enumerate(ranked[:10], 1)]
    if old:
        largest = []
        for i, chunk in re.findall(r"(?m)^[ \t]*(\d+)\s*\|([ \d]+)$", s):
            assert int(i) == len(largest) + 1
            largest.extend(map(int, chunk.split()))
        assert len(largest) == 1000 and sorted(largest, reverse=True) == largest
        assert largest[-1] == 1073740819
    else:
        # 菜单只显示六项。其余 994 项由 test_a2 的 regression 逐项核对。
        ends = re.findall(r"(?m)^ *(前三项|末三项) +(\d+) +(\d+) +(\d+) *$", s)
        assert [r[0] for r in ends] == ["前三项", "末三项"]
        largest = [int(n) for row in ends for n in row[1:]]
        assert len(re.findall(r"\b107374\d{4}\b", s)) == 6
        assert "已处理 1000000000 项" in s and "保留 1000 项" in s
        assert s.count("降序检查通过") == 2
    if "路线  1 |" in s:
        # 单次每行最多两条，两次用加号分隔同组的两趟。两个菜单各有一份编号表。
        legend = re.findall(r"(\d+) (" + "|".join(names) + r")(?=  |\n)", s)
        assert legend == [(str(i), name) for i, name in enumerate(names)] * 2
        routes = re.findall(r"路线 +(\d+) \| (\d+(?:-\d+)+)(?= +路线|[ \t]*$)", s, re.M)
        plans = re.findall(r"方案 +(\d+) \| ([0-9 ]+)\+ ([0-9 ]+)", s)
        assert [int(r[0]) for r in routes] == list(range(1, 46))
        assert [int(r[0]) for r in plans] == list(range(1, 11))
        single = [tuple(map(int, x.split("-"))) for _, x in routes]
        pair = [(tuple(map(int, x.split())), tuple(map(int, y.split()))) for _, x, y in plans]
    else:
        single = [path(x) for x in re.findall(r"(?m)^\s*路线\s*\d+\s+([^\n]+)$", s)]
        pair = [
            (path(x), path(y))
            for x, y in re.findall(
                r"(?m)^\s*方案\s*\d+\s+第一次\s+([^\n]+)\n\s*第二次\s+([^\n]+)$", s
            )
        ]
    adj = {}
    for i, d, v, near in re.findall(
        r"(?m)^[ \t]*(\d+)\s+度\s*(\d+)\s+(\S+)\s*/([^\n]+)$", s
    ):
        assert int(i) == names.index(v) and int(d) == len(near.split())
        adj[int(i)] = sorted(names.index(x) for x in near.split())
    assert len(adj) == 13 and sum(map(len, adj.values())) == 46, adj
    for v in adj:
        assert all(v in adj[u] for u in adj[v])
    assert len(single) == len(set(single)) == (90 if old else 45), len(single)
    assert len(pair) == len(set(pair)) == (40 if old else 10), len(pair)
    for t in single + [q for pp in pair for q in pp]:
        assert t[0] < 4 and t[-1] < 4 and len(set(t)) == len(t)
        assert all(v in adj[u] for u, v in zip(t, t[1:]))
    assert all(set(range(4, 13)) <= set(t) for t in single)
    assert all(sorted(t + u) == list(range(13)) for t, u in pair)
    ns = sorted(set(map(norm, single)))
    np = sorted(set(tuple(sorted([norm(t), norm(u)])) for t, u in pair))
    assert len(ns) == 45 and len(np) == 10
    if old:
        assert set(single) == {q for t in ns for q in [t, t[::-1]]}
        assert set(pair) == {
            (q, r) for t, u in np for q in (t, t[::-1]) for r in (u, u[::-1])
        }
    else:
        assert sorted(single) == ns and sorted(pair) == np
    print(
        "核对通过",
        len(top),
        len(largest),
        len(single),
        len(pair),
        len(adj),
        len(ns),
        len(np),
    )
    return dict(top=top, largest=largest, singles=ns, pairs=np, adj=adj), single, pair


def check_reference(current, reference):
    for k in ("singles", "pairs", "adj"):
        assert current[k] == reference[k], k
    numbers = reference["largest"]
    assert current["largest"] == numbers[:3] + numbers[-3:]


if __name__ == "__main__":
    ref = json.loads((ev / "旧版规范化基准.json").read_text("utf-8-sig"))
    original = ev / "旧版完整输出.txt"
    if len(sys.argv) == 1 and original.exists():
        old, _, _ = parse(original, True)
        assert json.loads(json.dumps(old)) == ref
    else:
        cur, s, p = parse(sys.argv[1] if len(sys.argv) > 1 else ev / "截图完整输出.txt")
        # 交付包只带规范化基准，统一为 JSON 的数组和字符串键再比较。
        check_reference(json.loads(json.dumps(cur)), ref)
        print("正态名单与独立排序一致，首尾六项和校园结果与旧版一致")
        print(
            "示例序号",
            s.index((0, 4, 5, 6, 7, 9, 10, 8, 11, 12, 1)) + 1,
            p.index(((0, 4, 6, 5, 9, 2), (1, 12, 11, 8, 10, 7, 3))) + 1,
        )
