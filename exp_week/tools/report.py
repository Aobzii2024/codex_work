import csv
import io
import json
import zipfile
from copy import deepcopy as cp
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from PIL import Image

here = Path(__file__).resolve().parent
root = here.parent
here = root / "build"
here.mkdir(exist_ok=True)
materials = root / "materials"
output = here / "02-实验报告.docx"
ev = root / "report" / "实验记录"
a = json.loads((here / "stats.json").read_text("utf8"))["a"]
b = list(csv.reader((ev / "B2实验数据.csv").read_text("utf-8-sig").splitlines()))[1:]
current = json.loads((ev / "旧版规范化基准.json").read_text("utf8"))
template = materials / "03-算法与数据结构设计-报告模板.docx"
doc = Document(template)
body = doc._element.body
nodes = list(body)
prev = Document(materials / "原始验收" / "02-实验报告.docx")
cover = Paragraph(nodes[12], doc)
title = "A2 Top-N 问题与 B2 游览校园"
for r, s in zip(cover.runs[3:], ["  ", title, "  "]):
    r.text = s
    r.font.size = Pt(18)
cover.alignment = 1
cover._p.pPr.remove(cover._p.pPr.find(qn("w:ind")))
for i in range(1, 4):
    cell = doc.tables[0].cell(i, 1).paragraphs[0]
    cell._p.append(cp(prev.tables[0].cell(i, 1).paragraphs[0].runs[0]._r))
for n in nodes[24:-1]:
    body.remove(n)
for i in range(10, 58):
    doc.part.drop_rel("rId" + str(i))


def tag(e, k, **kw):
    v = OxmlElement("w:" + k)
    for name, val in kw.items():
        v.set(qn("w:" + name), str(val))
    e.append(v)
    return v


def fmt(q, sz, cn="宋体", en="Times New Roman", bold=False):
    q.font.color.rgb = RGBColor.from_string("000000")
    q.font.name = en
    q.font.size = Pt(sz)
    q.bold = bold
    q._r.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), cn)


def style(p, lh, after=0):
    f = p.paragraph_format
    f.space_before = Pt(0)
    f.space_after = Pt(after)
    f.line_spacing = Pt(lh)
    f.widow_control = False
    tag(p._p.get_or_add_pPr(), "snapToGrid", val="0")
    return p


def par(s, idx=26, new=False):
    p = doc.add_paragraph()
    p._p.append(cp(nodes[idx].pPr))
    r = p.add_run(s)
    r._r.insert(0, cp(nodes[idx].find(qn("w:r")).rPr))
    r.font.color.rgb = RGBColor.from_string("000000")
    style(p, {24: 34, 25: 29, 26: 22, 37: 18}[idx], {24: 8, 25: 6, 26: 5, 37: 6}[idx])
    if idx == 37:
        p.alignment = 1
        fmt(r, 10.5)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(5)
        if s.startswith("表"):
            p.paragraph_format.keep_with_next = True
    if idx == 26:
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.line_spacing = Pt(22)
        fmt(r, 12)
        p.paragraph_format.widow_control = True
    if idx == 25:
        p.paragraph_format.keep_with_next = True
        if not new:
            p.paragraph_format.space_before = Pt(5)
    if new:
        p.paragraph_format.page_break_before = True
    return p


def h(s, new=False):
    return par(s, 25, new)


def sub(s, new=False):
    p = style(doc.add_paragraph(), 24, 4)
    if s.startswith("附录"):
        fmt(p.add_run(s), 12, "黑体", bold=False)
    else:
        num, _, label = s.partition("　")
        if label:
            fmt(p.add_run(num + "   "), 13, "黑体", bold=True)
        fmt(p.add_run(label or s), 13, "黑体", bold=False)
    tag(p._p.pPr, "outlineLvl", val=1)
    p.paragraph_format.space_before = Pt(0 if new else 7)
    p.paragraph_format.keep_with_next = True
    if new:
        p.paragraph_format.page_break_before = True
    return p


def cap(s):
    par(s, 37)


def pic(name, caption, w=16, height=16):
    file = (
        here / "figures"
        if name in ["modules", "aflow", "campus", "bflow", "chart"]
        else ev / "报告截图"
    ) / (name + ".png")
    x, y = Image.open(file).size
    p = doc.add_paragraph()
    p.alignment = 1
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    tag(p._p.get_or_add_pPr(), "snapToGrid", val="0")
    q = p.add_run().add_picture(str(file), width=Cm(min(w, height * x / y)))
    q._inline.docPr.set("descr", caption)
    if caption:
        cap(caption)


