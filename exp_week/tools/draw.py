import csv
import json
import math
from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

here = Path(__file__).resolve().parent
import os

ev = here.parent / "report" / "实验记录"
fonts = Path(os.environ["WINDIR"]) / "Fonts"
here = here.parent / "build" / "figures"
here.mkdir(exist_ok=True, parents=True)
for k, f in [
    ("s", "simsun.ttc"),
    ("h", "simhei.ttf"),
    ("t", "times.ttf"),
    ("i", "timesi.ttf"),
]:
    fm.registerFont(TTFont(k, str(fonts / f)))


def start(w, h):
    global c, H, buf
    H = h
    buf = BytesIO()
    c = Canvas(buf, pagesize=(w, h))
    c.translate(0, h)
    c.scale(1, -1)
    c.setLineJoin(1)
    c.setLineCap(1)


def end(name):
    c.showPage()
    c.save()
    with fitz.open(stream=buf.getvalue(), filetype="pdf") as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(3.6, 3.6)).save(
            str(here / (name + ".png"))
        )


def t(x, y, s, sz=20, f="s", align=0, col=0.02):
    c.saveState()
    c.translate(x, y)
    c.scale(1, -1)
    c.setFillGray(col)
    c.setFont(f, sz)
    [c.drawCentredString, c.drawString, c.drawRightString][align](0, -sz * 0.34, s)
    c.restoreState()


def line(*points, arr=1, stroke=1.65, gray=0.12, dash=False):
    c.saveState()
    c.setStrokeGray(gray)
    c.setFillGray(gray)
    c.setLineWidth(stroke)
    if dash:
        c.setDash(7, 5)
    p = c.beginPath()
    p.moveTo(*points[0])
    for x, y in points[1:]:
        p.lineTo(x, y)
    c.drawPath(p)
    if arr:
        x, y = points[-1]
        a = math.atan2(y - points[-2][1], x - points[-2][0])
        p = c.beginPath()
        p.moveTo(x, y)
        for angle in (a + 0.4, a - 0.4):
            p.lineTo(x - 10 * math.cos(angle), y - 10 * math.sin(angle))
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    c.restoreState()


def node(x, y, w, h, s, k="", sz=20):
    c.setStrokeGray(0.09)
    c.setLineWidth(1.65)
    c.setFillGray(1)
    if k == "d":
        p = c.beginPath()
        p.moveTo(x - w / 2, y)
        p.lineTo(x, y - h / 2)
        p.lineTo(x + w / 2, y)
        p.lineTo(x, y + h / 2)
        p.close()
        c.drawPath(p, fill=1)
    else:
        c.roundRect(x - w / 2, y - h / 2, w, h, h / 2 if k == "e" else 0, fill=1)
        if k == "call":
            for a in [-1, 1]:
                line(
                    (x + a * (w / 2 - 8), y - h / 2),
                    (x + a * (w / 2 - 8), y + h / 2),
                    arr=0,
                )
    ss = s.split("|")
    for j, q in enumerate(ss):
        t(x, y + (j - (len(ss) - 1) / 2) * (sz + 4), q, sz)


def down(x, y, z, label=""):
    line((x, y), (x, z))
    if label:
        t(x + 20, (y + z) / 2, label, 18)


def module():
    start(880, 264)
    node(440, 27, 282, 44, "main.cpp　菜单分发")
    for x, test, k1, k2 in [
        (220, "test_a2.cpp", "console.cpp　输入与录取结果", "top.cpp　流式筛选"),
        (660, "test_b2.cpp", "tour.cpp　路线与邻接表", "campus.cpp　搜索与配对"),
    ]:
        line((440, 49), (440, 66), (x, 66), (x, 84))
        node(x, 106, 354, 44, k1)
        down(x, 128, 159)
        node(x, 181, 354, 44, k2)
        line((x, 232), (x, 203), dash=True)
        t(x, 247, test, 22, "t")
    end("modules")


def heap():
    start(880, 516)
    node(265, 29, 328, 44, "开始，预留 K 个名额", "e")
    down(265, 51, 83)
    node(265, 124, 316, 82, "还有输入吗？", "d")
    line((423, 124), (675, 124), (675, 147))
    t(464, 108, "否", 18)
    node(675, 182, 320, 70, "不足 K 项时先补建堆|再原地整理为降序")
    down(675, 217, 246)
    node(675, 269, 290, 46, "返回结果，结束", "e")
    down(265, 165, 197, "是")
    node(265, 220, 290, 46, "读入下一项 x")
    down(265, 243, 299)
    node(265, 340, 328, 82, "候选区已满吗？", "d")
    down(265, 381, 409, "否")
    node(265, 444, 350, 70, "追加 x|刚好收满则自底向上建堆")
    line((429, 340), (520, 340))
    t(473, 324, "是", 18)
    node(675, 340, 310, 82, "x 大于堆顶吗？", "d")
    down(675, 381, 409, "是")
    node(675, 444, 300, 70, "新键从堆顶下沉|替换次数 R 加 1")
    line((830, 340), (858, 340), (858, 497), (35, 497), (35, 124), (107, 124))
    t(837, 407, "否", 18)
    down(265, 479, 497)
    down(675, 479, 497)
    t(15, 286, "", 16)
    end("aflow")


