import csv
import re
import statistics
import zipfile

from verify import ev, here, parse

# 人工读取任务书原图，按小编号端点分组。正式算法以外的独立输入。
EDGES = [
    (0, 4), (0, 5), (1, 8), (1, 11), (1, 12), (2, 5), (2, 9), (2, 11),
    (3, 6), (3, 7), (4, 5), (4, 6), (5, 6), (5, 9), (6, 7), (7, 9),
    (7, 10), (8, 10), (8, 11), (9, 10), (9, 11), (10, 11), (11, 12)
]


root = here.parent
here = root / "build"
materials = root / "materials"
report = here / "02-实验报告.docx"
template = materials / "03-算法与数据结构设计-报告模板.docx"
import pymupdf as fitz
from docx import Document
from PIL import Image, ImageChops

d = Document(report)
ref = Document(template)
old = Document(materials / "原始验收" / "02-实验报告.docx")


def cells(d, n):
    return [[c.text for c in r.cells] for r in d.tables[n].rows]


assert cells(d, 0) == cells(old, 0) and cells(d, 1) == cells(ref, 1)
assert (
    ImageChops.difference(
        Image.open(here / "score.png"), Image.open(here / "final/02.png")
    ).getbbox()
    is None
)
assert len(d.sections) == 2
with zipfile.ZipFile(report) as z, zipfile.ZipFile(template) as q:
    for f in [
        "word/footer1.xml",
        "word/styles.xml",
        "word/numbering.xml",
        "word/media/image1.png",
        "word/embeddings/oleObject1.bin",
        "word/theme/theme1.xml",
    ]:
        assert z.read(f) == q.read(f)
    assert z.testzip() is None
text = "\n".join(p.text for p in d.paragraphs)
assert text.count("请不要删除") == 2 and "搜索树操作程序" not in text
from docx.text.paragraph import Paragraph

prompts = [Paragraph(n, ref).text for n in list(ref._element.body)[215:246]]
assert "\n".join(prompts) in text, "学校模板第七章提示文字不完整"
seen = {}
for i, r in enumerate(d.paragraphs):
    m = re.search(r"附录 A　(\w+\.\w+)　　第 (\d+)–(\d+) 行", r.text)
    if not m:
        continue
    name, l, h = m.groups()
    lines = (root / "code" / name).read_text("utf-8-sig").splitlines()
    assert int(l) == seen.get(name, 0) + 1 and d.paragraphs[i + 1].text == "\n".join(
        lines[int(l) - 1 : int(h)]
    )
    seen[name] = int(h)
assert len(seen) == 8 and sum(seen.values()) == 553
for k in seen:
    assert len((root / "code" / k).read_text("utf8").splitlines()) == seen[k]


def read(n):
    return list(csv.DictReader((ev / n).read_text("utf-8-sig").splitlines()))


a, b = read("A2实验数据.csv"), read("B2实验数据.csv")
g = {}
for r in a:
    g.setdefault((r["series"], int(r["n"]), int(r["k"])), []).append(r)