def tab(cols, rows, widths, size=10.5, lh=17):
    t = doc.add_table(rows=0, cols=len(widths))
    t.autofit = False
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    br = tag(t._tbl.tblPr, "tblBorders")
    for side in ["top", "bottom"]:
        tag(br, side, val="single", sz="10", color="000000")
    for side in ["insideH", "insideV", "left", "right"]:
        tag(br, side, val="nil")
    ntable = len(doc.tables) - 2
    margins = tag(t._tbl.tblPr, "tblCellMar")
    for side in ["left", "right"]:
        tag(margins, side, w="60", type="dxa")
    if ntable in (7, 8, 10, 11):
        lh += 1.5
    for c, w in zip(t.columns, widths):
        c.width = Cm(w)
    for i, row in enumerate([cols] + rows):
        rr = t.add_row()
        pr = rr._tr.get_or_add_trPr()
        tag(pr, "cantSplit")
        if not i:
            tag(pr, "tblHeader")
        assert len(row) == len(widths)
        for j, (c, s, w) in enumerate(zip(rr.cells, row, widths)):
            c.width = Cm(w)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            borders = tag(c._tc.get_or_add_tcPr(), "tcBorders")
            if i == 0 or (ntable == 7 and i == 4):
                tag(
                    borders,
                    "bottom",
                    val="single",
                    sz="6" if not i else "4",
                    color="000000",
                )
            if ntable == 10 and j == 3:
                tag(borders, "left", val="single", sz="4", color="666666")
            p = style(c.paragraphs[0], lh)
            p.alignment = 1 if not i or w < 7 else 0
            if i and ntable in (7, 8, 10, 11) and not (ntable == 11 and j == 0):
                p.alignment = 2
                p.paragraph_format.right_indent = Pt(8 if w >= 2 else 4)
            fmt(p.add_run(str(s)), size, "宋体", "Times New Roman", i == 0)


def note(s):
    p = style(doc.add_paragraph(), 16, 6)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.left_indent = Pt(6)
    fmt(p.add_run(s), 10.5, "楷体")


def mono(s, sz=10, lh=14):
    p = style(doc.add_paragraph(), lh, 4)
    p.paragraph_format.left_indent = Pt(5)
    if sz == 9:
        p.paragraph_format.alignment = 0
        tag(p._p.pPr, "contextualSpacing", val=0)
    else:
        p.paragraph_format.left_indent = Pt(24)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(7)
    tag(p._p.pPr, "wordWrap", val=0)
    tag(p._p.pPr, "autoSpaceDE", val=0)
    tag(p._p.pPr, "autoSpaceDN", val=0)
    fmt(p.add_run(s), sz, "宋体", "Consolas")