def campusflow():
    start(880, 500)
    t(180, 17, "（a）从三座校门出发", 20, "h")
    t(615, 17, "（b）一次 DFS 调用", 20, "h")
    line((356, 7), (356, 493), arr=0, gray=0.64, stroke=1)
    node(180, 65, 244, 40, "建立原图", "e")
    down(180, 85, 117)
    node(180, 148, 304, 62, "依次取起点 0、1、2|将起点入栈并置位")
    down(180, 179, 213)
    node(180, 237, 294, 48, "调用 DFS，返回后出栈", "call")
    down(180, 261, 296)
    node(180, 327, 304, 62, "得到单次路线|和两组候选")
    down(180, 358, 391)
    node(180, 431, 304, 80, "两次游览时逐对比较|掩码互补则保存两趟", sz=19)
    node(546, 65, 244, 40, "进入当前顶点", "e")
    down(546, 85, 110)
    node(546, 146, 314, 72, "到达编号更大的门？", "d", 18)
    line((703, 146), (782, 146), (782, 162))
    t(737, 130, "是", 18)
    node(782, 194, 184, 64, "分别检查单次解|与两趟候选条件|满足则记录", sz=18)
    down(546, 182, 248, "否")
    line((782, 226), (782, 237), (546, 237), arr=0)
    node(546, 287, 334, 78, "还有更大的未访门？", "d", 18)
    down(546, 326, 357, "是")
    node(546, 390, 330, 66, "还有未访问的邻点？", "d", 18)
    line((713, 287), (794, 287), (794, 369))
    t(751, 271, "否", 18)
    line((711, 390), (731, 390))
    t(719, 372, "否", 17)
    node(794, 390, 126, 42, "返回", "e")
    down(546, 423, 451, "是")
    node(546, 471, 328, 40, "入栈，递归，返回后出栈", sz=19)
    line((382, 471), (369, 471), (369, 342), (546, 342))
    end("bflow")


def chart():
    start(880, 285)
    groups = {}
    for r in csv.DictReader(
        (ev / "A2实验数据.csv").read_text("utf-8-sig").splitlines()
    ):
        if r["n"] == "1000000" and r["k"] == "10" and r["algorithm"] == "heap":
            groups.setdefault(r["series"], []).append(float(r["elapsed_us"]))
    t(13, 12, "堆耗时（微秒）", 19, "s", 1)
    for y in [800, 1000, 1200, 1400, 1600]:
        p = 36 + (1600 - y) * 0.21
        t(80, p, str(y), 20, "t", 2)
        line((93, p), (731, p), arr=0, stroke=1, gray=0.79)
    line((93, 36), (93, 225), (732, 225), arr=0)
    for i in range(10):
        t(118 + i * 66, 245, str(i + 1), 21, "t")
    t(751, 244, "轮次", 19, "s", 1)
    for j, ys in enumerate(groups.values()):
        pts = [(118 + i * 66, 36 + (1600 - y) * 0.21) for i, y in enumerate(ys)]
        line(*pts, arr=0, dash=bool(j), stroke=2.1)
        for x, y in pts:
            c.setFillGray(j)
            c.setStrokeGray(0.05)
            c.setLineWidth(2)
            if j:
                c.rect(x - 5, y - 5, 10, 10, fill=1)
            else:
                c.circle(x, y, 5, fill=1)
        t(738, pts[-1][1], "固定 N 系列" if j else "固定 K 系列", 19, "s", 1)
    end("chart")


module()
heap()
campusflow()
chart()


def mapgraph():
    start(865, 488)
    xy = [
        (245, 30),
        (313, 463),
        (62, 228),
        (532, 145),
        (417, 73),
        (117, 111),
        (405, 145),
        (405, 228),
        (420, 405),
        (246, 228),
        (413, 318),
        (124, 318),
        (100, 414),
    ]
    names = "北门 南门 西门 东门 体育场 计算机学科楼 三食堂 二食堂 一食堂 图书馆 宿舍楼 教学楼 办公楼".split()
    adj = json.loads((ev / "旧版规范化基准.json").read_text("utf8"))["adj"]
    for k, arr in adj.items():
        for e in arr:
            if int(k) < e:
                line(xy[int(k)], xy[e], arr=0, gray=0.58, stroke=2)
    a = [0, 4, 6, 5, 9, 2]
    b = [1, 12, 11, 8, 10, 7, 3]
    for j, r in enumerate([a, b]):
        line(*(xy[i] for i in r), arr=0, dash=j, stroke=4.3, gray=0)
    for i, (x, y) in enumerate(xy):
        node(
            x,
            y,
            154 if i == 5 else 102,
            39,
            str(i) + " " + names[i],
            "e" if i < 4 else "",
            18,
        )
    for i, (s, r) in enumerate([("第一趟", a), ("第二趟", b), ("其余道路", None)]):
        y = 119 + i * 131
        line(
            (604, y),
            (667, y),
            arr=0,
            dash=i == 1,
            gray=0.58 if i == 2 else 0,
            stroke=2 if i == 2 else 4.3,
        )
        t(690, y, s, 20, "s", 1)
        if r:
            t(604, y + 46, "—".join(str(v) for v in r), 21, "t", 1)
    end("campus")


mapgraph()
