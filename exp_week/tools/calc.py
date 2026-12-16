import collections
import csv
import heapq

from verify import ev, parse

D, S, P = parse(ev / "新版完整输出.txt")
state = 42
h = []
changes = []
allkeys = []
for i in range(1, 10001):
    state = (214013 * state + 2531011) & 4294967295
    x = ((state >> 16) & 32767) % 10001
    k = (x, -i)
    allkeys.append(k)
    if len(h) < 10:
        heapq.heappush(h, k)
    elif h[0] < k:
        pre = heapq.heapreplace(h, k)
        changes.append((i, pre, k, h[0]))
print(changes[:2], changes[-3:], len(changes))
l = sorted(allkeys, reverse=True)
print(l[:16])
assert [(f"{-j:05}", f"{v / 100:.2f}") for v, j in l[:10]] == [
    tuple(x[1:]) for x in D["top"]
]
print([sum(c[0] <= i for c in changes) for i in [100, 1000, 5000, 10000]])
print(collections.Counter(sum(i < 4 for i in s) for s in S))
print(
    "walks with 4-6: ",
    sum(any({a, b} == {4, 6} for a, b in zip(s, s[1:])) for s in S),
    sum(any({a, b} == {4, 6} for s in p for a, b in zip(s, s[1:])) for p in P),
)
for i, p in enumerate(P, 1):
    print(i, p, [sum(1 << x for x in r) for r in p])
print("1000th frequency", D["largest"].count(D["largest"][-1]))
print("mask counts", collections.Counter(sum(1 << x for x in s) for s in S))
g = {}
for row in csv.DictReader((ev / "A2实验数据.csv").read_text("utf-8-sig").splitlines()):
    if (
        row["n"] == "1000000"
        and row["k"] in ["10", "100"]
        and row["algorithm"] == "heap"
    ):
        g.setdefault((row["series"], row["k"]), []).append(float(row["elapsed_us"]))
print(g)
