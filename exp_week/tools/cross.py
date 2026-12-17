import json
import re
import subprocess
import sys

from verify import ev, parse

web = next(ev.parent.glob("03*.html")).read_text("utf8")
cur, s, p = parse(sys.argv[1] if len(sys.argv) > 1 else ev / "新版完整输出.txt")
all_values = json.loads(re.search('id="billion-data">(.*?)</script>', web, re.S)[1])
assert all_values == json.loads((ev / "旧版规范化基准.json").read_text("utf-8-sig"))["largest"]
assert all_values[:3] + all_values[-3:] == cur["largest"]
code = (
    web[web.index("const ID_BITS") : web.index("const heapState")]
    + web[web.index("const NODE_NAMES") : web.index("const campusState")]
    + """
console.log(JSON.stringify([HEAP_DATA.finalSorted,HEAP_DATA.replacements.length,BASE_CAMPUS,EXAMPLE_SINGLE,EXAMPLE_PAIR,EDGES]))
"""
)
a, r, c, es, ep, edges = json.loads(
    subprocess.check_output(["node", "-"], input=code.encode())
)
assert [
    (str(i), f"{v['ticket']:05}", f"{v['cents'] / 100:.2f}") for i, v in enumerate(a, 1)
] == cur["top"] and r == 67
assert [tuple(v["nodes"]) for v in c["singles"]] == s and [
    (tuple(v["a"]["nodes"]), tuple(v["b"]["nodes"])) for v in c["pairs"]
] == p
assert tuple(es) == s[5] and tuple(map(tuple, ep)) == p[5]
assert sorted([sorted(e) for e in edges]) == sorted(
    [[x, y] for x, l in cur["adj"].items() for y in l if x < y]
)
assert c["calls"] == 4744 and c["comparisons"] == 50344
print(
    "HTML 对照通过，前十、首尾六项、23 条边、45 条路线和 10 组方案顺序全部相同。示例均为第 6 项。",
    [sum(1 << v for v in x) for x in ep],
)
