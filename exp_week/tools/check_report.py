import csv
import re
import statistics
import heapq
import zipfile

from verify import check_reference, ev, here, parse, normal_scores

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
# 仅核验第四章关键代码，逐段对照文件行号与实际 C++ 语句。
from textwrap import dedent

fragments = []
source_lines = 0
for i, r in enumerate(d.paragraphs):
    match = re.search(r"（(\w+\.(?:h|cpp)) 第 (\d+)–(\d+) 行）$", r.text)
    if not match:
        continue
    name, lo, hi = match.groups()
    src = (root / "code" / name).read_text("utf-8-sig").splitlines()
    assert 1 <= int(lo) <= int(hi) <= len(src)
    rows = src[int(lo)-1:int(hi)]
    expected = dedent("\n".join(line.split("//")[0].rstrip() for line in rows))
    assert d.paragraphs[i+1].text == expected, r.text
    assert d.paragraphs[i+2].style.name == "Body Text", "代码后缺少说明：" + r.text
    fragments.append(expected)
    source_lines += len(rows)
excerpts = "\n".join(fragments)
for required in ("rankKey(", "build(heap.data)", "key <= data[child]", "graph.adj[v]",
                 "mask & SPOTS", "mask & DOORS", "DOORS & ~mask", "path.pop_back()",
                 "ALL ^ a.mask", "result.pairs.push_back"):
    assert required in excerpts, required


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
    assert cells(d, 3)[i + 1] == [
        "K" if series == "fixed_k" else "N",
        str(n // 10000),
        str(k),
        *[f"{v[j]:.2f}" for j in (0, 2, 3)],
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
    "页，封面信息、评分表像素、模板部件、章节、页码、第四章关键代码",
    source_lines,
    "行及两项实验数据复算符合。",
)
from hashlib import sha256

flat = re.sub(r"\s+", "", "".join(page.get_text() for page in pdf))
for heading in d.paragraphs:
    if re.match(r"^[一二三四五六七八]、|^参考文献|^图 \d+|^表 \d+", heading.text):
        label = re.sub(r"\s+", "", heading.text)
        assert label in flat, label
assert all(len(page.get_text().strip()) > 200 for page in pdf)
chapter5 = text.split("五、测试数据及其结果分析")[1].split("六、课题完成")[0]
assert not any(x in chapter5 for x in ("测试环境", "Windows", "Linux", "封路", "非法输入"))
assert [x for x in chapter5.splitlines() if x.startswith("（")] == [
    "（1）基本题　从一万名考生中录取十人", "（2）扩展题　从十亿个整数中选出最大的千项",
    "（3）全量排序与小根堆的运行时间", "（4）随机取余与截断正态分布对录取结果的影响",
    "（1）基本题　单次游览", "（2）扩展题　两次游览", "（3）布尔数组与位掩码的配对时间",
]
assert len(d.tables) == 5  # 封面、评分页、三张正文表
scores = read("成绩分布对照.csv")
assert len(scores) == 40
for i, kind in enumerate(("original", "normal"), 1):
    sample = [v for v in scores if v["distribution"] == kind]
    assert [int(v["seed"]) for v in sample] == list(range(42, 62))
    assert all(v["verified"] == "1" for v in sample)
    vals = [statistics.median(float(v[k]) for v in sample)
            for k in ("generate_us", "select_us", "replaced", "high_count", "cutoff_cents")]
    assert cells(d, 4)[i][1:] == [
        f"{vals[3]:g}", f"{vals[4]/100:.2f}", f"{vals[2]:g}", f"{vals[0]:.2f}", f"{vals[1]:.2f}"
    ]
# 逐个种子重放两种成绩流，独立检查替换次数，避免把两组原始记录对调。
for row in scores:
    seed = int(row["seed"])
    values = []
    if row["distribution"] == "original":
        for _ in range(10000):
            seed = (214013 * seed + 2531011) & 0xffffffff
            values.append(((seed >> 16) & 32767) % 10001)
    else:
        values = list(normal_scores(seed))
    candidates = []
    replaced = 0
    for number, cents in enumerate(values, 1):
        key = (cents, -number)
        if len(candidates) < 10:
            heapq.heappush(candidates, key)
        elif key > candidates[0]:
            heapq.heapreplace(candidates, key)
            replaced += 1
    assert replaced == int(row["replaced"]), row
    assert sum(v >= 9500 for v in values) == int(row["high_count"]), row
    assert candidates[0][0] == int(row["cutoff_cents"]), row
with zipfile.ZipFile(report) as archive:
    media = {archive.read(name) for name in archive.namelist() if name.startswith("word/media/")}
shots = list((ev / "报告截图").glob("*.png"))
assert {shot.stem for shot in shots} == {"rank", "billion", "single", "pairs"}
for shot in shots:
    assert shot.read_bytes() in media, shot
    with Image.open(shot) as im:
        assert im.convert("RGB").getpixel((0, 0)) == (45, 43, 43), shot
assert len(fitz.open(here / "04-导读与验收讲解.pdf")) == 9
assert len(d.inline_shapes) == 13
# 题图必须按原比例完整落在正文第 1 页，下一章从第 2 页开始。
campus_map = materials / "仙林校区地图与道路图.png"
assert campus_map.read_bytes() in media
with Image.open(campus_map) as original:
    w, h = original.size
# Word 导出 PDF 时会重采样。用原件字节确认 DOCX，用印刷尺寸确认 PDF。
shape = d.inline_shapes[0]
rid = shape._inline.xpath(".//a:blip")[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
assert d.part.related_parts[rid].blob == campus_map.read_bytes()
items = [v for v in pdf[2].get_image_info()
         if abs(fitz.Rect(v["bbox"]).width - shape.width.pt) < 1
         and abs(fitz.Rect(v["bbox"]).height - shape.height.pt) < 1]
assert len(items) == 1, "题图未完整落在正文第 1 页"
box = fitz.Rect(items[0]["bbox"])
assert box.x0 >= 55 and box.x1 <= pdf[2].rect.width - 55
assert box.y1 < pdf[2].rect.height - 58 and abs(box.width / box.height - w / h) < 0.002
assert "题图" in pdf[2].get_text() and "需要插图" not in text
assert "二、课题需求分析" in re.sub(r"\s+", "", pdf[3].get_text())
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
assert cur == archived
check_reference(cur, expected)
assert sorted(EDGES) == sorted(
    (i, j) for i in cur["adj"] for j in cur["adj"][i] if i < j
)
heap = []
records = []
for ticket, value in enumerate(normal_scores(), 1):
    key = (value, -ticket)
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
assert len(records) == 67 and records[-1][1] == "08165"
assert [(f"{-j:05}", f"{v / 100:.2f}") for v, j in sorted(heap, reverse=True)] == [
    row[1:] for row in cur["top"]
]
assert [
    sum(sum(v < 4 for v in path) == gates for path in S) for gates in [2, 3, 4]
] == [7, 21, 17]
assert len({tuple(sum(1 << x for x in s) for s in p) for p in P}) == 8
# 检查章节顺序和关键代码在 Word 中的实际分页。
chapters = [p.text.strip() for p in ref.paragraphs if re.match("^[一二三四五六七八]、", p.text)]
assert [p.text.strip() for p in d.paragraphs if re.match("^[一二三四五六七八]、", p.text)] == chapters
for left, right, labels in [
    (1, 2, ("（1）A2 物理竞赛录取", "（2）B2 游览校园")),
    (2, 3, ("1 算法设计", "2 主要数据结构")),
]:
    part = text.split(chapters[left], 1)[1].split(chapters[right], 1)[0]
    assert part.index(labels[0]) < part.index(labels[1])
pages = [re.sub(r"\s+", "", page.get_text()) for page in pdf]
begin = next(i for i, page in enumerate(pages) if chapters[3] in page)
end = next(i for i, page in enumerate(pages) if chapters[4] in page)
assert all("第" in page and "行）" in page for page in pages[begin:end])
for snippet in fragments:
    assert any(re.sub(r"\s+", "", snippet) in page for page in pages[begin:end]), snippet
print("模板八章、原图边、替换记录、排名键、截图及关键代码通过。", len(fragments), "段")
