import csv
import re
import statistics
import sys
import zipfile
from dataclasses import dataclass
from textwrap import dedent

from docx import Document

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
# 直接核对交付的 Word 可运行 python tools/check_report.py --code-only。
code_only = sys.argv[1:] == ["--code-only"]
report = (root / "report" if code_only else here) / "02-实验报告.docx"
template = materials / "03-算法与数据结构设计-报告模板.docx"

d = Document(report)

# 仅核验第四章关键代码，逐段对照文件行号与实际 C++ 语句。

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
for required in ("struct Candidate", "a.scoreCents > b.scoreCents", "a.id < b.id",
                 "ranksAhead(item, data.front())", "!ranksAhead(item, data[child])",
                 "ranksAhead(data[child], data[child + 1])", "graph.adj[v]",
                 "mask & SPOTS", "mask & DOORS", "DOORS & ~mask", "path.pop_back()",
                 "ALL ^ a.mask", "result.pairs.push_back"):
    assert required in excerpts, required


# 用有序名单独立核验每次换人，直接比较成绩和考号。
@dataclass
class Candidate:
    ticket: int
    cents: int

    def __lt__(self, other):
        if self.cents != other.cents:
            return self.cents > other.cents
        return self.ticket < other.ticket


shortlist = []
records = []
for ticket, value in enumerate(normal_scores(), 1):
    student = Candidate(ticket, value)
    if len(shortlist) == 10 and not (student < shortlist[-1]):
        continue
    shortlist.append(student)
    shortlist.sort()
    if len(shortlist) > 10:
        out = shortlist.pop()
        records.append(
            [
                str(len(records) + 1),
                f"{student.ticket:05}",
                f"{student.cents / 100:.2f}",
                f"{out.ticket:05}",
                f"{shortlist[-1].ticket:05}",
                f"{shortlist[-1].cents / 100:.2f}",
            ]
        )
# 第五章以最后一次替换说明录取线的变化。
assert len(records) == 67 and records[-2][-1] == "94.59"
assert records[-1] == ["67", "08165", "96.34", "02935", "04524", "95.18"]
if code_only:
    # 直接核验 Word 中的最后一次替换示例，不依赖归档 PDF 或生成脚本。
    assert len(fragments) == 8
    example = next(p.text for p in d.paragraphs if "第 67 次替换" in p.text)
    assert all(field in example for field in [*records[-1], records[-2][-1]])
    print(f"Word 中的 {len(fragments)} 段代码共 {source_lines} 行，文件名、行号和源码一致，第 67 次替换记录正确。")
    sys.exit(0)

import pymupdf as fitz
from PIL import Image, ImageChops

ref = Document(template)
old = Document(materials / "原始验收" / "02-实验报告.docx")


def cells(d, n):
    return [[c.text for c in r.cells] for r in d.tables[n].rows]


# 新稿封面使用班级编号，按程序标题栏独立核对，其他字段与原稿一致。
expected_cover = cells(old, 0)
header = (ev / "截图完整输出.txt").read_text("utf-8-sig").strip().splitlines()[0]
expected_cover[2][1] = header.split("/", 1)[1].split()[0]
assert cells(d, 0) == expected_cover and cells(d, 1) == cells(ref, 1)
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
    "（3）全量排序与小根堆的运行时间",
    "（1）基本题　单次游览", "（2）扩展题　两次游览", "（3）布尔数组与位掩码的配对时间",
]
assert len(d.tables) == 4  # 封面、评分页、两张正文表
with zipfile.ZipFile(report) as archive:
    media = {archive.read(name) for name in archive.namelist() if name.startswith("word/media/")}
shots = list((ev / "报告截图").glob("*.png"))
assert {shot.stem for shot in shots} == {"rank", "billion", "single", "pairs"}
for shot in shots:
    assert shot.read_bytes() in media, shot
    with Image.open(shot) as im:
        assert im.convert("RGB").getpixel((0, 0)) == (45, 43, 43), shot
assert len(fitz.open(here / "04-导读与验收讲解.pdf")) == 9
assert len(d.inline_shapes) == 12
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
assert [(f"{c.ticket:05}", f"{c.cents / 100:.2f}") for c in shortlist] == [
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
print("模板八章、原图边、替换记录、考生比较规则、截图及关键代码通过。", len(fragments), "段")
