"""核对两份离线读物中的逐行源码和校园示例。"""

import json
import re

from verify import ev, names, parse

report = ev.parent
code = report.parent / "code"


def data(page, key):
    text = (report / page).read_text("utf-8")
    match = re.search(rf'<script type="application/json" id="{key}">(.*?)</script>', text, re.S)
    assert match, page
    return json.loads(match[1])


files = data("code_explain.html", "source")
expected = {p.relative_to(code).as_posix() for p in code.rglob("*") if p.suffix in {".cpp", ".h", ".bat"}}
assert len(files) == len(expected) and {f["file"] for f in files} == expected
for file in files:
    path = code / file["file"]
    lines = file["lines"]
    assert [s for s, _ in lines] == path.read_text("utf-8").splitlines(), path
    assert all(note.strip() for _, note in lines), path
print("源码与讲解核对通过", len(files), "个文件", sum(len(f["lines"]) for f in files), "行")

graph = data("thinking.html", "campus")
result, singles, pairs = parse(ev / "截图完整输出.txt")
assert graph["names"] == names
edges = [[i, j] for i, row in result["adj"].items() for j in row if i < j]
assert sorted(graph["edges"]) == sorted(edges)
for key, routes, examples in [("singles", singles, (6, 45)), ("pairs", pairs, (2, 6, 9))]:
    assert set(graph[key]) == {str(i) for i in examples}
    for i in examples:
        assert graph[key][str(i)] == json.loads(json.dumps(routes[i - 1]))
print("校园图和五条示例记录核对通过")
