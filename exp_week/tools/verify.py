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
    largest = []
    for i, chunk in re.findall(r"(?m)^[ \t]*(\d+)\s*\|([ \d]+)$", s):
        assert int(i) == len(largest) + 1
        largest.extend(map(int, chunk.split()))
    assert (
        len(largest) == 1000
        and sorted(largest, reverse=True) == largest
        and largest[-1] == 1073740819
    )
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


if __name__ == "__main__":
    old, _, _ = parse(ev / "旧版完整输出.txt", True)
    if len(sys.argv) == 1:
        assert json.loads(
            (ev / "旧版规范化基准.json").read_text("utf-8-sig")
        ) == json.loads(json.dumps(old))
    else:
        cur, s, p = parse(sys.argv[1])
        for k in cur.keys() - {"top"}:
            assert cur[k] == old[k], k
        print("正态名单与独立排序一致，千项和校园结果与旧版一致")
        print(
            "示例序号",
            s.index((0, 4, 5, 6, 7, 9, 10, 8, 11, 12, 1)) + 1,
            p.index(((0, 4, 6, 5, 9, 2), (1, 12, 11, 8, 10, 7, 3))) + 1,
        )