assert len(g) == 8 and len(a) == 160 and len(b) == 10
for i, ((series, n, k), rows) in enumerate(g.items()):
    x, y = [
        [float(r["elapsed_us"]) for r in rows if r["algorithm"] == which]
        for which in ["sort", "heap"]
    ]
    v = [
        statistics.mean(x),
        statistics.median(x),
        statistics.mean(y),
        statistics.median(y),
        statistics.mean(x) / statistics.mean(y),
    ]
    rep = next(r["replaced"] for r in rows if r["algorithm"] == "heap")
    assert cells(d, 4)[i + 1] == [
        "K" if series == "fixed_k" else "N",
        str(n // 10000),
        str(k),
        *[f"{s:.2f}" for s in v],
        rep,
    ]
for i, kind in enumerate(["bool_array_total_us", "mask_total_us"]):
    vals = [int(r[kind]) / int(r["rounds"]) for r in b]
    for f in (statistics.mean, statistics.median):
        assert f"{f(vals):.3f}" in text

pdf = fitz.open(here / "final.pdf")
for i, p in enumerate(pdf):
    assert "\ufffd" not in p.get_text()
    if i > 1:
        assert p.get_text().strip().split()[0] == str(i - 1)
print(
    "报告逐页校验通过",
    len(pdf),
    "页，封面信息、评分表像素、模板部件、章节、页码、附录",
    sum(seen.values()),
    "行及两项实验数据复算符合。",
)
import heapq
from hashlib import sha256

flat = re.sub(r"\s+", "", "".join(page.get_text() for page in pdf))
for heading in d.paragraphs:
    if re.match(r"^[一二三四五六七八]、|^参考文献|^图 \d+|^表 \d+", heading.text):
        label = re.sub(r"\s+", "", heading.text)
        assert label in flat, label
assert all(len(page.get_text().strip()) > 200 for page in pdf)
assert len(d.tables) == 6  # 封面、评分页、四张正文表
with zipfile.ZipFile(report) as archive:
    media = {archive.read(name) for name in archive.namelist() if name.startswith("word/media/")}
shots = list((ev / "报告截图").glob("*.png"))
assert len(shots) == 5
for shot in shots:
    assert shot.read_bytes() in media, shot
    with Image.open(shot) as im:
        assert max(im.convert("RGB").getpixel((0, 0))) < 80, shot
assert len(fitz.open(here / "04-导读与验收讲解.pdf")) == 9
assert len(d.inline_shapes) == 15
for table in d.tables[2:]:
    assert "w:shd" not in table._tbl.xml
for item in (ev / "原件SHA256.txt").read_text("utf-8-sig").splitlines():
    digest, name = item.split("  ", 1)
    if name.endswith(".zip"):
        continue
    target = next(
        folder / name
        for folder in (materials, materials / "原始验收")
        if (folder / name).is_file()
    )
    assert sha256(target.read_bytes()).hexdigest().upper() == digest, name
cur, S, P = parse(ev / "新版完整输出.txt")
expected, _, _ = parse(ev / "旧版完整输出.txt", True)
archived, _, _ = parse(ev / "截图完整输出.txt")
assert expected == cur == archived
assert sorted(EDGES) == sorted(
    (i, j) for i in cur["adj"] for j in cur["adj"][i] if i < j
)
state = 42
heap = []
records = []
for ticket in range(1, 10001):
    state = (214013 * state + 2531011) & 0xFFFFFFFF
    key = (((state >> 16) & 32767) % 10001, -ticket)
    if len(heap) < 10:
        heapq.heappush(heap, key)
    elif key > heap[0]:
        out = heapq.heapreplace(heap, key)
        records.append(
            [
                str(len(records) + 1),
                f"{ticket:05}",
                f"{key[0] / 100:.2f}",
                f"{-out[1]:05}",
                f"{-heap[0][1]:05}",
                f"{heap[0][0] / 100:.2f}",
            ]
        )
assert records[-3:] == cells(d, 3)[1:]
assert [(f"{-j:05}", f"{v / 100:.2f}") for v, j in sorted(heap, reverse=True)] == [
    row[1:] for row in cur["top"]
]
assert [
    sum(sum(v < 4 for v in path) == gates for path in S) for gates in [2, 3, 4]
] == [7, 21, 17]
assert len({tuple(sum(1 << x for x in s) for s in p) for p in P}) == 8
appendix = [i for i, page in enumerate(pdf) if "附录Amain.cpp" in re.sub(r"\s+", "", page.get_text())]
assert len(appendix) == 1 and len(pdf) - appendix[0] == 13
assert all("附录A" in re.sub(r"\s+", "", page.get_text()) for page in list(pdf)[appendix[0]:])
print("模板校验值、原图边、替换记录、排名键、截图与附录分页通过。")