par(title, 24)
h("一、课题内容和要求")
par(
    "我们选做了任务书 [1] 中的 A2 竞赛录取和 B2 游览校园。录取时，名单排满以后就有了淘汰后续考生的依据。规划路线时，知道走过哪些地点就能判断两趟是否互补，但要把路线交给游客，还必须写明先后次序。"
)
sub("1.1　A2 竞赛录取")
par(
    "在 10000 名考生中录取 10 人，按成绩降序公布名单。其余考生只需判断是否落选。扩展题要求实际读完 10 亿个整数，按从大到小的顺序输出前 1000 项。一个数如果在前千项中出现两次，就要保留两个位置。"
)
sub("1.2　B2 游览校园")
par(
    "单次游览从一座校门进入，走遍九个景点，再从另一座校门离开。沿途可以经过其他校门，但同一顶点只能走一次。分两次游览时，两趟合起来要走遍九个景点，景点和校门都不能在两趟之间共用。"
)
h("二、课题需求分析")
sub("2.1　哪些输入需要保留")
par(
    "假设我们已经读了 100 人的成绩，手里有暂列前十的名单。第 101 人只要没有超过第十名，就不可能在读完全部成绩后入选。于是我们只存十个候选，另记下收满后有多少次需要换人。这个次数可以帮助解释筛选和全量排序的耗时差异。"
)
par(
    "校园游览恰好有一个相反的例子。先去体育场再到计算机学科楼，和先到学科楼再去体育场，沿途的地点可以完全相同。配对时知道经过哪些点就够了，给人指路时却还得保留先后次序。"
)
sub("2.2　实验要回答的问题")
par(
    "① 固定录取人数，增加输入量，再固定输入量，放宽录取名额。两种情况下，堆顶的替换次数、候选区大小和筛选耗时各怎样变化？"
)
par(
    "② 给定完全相同的两组候选路线，能否只改变判断覆盖及重叠的方法，就缩短配对时间，并且一组方案也不漏？"
)
sub("2.3　输入、输出与模块关系", True)
par(
    "从菜单选择 1 或 2，程序把生成的键依次送入同一个筛选函数。选择 3 或 4，程序先在同一张校园图上搜索，只有菜单 4 还要配对。两个独立测试直接调用算法函数，因而可以换一组输入或删一条边，单独检查结果。"
)
pic("modules", "图 1　模块调用关系（虚线表示独立测试对算法的调用）")
cap("表 1　控制台菜单与输出内容")
tab(
    ["菜单", "操作", "输出及检查重点"],
    [
        ["1", "万人选十", "只列前十，考号补足五位，成绩保留两位小数。"],
        ["2", "十亿取千", "每行五项，行首标名次。末行从 996 开始。"],
        ["3", "单次游览", "列出所有规范路线及有向数量、搜索次数和耗时。"],
        ["4", "两次游览", "含北门的一趟在前，显示候选数、比较数及耗时。"],
        ["5", "邻接表", "每个顶点列出编号、度数、名称与相邻顶点。"],
        ["0", "退出", "正常退出；文件输入正常结束时行为相同。"],
    ],
    [1.6, 3.3, 11.5],
    11,
    22,
)
sub("2.4　输入处理与结果校验")
par(
    "空行、尾随非空白字符、多值、整数溢出和越界输入均需重新输入。读到正常文件末尾时返回 0；底层读取故障则报告错误并以非零状态结束。用局部输出流控制小数位和补零，避免影响后续路线编号。"
)
par(
    "只看第十名和第千大，发现不了中间两个数的次序错误。只比较方案总数，也可能恰好漏一条又多一条。我们按名次逐项比较录取名单和数值，对路线则统一方向后逐条比较节点序列。"
)
h("三、课题相关数据结构及算法设计", True)
sub("3.1　成绩相同时的比较规则")
par(
    "A2 用 32 位无符号数作为 Key。成绩以百分之一分为单位，高 16 位存成绩整数，低 16 位存 65535 减考号。成绩提高一个单位会使高位贡献增加 65536，超过低位可能产生的全部差值。成绩相同时，考号越小，键值越大。"
)
mono(
    "rankKey = (cents << 16) | (65535 - id)\nscore   = key >> 16              ticket = 65535 - (key & 65535)"
)
par(
    "结果中 06914 和 07312 都得了 99.99 分。两人的高位都是 9999，低位分别为 58621 和 58223，因此 06914 排在前面。新考生能否进入前十，也可以直接比较排名键。"
)
sub("3.2　可复现的输入与候选区")
par(
    "两次模拟都从状态 42 开始。next15 每次将状态更新为 (214013 × state + 2531011) mod 2³²，右移 16 位后取低 15 位。万人选十按考号依次取样，对 10001 取余得到成绩。十亿取千则把连续两次取样按先高后低的顺序拼成一个 30 位整数。固定种子方便重放，取余会带来分布偏差。"
)
par(
    "TopK 的 data 保存候选键，capacity 指定名额，replaced 记录收满后的替换次数。构造时 reserve(K)，有效长度由 size() 给出。N 为负或 K 非正时拒绝调用。输入结束后，finish 把同一数组整理为降序；再次筛选需新建对象。"
)
sub("3.3　为什么用小根堆")
par(
    "录取时最常问的是新来的考生能否挤进前十。按优先队列的用法 [2–3]，把最小的入选键放在根上，就能用一次比较回答这个问题。我们把前 K 项连续写入数组，等第 K 项到来时一次建堆，省去了前 K 次逐项插入时可能发生的上浮。"
)
par(
    "堆满后，若新键超过堆顶，就暂时空出根的位置。下标 i 的两个孩子在 2i+1 和 2i+2，先看实际存在的孩子中哪一个更小。只要它比新键小，就把它上移一层，空位随之下移。到达叶子或新键已能放稳时才把新键写入。整个过程中，每经过一层只需向上搬一个键。"
)
sub("3.4　筛选流程与正确性", True)
pic("aflow", "图 2　小根堆的建立、更新与降序输出", 16.6)
par(
    "从最后一个非叶节点向前下沉时，左右子树都已经是堆。高度至少为 h 的节点至多有 K/2ʰ 个，故所有节点下沉的总层数不超过 K/2 + K/4 + …，建堆用时 O(K) [2]。"
)
par(
    "收满后，假设堆中保留了已读部分最大的 K 项。若新键不超过堆顶，就已有 K 项不小于它。相等时即便换入，前 K 项的值和重数也不变。若新键更大，换掉原来的最小项并下沉，堆内仍是已读部分最大的 K 项。这一结论对每次读入都成立。"
)
par(
    "例如 K=3，依次读入 7、4、6，建堆后为 [4,7,6]。再读入 8，较小的孩子 6 上移，堆变成 [6,7,8]。若随后再来一个 6，堆不变。最后反复把最小项放到有效区末端，得到 8、7、6。"
)
sub("3.5　时间复杂度与候选空间")
par(
    "当 1≤K≤N 时，扫描 N 项、替换 R 次、整理 K 项，总时间为 O(N + R log K + K log K)，最坏为 O(N log K + N)，候选空间为 O(K)。若 K=1，只保留当前最大值。若 N<K，结束时只对读到的 N 项建堆和排序，空输入返回空序列。"
)
sub("3.6　校园图的表示与路线约束", True)
par(
    "按任务书原图 [1] 对 13 个顶点编号。0 至 3 为四座校门，4 至 12 为九个景点。Graph 对每条路在两端各登记一个邻点，23 条无向边形成 46 个邻接项。每条道路只表示能否通行，搜索无需比较长度。"
)
pic(
    "campus",
    "图 3　任务书原图与两次游览示例（粗实线和虚线分别表示第一趟和第二趟）",
    16.5,
)
cap("表 2　原图的 23 条无向边，每条仅列一次")
tab(
    ["分组", "端点编号"],
    [
        ["1 至 6", "0–4，0–5，4–5，4–6，5–2，5–6"],
        ["7 至 12", "5–9，6–3，6–7，3–7，2–9，2–11"],
        ["13 至 18", "9–7，9–10，9–11，7–10，10–11，10–8"],
        ["19 至 23", "11–12，11–1，11–8，12–1，8–1"],
    ],
    [3.3, 12.4],
    11,
    20,
)
par(
    "一条路线用 Path 保存两份信息。nodes 记下先后顺序，用于复原走法。mask 的第 i 位表示是否经过顶点 i，用于判断重复和覆盖。全部顶点对应 ALL=8191，四座门对应 DOORS=15，九个景点对应 SPOTS=8176。"
)
par(
    "任务书的单次示例是 0–4–5–6–7–9–10–8–11–12–1。图 3 则画出了两次游览的示例。把每趟都调整为编号小的门在前，第一趟从北门走到西门，第二趟从南门走到东门。两条路线合成一个 TourPair。"
)
sub("3.7　搜索到校门时的处理", True)
pic("bflow", "图 4　搜索流程与 DFS 的返回条件", 16.7)
par(
    "从 0、1、2 号门依次出发，只记录终点门编号大于起点的走法。任意两座不同的门只有一个方向满足这个条件，因此不用再从 3 号门出发。搜索沿未访问的邻点递归 [4]，访问掩码按值传入，路径按引用传入。子调用返回时弹出刚才压入的顶点，就能接着试下一条边。"
)
par(
    "到达合适的终点门时，分别检查是否已经走遍九个景点、是否只经过起点和终点这两座门。前者成立就记为单次解，后者成立就存入两次游览的候选组。两项检查完成后，才执行下面的剪枝。"
)
mono("if (((DOORS & ~mask) >> (start + 1)) == 0u) return;")
par(
    "右移后保留下来的位，只可能对应尚未经过且编号大于起点的门。如果它们全为零，继续走也无法再得到一个合格的终点。若提前到记录之前执行这步判断，就可能连刚到达的最后一座门也漏记。"
)
par(
    "路线 1 从北门出发，途中经过西门和南门，最后到东门。统计全部 45 条单次路线，经过两座、三座、四座门的分别有 7、21、17 条。若遇到第一座出口就返回，便会漏掉其中 38 条。"
)
sub("3.8　两次游览的互补配对", True)
par(
    "两条简单路线各需两个不同门端点，两趟又不允许共用门，四个端点耗尽全部校门。因此任何一趟的内部都不能含门，且恰有一趟含北门。把这一趟固定放在前面，就能在不漏解的前提下免去交换两趟产生的重复。"
)
par(
    "令 a 为含北门的路线，b 为另一条路线，所有掩码都是 ALL 的子集。若 b.mask 等于 ALL 与 a.mask 的异或，则 a 已有的每一位在 b 中为零，a 缺少的每一位在 b 中为一。反过来，两趟无重叠且合计覆盖全集时也必然满足此等式。"
)
cap("表 3　任务书两次示例的互补检查（从高位 12 到低位 0）")
tab(
    ["对象", "二进制掩码", "十进制", "对应顶点"],
    [
        ["第一趟 a", "0001001110101", 629, "0、4、6、5、9、2"],
        ["ALL ^ a", "1110110001010", 7562, "尚未经过的全部顶点"],
        ["第二趟 b", "1110110001010", 7562, "1、12、11、8、10、7、3"],
        ["两趟并集", "1111111111111", 8191, "四座门与九个景点"],
    ],
    [3, 4.4, 2.1, 7.2],
    10.5,
    22,
)
sub("3.9　搜索、配对与结果空间")
par(
    "设顶点数为 V，边数为 E，实际访问的前缀数为 P，最大度为 Δ。建图用时和空间均为 O(V+E)。搜索枚举的前缀数随图结构变化，稠密图中可能达到阶乘量级。按邻点检查计，时间上界为 O(P(1+Δ))，递归与当前路径空间为 O(V)。"
)
par(
    "令两组候选数量分别为 M、N。13 位集合装入一个机器字，双循环判断需 O(MN)，普通数组逐点判断最坏需 O(MNV)。另设单次解有 S 条、合法配对有 Q 组，则保存路径的复制时间及结果空间上界均为 O((S+M+N+2Q)V)。"
)
par(
    "这张图上，双循环需要 50344 次判断，循环里只有一次整数相等比较。我们保留这种容易逐对核查的写法。若图扩大，候选数量的乘积可能主导耗时，单靠改进集合判断并不能消除这部分开销。"
)
h("四、源程序代码", True)
par(
    "附录 A 按文件逐行列出正式程序。表 4 给出主要入口的起始行，可直接在 code 目录定位。测试程序各有独立入口，仅链接各自的算法文件。"
)
cap("表 4　源码定位与职责")
tab(
    ["源文件", "函数及起始行", "参数与结果"],
    [
        ["main.cpp", "main 6", "初始化编码，分发菜单，返回进程状态。"],
        ["console.h", "micros 10", "起始时刻转换为已用微秒数。"],
        ["console.cpp", "choice 10 / contest 45", "读取菜单；按考号生成并展示前十。"],
        ["console.cpp", "billion 71", "完整运行十亿项并分行输出。"],
        ["top.h", "rankKey 27 / next30 56", "编码排名键；推进状态并合成样本。"],
        ["top.cpp", "sink 20 / build 45", "修复根空位；对有效区线性建堆。"],
        ["top.cpp", "offer 56 / finish 77", "接收新键；原地整理剩余候选。"],
        ["top.cpp", "streamTop 94", "给定种子、N、K，返回降序结果及统计。"],
        ["campus.h", "Graph / Path / Result", "保存邻接表、路线序列和搜索结果。"],
        ["campus.cpp", "loadGraph 22 / dfs 38", "建原图；递归构造简单路线。"],
        ["campus.cpp", "search 76 / matchPairs 90", "返回候选；计算互补方案并写回。"],
        ["tour.cpp", "25 / 43 / 71", "分别展示单次游览、两次游览、邻接表。"],
    ],
    [3, 5.1, 8.6],
    10,
    21,
)
sub("4.1　构建与运行")
par(
    "在装有 MinGW-w64 GCC 的 Windows 命令提示符中进入 code 目录，依次执行 .\\build.bat 和 .\\exp.exe。编译脚本先切到自身所在目录，结束后恢复调用目录并返回编译器退出码。编译选项包括 C++17、-O2、-static、UTF-8 字符集和 -Werror。"
)
sub("4.2　独立实验入口")
par(
    "tests 下的 test_a2.cpp 与 top.cpp 链接，test_b2.cpp 与 campus.cpp 链接。完整命令见实验记录中的《实验环境.txt》。执行各自的测试程序，标准输出为原始 CSV，诊断和摘要写入标准错误流。任何验证失败都应得到非零退出码。"
)
h("五、测试数据及其结果分析", True)
sub("5.1　实验环境与记录方法")
par(
    "2026 年 12 月 16 日在 Windows 11 家庭中文版 64 位（10.0.26300）实测，处理器为 Intel Core Ultra 9 285H，内存 31.50 GiB。使用 MinGW-w64 GCC 15.2.0，目标 x86_64-w64-mingw32，两组实验均使用 C++17 与 -O2。目标平台 Windows 10 尚未实机验证。"
)
par(
    "把 1、2、3、4、5、0 依次送入新旧程序，保存完整输出。正式运行的时间取自《新版完整输出.txt》。为方便印刷，图 5 至图 8 以及图 10、11 来自另一次运行的浅底终端截图。各图只截取所讨论的几行，完整记录保存在“实验记录”目录。"
)
sub("5.2　非法输入与错误恢复")
par(
    "在菜单里输入 1x，如果只读取开头的整数，程序就会误入万人选十。我们接着输入越界的 6，最后输入 5。图 5 中前两次输入均被拒绝，第三次才显示邻接表。"
)
pic("input", "图 5　连续输入非法字符、越界值和合法菜单号", 15.2)
par(
    "空行、多值和超过整数范围的输入也需要重新输入。普通文件读到末尾时，程序正常退出。用测试驱动单独设置输入流的 badbit，程序则提示读取失败并返回非零状态。"
)
sub("5.3　小规模对照与边界条件")
par(
    "先把同一组数交给独立排序和手写堆，逐项比较前 min(N,K) 项。空输入应得到空序列；输入不足 K 项时应全部保留；K=1 时只留下最大值。我们还检查了递增、递减、全相等、带重复值和随机序列。考生成绩另测同分、零分和满分，负 N 或非正 K 均被拒绝。"
)
par(
    "为了确认测试本身能够报错，我们在临时副本中有意破坏一个断言。A2 和 B2 的测试程序均返回 1。移除临时修改后重新运行，两个程序均返回 0。"
)
sub("5.4　万人选十的最后三次替换", True)
par(
    "第 10 名的考号是 02796，但最后进入名单的考生是 09450。要解释这两个考号为什么不同，先看图 6 的最终名次，再倒回最后三次堆顶变化。"
)
pic("rank", "图 6　种子 42 下的完整录取名单", 12.1, 7.8)
cap("表 5　最后三次替换及替换后的录取线")
tab(
    ["替换次序", "新入选考号", "被替换考号", "新堆顶考号", "录取线（分）"],
    [
        ["67", "09076", "07795", "05473", "99.90"],
        ["68", "09307", "05473", "00123", "99.90"],
        ["69", "09450", "00123", "02796", "99.91"],
    ],
    [2.6, 3.4, 3.5, 3.4, 3.5],
    10.5,
    22,
)
par(
    "第 68 次替换，堆顶从 05473 变为 00123，分数仍是 99.90。因为小考号优先，两人虽同分，先被挤出的是考号较大的 05473。只记录分数，就看不出录取线发生过这次变化。"
)
par(
    "第 69 次替换时，09450 以 99.96 分入选，最终排第 8。原有候选 02796 成为新的堆顶，其后 550 人都没能再改变名单。正式运行耗时 13.50 微秒。前十名的名次、考号和成绩与独立排序及旧版完全一致。"
)
sub("5.5　十亿取千的结果与存储量", True)
par(
    "程序连续生成 1000000000 个 30 位整数，堆顶替换 13791 次。正式运行计时 1703974.20 微秒，约 1.704 秒，包括生成、筛选和整理，打印之前停止计时。这里没有对十亿项做全量排序。"
)
pic("head", "图 7　前十项中，第 4 项和第 5 项相等", 16.4)
par(
    "第一行最左侧的 1 是名次。其后五个数中，最大的是 1073741823，末两个都是 1073741820。第二行从第 6 项开始，两个相同的数各占一个名次。"
)
pic("tail", "图 8　第 986 至 1000 项及处理总量", 16.4)
par(
    "从第 996 项开始再读五个数，末项为 1073740819。复核时，先检查每行首项名次是否递增 5，再依次比较全部 1000 项及重复次数。固定种子下，新旧输出完全相同。"
)
cap("表 6　十亿项的元素存储量推算")
tab(
    ["对象", "项数", "每项字节", "元素合计 / B"],
    [
        ["全量保存（理论）", "1,000,000,000", "4", "4,000,000,000"],
        ["流式候选区", "1,000", "4", "4,000"],
    ],
    [5, 4, 3, 4],
    11,
    22,
)
par(
    "两者相差 100 万倍。计算只统计键所占空间，未计入容器、运行库和其他进程开销。实验为公平比较而准备的共享输入也不属于正式流式算法的候选区。"
)
sub("5.6　全量排序与流式筛选的耗时", True)
par(
    "每组预先用 next30 生成相同的未排序输入，重复 10 轮。排序组每轮先复制原数组，计时区间执行降序 std::sort；堆组预留空间后计时，逐项 offer，再 finish。排除数据生成、复制、结果验证和打印。奇数轮先排序，偶数轮先堆，逐轮核对全部前 K 项。"
)
cap("表 7　每组 10 轮的耗时统计（单位为微秒，加速比为排序均值除以堆均值）")
tab(
    ["N / 万", "K", "排序均值", "排序中位", "堆均值", "堆中位", "加速比", "替换数"],
    [[v[1] // 10000, v[2], *[f"{x:.2f}" for x in v[3:8]], v[8]] for v in a],
    [1.6, 1.7, 2.65, 2.65, 2.28, 2.28, 1.84, 1.84],
    9.5,
    18,
)
note("上半表固定 K，下半表固定 N。中位数取排序后第 5、6 个观测值的平均数。")
pic("chart", "图 9　两次独立采集的逐轮堆耗时（N=100 万，K=10）", 16.2)
par(
    "两组实验都有 N=100 万、K=10 这一行。两次都替换 115 次，但图 9 中第一组的最短时间为 1148.0 微秒，仍高于第二组的最长时间 1072.4 微秒。两组加速比分别为 44.44 和 57.66。机器负载和频率未固定，现有记录不足以解释差异，因此分开列出两组观测。"
)
sub("5.7　输入量和名额对替换次数的影响", True)
cap("表 8　固定 N=100 万时，元素存储量及替换次数")
tab(
    ["K", "全量副本 / B", "堆元素 / B", "替换次数", "均值加速比"],
    [[v[2], f"{v[9]:,}", f"{v[10]:,}", v[8], f"{v[7]:.2f} 倍"] for v in a[4:]],
    [2.2, 3.9, 3.4, 3, 3.5],
    11,
    22,
)
par(
    "固定 K=10 时，输入从 1 万增至 1000 万，替换次数从 71 增至 141。两组从相同种子出发，前 1 万项相同，因而新增的 999 万项中只有 70 项进过堆。堆始终只需 40 B，排序副本从 40000 B 增至 40000000 B。这里的一万项用 next30 生成，和菜单 1 的成绩键不同。"
)
par(
    "固定 N 后，K 从 10 增至 100，替换次数由 115 增至 922，堆耗时均值反而少了 1.58 微秒。与图 9 中相同参数下的波动相比，这点差值不足以说明哪组更快。到 K=10000 时，替换增至 46363 次，最后还要整理一万项，均值加速比降至 12.11。"
)
sub("5.8　B2 路线与方案的独立验证")
par(
    "参考程序用普通访问数组枚举简单路径，不采用图 4 的剪枝。我们逐项检查邻接关系、端点、顶点唯一性、覆盖与掩码，再对照单次路线、两组候选及配对的完整集合。"
)
cap("表 9　改变边集后的完整集合检验")
tab(
    ["图", "单次", "两次", "含北门", "不含北门", "比较次数"],
    [
        ["原图", 45, 10, 217, 232, 50344],
        ["关闭 4–6", 10, 4, 124, 168, 20832],
        ["孤立办公楼", 0, 0, 178, 177, 31506],
    ],
    [3.6, 2, 2, 2.5, 2.9, 3.2],
    10.5,
    21,
)
par(
    "先在原图输出中查找相邻的 4、6，两个方向都算。有 35 条路线和 6 组方案经过这条路。删边不会产生新解，预计还剩 10 条和 4 组，封路后逐条核对正好相符。另一组测试从原图删去 11–12 和 12–1，办公楼被孤立，虽有候选，却没有一组能覆盖办公楼。"
)
sub("5.9　单次游览中途可以经过校门", True)
par(
    "任务书的单次示例对应路线 6。它从北门出发，在到达南门前访问了九个景点，途中没有经过第三座门。单看这个例子，还检验不出搜索是否会在第一次遇到出口时过早停止。"
)
pic("route", "图 10（a）　路线 6 从北门到南门", 16.6)
pic("via", "图 10（b）　路线 45 从西门到东门，途中经过南门", 16.6)
par(
    "路线 45 的前三站是西门、教学楼、办公楼，第四站已经到了南门。此时还有七个景点没有访问，搜索必须继续。走完这条路线才到达合格的终点东门。"
)
sub("5.10　两次游览中不能按掩码去重")
par(
    "下面两组方案的第二趟完全相同。第一趟都从北门走到东门，但经过体育场和计算机学科楼的顺序恰好相反。"
)
pic("pair2", "图 11（a）　方案 2 先到体育场", 16.7)
pic("pair9", "图 11（b）　方案 9 先到计算机学科楼", 16.7)
par(
    "两组方案的掩码都是 (121, 8070)。方案 3 和 10 也有同样的现象，掩码均为 (249, 7942)。若用掩码组合充当唯一标识，十组方案会被压成八组。因此，配对时可以只比较集合，保存答案时还要保留节点序列。"
)
sub("5.11　普通访问数组与位掩码的配对耗时", True)
par(
    "原图 DFS 调用 4744 次。单次 45 条，每条有两种方向，共 90 种；两次 10 组，每趟均可独立反向，共 40 种有向走法，交换两趟不再累计。规范化旧输出后，全部 45 条和 10 组与本次结果一致，任务书的两项示例均位于第 6 项。"
)
par(
    "先搜索一次，固定 217 条含北门与 232 条不含北门的候选。数组组先标记第一趟，每对复制标记并检查第二趟与全覆盖；掩码组用互补值比较。双循环顺序相同，每轮均执行 217×232=50344 次判断，写入相同的 10 组方案。"
)
par(
    "预热后分 10 批，每批 100 轮，奇数批先数组、偶数批先掩码。两组在计时内都写入结果并按同一方式消费，排除 DFS、打印和独立验证。每批总微秒数除以 100，得到下表的每轮样本。"
)
cap("表 10　配对单轮耗时，单位为微秒")
br = [[x[0], f"{int(x[2]) / 100:.2f}", f"{int(x[3]) / 100:.2f}"] for x in b]
tab(
    ["批次", "数组", "掩码"] * 2,
    [x + y for x, y in zip(br[:5], br[5:])],
    [2, 3, 3] * 2,
    11,
    20,
)
cap("表 11　10 个批次样本的汇总，每种方法共执行 1000 轮")
tab(
    ["判断方式", "均值 / 微秒", "中位数 / 微秒", "每轮比较", "每轮方案"],
    [
        ["普通数组", "57.378", "57.595", 50344, 10],
        ["位掩码", "13.993", "14.010", 50344, 10],
    ],
    [3.4, 3.4, 3.6, 3, 2.8],
    10.5,
    21,
)
par(
    "每批的 100 轮都要找回相同的 10 组方案。掩码组最慢的一批折合每轮 14.21 微秒，仍低于数组组最快一批的 56.10 微秒。按均值计算，57.378 ÷ 13.993 约为 4.10。两组循环次数相同，节省的是每一对路线逐点标记和检查覆盖的工作，不能把这个比值套到整个程序上。"
)
h("六、课题完成过程中遇到的问题及解决方法", True)
sub("6.1　新旧程序的路线计数差异")
par(
    "同一张图，旧程序输出 90 条单次路线和 40 组两次方案，新程序输出 45 条和 10 组。即使两种计数的比值恰好是 2 和 4，仍然可能有一条路线重复，另一条路线遗漏。"
)
par(
    "我们把旧记录中每一趟都转成小编号校门在前的顺序，成对时把含北门的一趟放在前面，再逐条比对。随后将新结果反向展开，检查旧输出里是否确实包含每个方向。两边都没有多余或缺失的序列。"
)
sub("6.2　用小图复查同掩码路线")
par(
    "图 11 中的两组方案只差两个景点的先后顺序。我们在测试图上保留一个更小的例子，让两条北门出发的路线与同一条南门出发的路线配对。"
)
mono(
    "北门路线一    0 → 4 → 5 → 6 → 2       掩码 117\n北门路线二    0 → 5 → 4 → 6 → 2       掩码 117\n共同的第二趟  1 → 12 → 11 → 10 → 9 → 7 → 8 → 3"
)
par(
    "两条北门路线都通过互补检查。若先按掩码去重，就只剩一个方案。测试逐一核对这两组节点序列，可以发现候选被覆盖的问题。"
)
sub("6.3　命令解释器找不到构建脚本")
par(
    "复测时把源码和报告复制到一个没有可执行文件的新目录，照讲解稿输入 build.bat，命令解释器却提示找不到脚本。检查发现本机未启用当前目录的默认程序查找。改成 .\\build.bat 和 .\\exp.exe 后，再从讲解稿中提取命令执行，正式程序和两套测试都通过了。"
)
sub("6.4　单次计时与批量计时的差异")
par(
    "菜单 4 的记录中，搜索用了 86.90 微秒，配对用了 26.10 微秒。表 11 中掩码组却只有 13.993 微秒。前一个配对时间来自一次实际调用，后一个数是预热之后分批执行、连同统一的结果消费一起计时得到的均值。"
)
par(
    "为便于重算，我们分别保留了《新版完整输出.txt》和两份实验数据 CSV。复查 B2 第一批时，数组组 5789 微秒、掩码组 1377 微秒，各除以 100 才是表 10 中的 57.89 和 13.77 微秒。"
)
for n in nodes[215:246]:
    item = cp(n)
    body.insert(len(body) - 1, item)
    if n is nodes[215]:
        Paragraph(item, doc).paragraph_format.page_break_before = True
sub("本次设计中的 AI 使用记录")
par(
    "（1）使用范围。Codex 参与了需求分析、代码集成、实验执行、统计和报告撰写。三个 DeepSeek V4.1 Flash（WorkBuddy）子任务分别生成 A2 算法及测试、B2 算法及测试和演示网页。"
)
par(
    "（2）交互过程。先提供任务书、原图、重构要求和旧版结果，再逐步明确比较方法。A2 需要按名次比较完整千项，B2 需要先统一路线方向，再比较每一条路径。对两题都只要求“与旧版一致”，并不足以说清楚哪些差异可以接受。"
)
par(
    "（3）检查和修正。检查 offer 的复杂度说明时，需要把刚好收到第 K 项的那次调用单独拿出来。它要一次建堆，耗时 O(K)。只有堆已经建好之后，接受一个更优键才是沿树高下沉。头文件已经区分了这两种情况。"
)
par(
    "（4）验证的局限。网页和控制台都按相同编号搜索，两者一致仍有可能共同读错原图。为此还要对照任务书逐条核查 23 条路，用不含正式剪枝的参考搜索检查漏解，并用删边前的路线预测删边后的结果。"
)
par(
    "（5）反思。自动整理上千个数和上百条有向路线，节省了逐行比对的时间。但“重复”究竟指什么，仍要看题意。A2 中相同的数可以占两个名额，B2 中同一条路反过来走只列一次，而互换两个景点的先后次序又应算两条。这些规则要先写清楚，测试结果才有意义。"
)
h("八、总结", True)
par(
    "回看两道题，决定能否舍弃一条记录的关键在于它以后还有没有用。堆满后，入选下界只会保持或提高，低于下界的键可以立即丢弃。校园图上，走过哪些顶点决定两条路线能否互补，按什么次序走则决定它们是不是同一条路线。这部分信息必须保留到输出。"
)
par(
    "固定 K=10 时，输入量从 1 万增到 1000 万，候选元素始终只占 40 B，堆相对全量排序的均值加速比由 31.21 增至 55.78。实际十亿取千用了 4000 B 存放候选，1000 项及其重数与旧版逐项相符。"
)
par(
    "按相同的顺序检查 50344 对候选，普通数组和位掩码都找到了 10 组解。掩码组平均每轮少用 43.385 微秒。对这张只有 13 个顶点的图，一个整数就足以表示全部地点；换成更大的图，需要重新考虑集合的表示和候选配对的开销。"
)
par(
    "还有一个值得继续做的实验。表 7 中相同输入的两次计时相差较大，下一次可以把不同 K 的实验交错安排，每轮轮换起始组，同时换用多个种子。这样才能进一步分清，耗时变化中有多少与运行时段有关，有多少与替换次数有关。"
)
h("参考文献")
for i, s in enumerate(
    [
        "南京邮电大学计算机科学与技术系．算法与数据结构设计任务书 [Z]．课程材料《4-任务书.docx》，A2、B2 及校园道路原图。",
        "Sedgewick R, Wayne K. Algorithms, 4th Edition: 2.4 Priority Queues [EB/OL]. [2026-12-16]. https://algs4.cs.princeton.edu/24pq/",
        "Sedgewick R, Wayne K. TopM.java [EB/OL]. [2026-12-16]. https://algs4.cs.princeton.edu/24pq/TopM.java.html",
        "Sedgewick R, Wayne K. AllPaths.java [EB/OL]. [2026-12-16]. https://algs4.cs.princeton.edu/41graph/AllPaths.java.html",
    ],
    1,
):
    p = style(doc.add_paragraph(), 18, 6)
    p.alignment = 0
    p.paragraph_format.left_indent = Pt(20)
    p.paragraph_format.first_line_indent = Pt(-20)
    fmt(p.add_run(f"[{i}] {s}"), 11)
pages = [
    [("main.cpp", 1, 22), ("console.h", 1, 27)],
    [("console.cpp", 1, 43)],
    [("console.cpp", 44, 82)],
    [("top.h", 1, 52)],
    [("top.h", 53, 96)],
    [("top.cpp", 1, 52)],
    [("top.cpp", 53, 105)],
    [("campus.h", 1, 37)],
    [("campus.h", 38, 71)],
    [("campus.cpp", 1, 58)],
    [("campus.cpp", 59, 103)],
    [("tour.cpp", 1, 41)],
    [("tour.cpp", 42, 85)],
]
for i, items in enumerate(pages):
    for j, (name, start, end) in enumerate(items):
        src = (root / "code" / name).read_text("utf-8-sig").splitlines()
        assert len(src) >= end
        sub(f"附录 A　{name}　　第 {start}–{end} 行", j == 0)
        mono(
            "\n".join(src[start - 1 : end]),
            9,
            12.7
            if len(items) > 1
            else 11.5
            if end - start >= 54
            else min(15, 673 / (end - start + 1)),
        )
buf = io.BytesIO()
doc.save(buf)
with (
    zipfile.ZipFile(template) as orig,
    zipfile.ZipFile(buf) as fresh,
    zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z,
):
    for name in fresh.namelist():
        new = name in [
            "word/document.xml",
            "word/_rels/document.xml.rels",
            "[Content_Types].xml",
        ] or name.startswith("word/media/")
        z.writestr(
            name, (fresh if new or name not in orig.namelist() else orig).read(name)
        )
print("saved", len(doc.sections), len(doc.tables))
