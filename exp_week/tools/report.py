import io
import json
import zipfile
from copy import deepcopy as cp
from pathlib import Path
from textwrap import dedent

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
stats = json.loads((here / "stats.json").read_text("utf8"))
a, batch, menu = stats["a"], stats["b"], stats["menu"]
ar, ma = stats["ar"], stats["ma"]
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
        p.paragraph_format.first_line_indent = Pt(0)
        fmt(r, 10.5)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(5)
        if s.startswith("表"):
            p.paragraph_format.keep_with_next = True
    if idx == 26:
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.line_spacing = 1.5
        fmt(r, 12)
        p.paragraph_format.widow_control = True
    if idx == 25:
        fmt(r, 14, "SimSun", bold=True)
        p.paragraph_format.keep_with_next = True
        if not new:
            p.paragraph_format.space_before = Pt(5)
    if new:
        p.paragraph_format.page_break_before = True
    return p


def h(s, new=False):
    return par(s, 25, new)


def sub(s):
    # 第一章沿用原稿的两处小标题。
    p = style(doc.add_paragraph(), 24, 4)
    num, label = s.split("　", 1)
    fmt(p.add_run(num + "   "), 13, "黑体", bold=True)
    fmt(p.add_run(label), 13, "黑体")
    tag(p._p.pPr, "outlineLvl", val=1)
    p.paragraph_format.keep_with_next = True
    return p


def section(label, new=False):
    # 沿用模板中同级标题的格式，先推导算法，再说明具体结构。
    idx = 58 if label == "1 算法设计" else 43
    p = doc.add_paragraph()
    p._p.append(cp(nodes[idx].pPr))
    r = p.add_run(label)
    r._r.insert(0, cp(nodes[idx].find(qn("w:r")).rPr))
    f = p.paragraph_format
    f.keep_with_next = True
    f.space_before = Pt(0 if new else 4)
    f.space_after = Pt(3)
    f.page_break_before = new
    if label.startswith(("1 ", "2 ", "3 ")):
        tag(p._p.pPr, "outlineLvl", val=1)
    return p


def cap(s):
    par(s, 37)


def pic(name, caption, w=16, height=16):
    file = here / "figures" / (name + ".png")
    if name == "campus-map":
        file = materials / "仙林校区地图与道路图.png"
    elif not file.is_file():
        file = ev / "报告截图" / (name + ".png")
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
            if i == 0 or (ntable == 3 and i == 4):
                tag(
                    borders,
                    "bottom",
                    val="single",
                    sz="6" if not i else "4",
                    color="000000",
                )
            p = style(c.paragraphs[0], lh)
            p.alignment = 1 if not i or w < 7 else 0
            if i and ntable in (3, 4, 5) and j > 0:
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
    if sz == 10.5:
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
    return p


par(title, 24)
h("一、课题内容和要求")
par("我的学号末两位是 07，除以 5 余 2，按任务书选做 A2 和 B2。")
sub("1.1　A2　物理竞赛录取").paragraph_format.space_before = Pt(1)
par("全国有 1 万人参加物理竞赛。只录取前 10 名，按成绩从高到低公布名单，其余考生无需排名。")
par("扩展题：要求从 10 亿个数中找出最大的 1000 项。")
sub("1.2　B2　游览校园").paragraph_format.space_before = Pt(1)
par("用邻接表或邻接矩阵表示下图的道路，给出至少一条路线。从一座校门进，走遍九个景点，从另一座校门出。途中可以经过其他校门，任何地点都只能经过一次。")
par("扩展题：把游览分成两趟。两趟合起来走遍九个景点，不能共用景点或校门。")
par("程序须分层清晰，命名规范，注释说明变量、函数、参数、返回值和关键步骤。")
pic("campus-map", "题图　南京邮电大学仙林校区地图与游览道路图", 14.6)

h("二、课题需求分析", True)
section("（1）A2 物理竞赛录取")
par("一万名考生中只录取十人。成绩相同时，本程序约定考号小的排在前面。这样即使第十名和第十一名同分，也能确定最后一个名额归谁。")
par("按考号依次处理成绩。若已有十人排在某位考生之前，即使余下的考生成绩都比他低，他也无法入选。因此，名单只需保留当前的前十名。")
par("扩展题要求从十亿个整数中选出最大的一千项。相同的数按出现次数计入名次。例如从 9、9、8 中选最大的两项，结果应为 9、9。")
section("（2）B2 游览校园")
par("单次游览要求从一座校门出发，经过全部九个景点，由另一座校门离开。途中经过校门可以继续走，但不能重复经过同一地点。")
par("分两次游览时，每趟各用两座校门，四座门恰好用完。因此两条路线都不能再经过其他校门。两趟合起来要把九个景点各走一遍。")
par("从北门到三食堂，先去体育场再去计算机学科楼，或把两站的次序对调，都能走通。程序应保留这两种走法。同一条路线原路反走，只列一次。")
pic("functions", "图 1　程序功能框架图", 15.5)
par("", 37)  # 保留原稿中功能图与菜单表之间的空行。
cap("表 1　控制台菜单与输出内容")
tab(
    ["菜单", "操作", "输出及检查重点"],
    [
        ["1", "万人选十", "只列前十，考号补足五位，成绩保留两位小数。"],
        ["2", "十亿取千", "每行五项，行首标名次。末行从 996 开始。"],
        ["3", "单次游览", "反向走法合并展示，另列有向走法总数。"],
        ["4", "两次游览", "先列含北门的一趟，再列与它互补的一趟。"],
        ["5", "邻接表", "每个顶点列出编号、度数、名称与相邻顶点。"],
        ["0", "退出", "结束程序，读到文件末尾也正常退出。"],
    ],
    [1.6, 3.3, 11.5],
    11,
    19,
)
h("三、课题相关数据结构及算法设计", True)
section("1 算法设计")
section("（1）A2 前 K 项的筛选")
par("万人竞赛只公布前十名。读到第十一份成绩时，只要与当前第十名比较，就知道是否要更新名单。若换入新考生，下一步得找出新的第十名。")
par("把十人按名次排好，每次插入可能要移动多项。若只放在无序数组里，每次替换后又要从头找最小值。筛选过程中只需随时知道排在末位的是谁，所以用小根堆保存名单，让最小的排名键始终在堆顶 [2]。")
pic("aflow", "图 2　小根堆筛选流程", 15.3)
par("例如从五个数中选出最大的三个。读入 7、4、6，建堆后为 [4, 7, 6]。读入 8 时，淘汰堆顶的 4，将较小的孩子 6 上移，8 填入空位，堆变为 [6, 7, 8]。再读入 6，已有三项不小于它，名单保持不变。")
par("设要保留的项数为 K。先将前 K 项全部入堆。以后每读入一项，若它不超过堆顶，已有 K 项不小于它。若它超过堆顶，换出最小项后，堆里仍是已读数据中最大的 K 项。最后只需对这 K 项排序。")
par("十亿取千也按这个办法处理。把考生的排名键换成整数，名额改为 1000，每生成一个数就交给堆处理，无需保存十亿项输入。")

section("（2）B2 单次游览路线的搜索", True)
par("从北门出发，第一步可以到体育场，也可以到计算机学科楼。先沿体育场这条路往下走，遇到岔路继续选一个没走过的地点。当前路线走不通，就退回上一站，试另一条路。这样逐段延伸和退回的过程可以用深度优先搜索实现 [4]。")
par("每走一步，都要知道下一站与当前位置是否相邻、此前是否到过。前一项由道路图确定，后一项随路线变化。北门只有两个邻点，用邻接表可以直接取出这两个地点。同一个地点可以出现在不同路线中，因此访问标记只对当前路线有效，回退时要恢复。")
pic("bflow", "图 3　游览路线的深度优先搜索与回溯", 15.6)
par("单次游览允许途经其他校门。例如从西门经教学楼、办公楼到南门，只走了两个景点。此时若把南门当作终点并停止搜索，就会漏掉图 12 的路线 45。因此，遇到校门时先检查能否记下一条路线，再判断能否继续走。")
par("每条道路都可以反向通行。规定起点门的编号小于终点门，两种方向中就只会记录一种。四座门编号为 0～3，只需从 0、1、2 号门出发。若尚未经过的门中已没有编号大于起点的门，继续搜索也找不到新的合法终点，可以结束这个分支。")

section("（3）B2 两次游览路线的配对", True)
par("两趟游览要用四个不同的端点，恰好用完四座校门。若一趟途中还经过别的门，另一趟就无法选出两个端点。因此，搜索到编号大于起点的校门时，若途中没经过其他门，就保留这段路线供配对。")
par("每组方案恰有一趟经过北门。将候选路线按是否经过北门分成两组，从两组中各取一条，就能避免把同一方案交换次序再算一次。")
pic("campus", "图 4　校园道路及两次游览路线（粗实线为第一趟，虚线为第二趟）", 15.6)
par("按图 4 的实线从北门走到西门，途中经过体育场、三食堂、计算机学科楼和图书馆。剩下南门、东门和五个景点。图中的虚线恰好将这七个地点连成另一条路线。")
par("由此可以把配对归结为集合判断。第一趟走过的地点，第二趟都不能再走。第一趟没有走过的地点，第二趟必须全部走到。图中只有 13 个顶点，用一个整数的 13 个二进制位就能表示这两个互补的集合。")
par("在两次游览的路线配对中，需要判断两条路线是否有重复经过的地点，以及是否共同覆盖了全部景点和校门。最直接的方法是使用布尔数组记录各地点的访问情况，再逐个检查。但考虑到校园图只有 13 个顶点，每个顶点又只有经过和未经过两种状态，恰好可以用二进制中的 1 和 0 表示。因此，我采用位掩码（Bitmask）记录一条路线所经过的地点。")
par("将每个顶点的编号与二进制位一一对应，第 i 位为 1 表示经过顶点 i，为 0 表示未经过。这样，只需一个无符号整数就能记录全部 13 个顶点的访问情况。")
par("以图 4 中的两条路线为例，第一趟经过的顶点为 0、4、6、5、9、2，第二趟经过的顶点为 1、12、11、8、10、7、3。按照顶点编号从 12 到 0 的顺序排列，得到以下掩码。")
mono("第一趟掩码     0001001110101     629", 11, 18)
mono("第二趟掩码     1110110001010    7562", 11, 18)
mono("全部顶点掩码   1111111111111    8191", 11, 18)
par("观察可知，两条路线的掩码恰好互补。第一趟经过的地点，第二趟不能经过；第一趟未经过的地点，第二趟必须经过。因此，将全部顶点的掩码 ALL 与第一趟的掩码进行按位异或运算，就能得到第二趟应当经过的地点集合。")
mono("unsigned missing = ALL ^ a.mask;", 11, 18)
par("本例中，8191 与 629 按位异或得到 7562，恰好等于第二趟的掩码，说明两条路线没有重复经过任何地点，也没有遗漏任何地点，满足配对要求。")
par("采用这种方法后，每组候选路线只需比较两个整数即可判断是否符合要求。同时，由于位掩码只能表示经过了哪些地点，无法反映经过的先后顺序，因此仍需保留原始路径序列，避免将经过相同地点但行走顺序不同的路线误认为同一条路线。")
par("设两组候选分别有 M、N 条。逐点检查每一对路线，最坏需要 O(MNV) 时间，V 为顶点数。本题的集合能放进一个整数，判断一对路线是否互补只需常数时间，全部判断需 O(MN) 时间。两种方法检查的候选对数相同。")

section("2 主要数据结构", True)
section("（1）A2 成绩与考号")
par("录取时先比较成绩，同分再比较考号。若堆中只存成绩，输出时无法区分两位同分考生。因此把两项信息合成一个排名键 Key，并规定键值越大，名次越靠前。")
par("成绩乘以 100 后四舍五入，得到 0～10000 的整数，考号范围为 1～10000。两者各用 16 位就足够。32 位无符号整数的高 16 位保存成绩，低 16 位保存 65535 减去考号。")
pic("ranking", "图 5　两名同分考生的排名键（各段用十进制表示）", 15.8)
par("图 5 中两人的成绩均为 79.27 分，高位同为 7927。考号 00015 的低位为 65520，比 00018 大 3，所以 00015 排在前面。成绩每高 0.01 分，高位对键值的贡献就增加 65536，超过低位可能产生的最大差值。")
par("键值右移 16 位得到成绩整数。用它除以 100，商为整数部分，余数补足两位作小数部分。用 65535 减去低位的值还原考号。十亿取千直接用 30 位整数作键。")
section("（2）A2 候选堆 TopK")
par("TopK 的三个成员分别为候选数组 data、名额 capacity 和替换次数 replaced。构造时只预留 K 项空间，数组仍为空。读满 K 项时一次建堆，以后每换入一项，replaced 加 1。最初填入的 K 项不计入替换次数。")
par("数组从下标 0 开始。下标 i 的左右孩子分别在 2i+1 和 2i+2，父结点的键不大于任一孩子。筛选时 data[0] 是堆中最小项。输出前，finish 反复将堆顶移到未排序区的末尾，缩短堆长并调整剩余元素，最终得到降序序列。")
par("从最后一个非叶结点向前建堆。高度至少为 h 的结点至多有 K/2ʰ 个，下沉总层数不超过 K/2 + K/4 + …，建堆时间为 O(K) [2]。")
par("读入 N 项，堆满后替换 R 次。若 1≤K≤N，扫描、替换和最后排序共需 O(N + R log K + K log K) 时间，最坏为 O(N + N log K)，候选空间为 O(K)。K=1 时只留最大值，N<K 时将读到的 N 项全部排序。")

section("（3）B2 校园图 Graph", True)
par("四座校门编号为 0～3，九个景点编号为 4～12。Graph 的成员 adj 是由 13 个动态数组组成的邻接表，adj[i] 只存与顶点 i 直接相连的顶点编号。地点名称由 names[i] 取得。下面列出图 4 中三个地点的邻接表。")
mono("adj[0]   北门             4  5\n"
     "adj[4]   体育场           0  5  6\n"
     "adj[5]   计算机学科楼     0  4  2  6  9", 11, 18)
par("北门与体育场之间有一条双向道路，所以 adj[0] 中有 4，adj[4] 中也有 0。按此方法登记 23 条道路，共有 46 个邻接项。设顶点数为 V、边数为 E，建表的时间和空间均为 O(V+E)。")
section("（4）B2 路线 Path")
par("Path 中的 nodes 依次保存顶点编号，mask 记录已经过的地点。顶点 i 对应从右往左数的第 i+1 位。最低四位表示校门，DOORS=15。其余九位表示景点，SPOTS=8176。全部 13 个二进制位均为 1 时，ALL=8191。")
par("以图 4 为例，第一趟的 nodes 为 [0, 4, 6, 5, 9, 2]。将这六个编号对应的位设为 1，得到 1+16+64+32+512+4=629。第二趟应经过的地点如下。")
bits = mono("a.nodes  [0,4,6,5,9,2]\ta.mask\t0001001110101\t 629\n"
            "b.nodes  [1,12,11,8,10,7,3]\tb.mask\t1110110001010\t7562\n"
            "\tALL\t1111111111111\t8191", 11, 18)
for stop in (7.2, 9.1, 12.4):
    bits.paragraph_format.tab_stops.add_tab_stop(Cm(stop))
par("a.mask 与 b.mask 的每一列恰有一个 1，说明没有重复或遗漏。图 14 中，体育场与计算机学科楼的次序不同，mask 却相同。因此配对时比较 mask，输出时仍要保留完整的 nodes。")
section("（5）B2 搜索结果 Result")
par("singles 保存单次游览路线。northPaths 和 otherPaths 分别保存含北门和不含北门的候选。配对成功后，用 TourPair 的 first、second 保存这两条路线，再将整组方案加入 pairs。calls 统计递归调用次数，comparisons 统计候选配对次数。")
par("设递归调用 P 次，最大度数为 Δ，检查邻点需 O(P(1+Δ)) 时间，递归栈和当前路径占 O(V) 空间。密图中 P 可能达到阶乘量级。若有 S 条单次路线、M 和 N 条候选、Q 组配对，复制并保存路线另需 O((S+M+N+2Q)V) 时间和空间。")

h("四、源程序代码", True)
section("1 A2 物理竞赛录取及十亿取千")
par("万人赛用 offer(heap, rankKey(cents, id)) 逐人筛选。十亿取千用 offer(heap, next30(seed)) 边生成边筛选，堆中最多存放 1000 项。")


def excerpt(title, name, start, stop):
    """按行号摘录正式源码，正文在代码下方说明该段的作用。"""
    lines = (root / "code" / name).read_text("utf-8-sig").splitlines()
    snippet = dedent("\n".join(line.partition("//")[0].rstrip()
                               for line in lines[start - 1:stop]))
    section(f"{title}（{name} 第 {start}–{stop} 行）")
    block = mono(snippet, 10.5, 14.5)
    block.paragraph_format.keep_together = True
    block.paragraph_format.keep_with_next = True


excerpt("（1）排名键的生成", "top.h", 27, 29)
par("左移 16 位给考号留出位置。低位写入 65535−id，使同分时小考号优先。")
excerpt("（2）前 K 项的维护", "top.cpp", 39, 48)
par("TopM [3] 先插入再删除超额项。这里收满时建堆，之后只有超过堆顶的键才换入。与堆顶相等时，替换前后的值相同，可以跳过。堆内的重复值仍各占一个名额。")
excerpt("（3）堆顶替换后的调整", "top.cpp", 17, 26)
par("下沉时选较小的孩子填入空位，保证它不大于另一个孩子。若新键已不大于较小的孩子，就能直接填入。这样每层只移动一个孩子，新键最后写入一次。")

section("2 B2 校园道路及游览路线的搜索", True)
excerpt("（1）无向道路的登记", "campus.cpp", 24, 27)
par("边表 EDGES 中一条路只出现一次。两次 push_back 分别登记去程和回程。漏掉第二次登记，就不能保证同一条路线可以反向行走。")
excerpt("（2）单次游览的判断及候选路线的保存", "campus.cpp", 38, 50)
par("先确认当前位置是编号大于起点的校门。第一处判断检查九个景点是否全部到过，允许途中经过其他校门。第二处判断只检查走过的校门是否恰好为两个端点，不要求一趟走完九个景点。")
par("例如图 4 的第一趟从北门到西门，只走了四个景点，不能加入 singles。它只经过北门和西门，符合两次游览的候选条件，因此存入 northPaths。")
excerpt("（3）搜索分支的终止条件", "campus.cpp", 53, 55)
par("DOORS & ~mask 取出尚未经过的校门。右移 start+1 位，舍去编号不大于起点的门。结果为零时，没有可用的新终点。")
par("从西门（2）出发，只有东门（3）能作终点。刚到东门时，上式一定为真，若先执行这段代码再判断是否已走遍景点，就会漏掉合法路线。")

section("3 B2 回溯与两次游览的配对", True)
excerpt("（1）访问邻点与回溯", "campus.cpp", 57, 65)
par("对每个邻点，先检查对应位。若已访问，就跳过该点。否则把它加入路径，再递归尝试下一步。mask 按值传递，子调用将邻点对应的位设为 1，返回后上一层的 mask 不变。path 由各层共用，返回时需要手动弹出刚加入的顶点。")
par("例如北门先走到体育场，再到计算机学科楼。退回体育场后，path 应恢复为 [0, 4]，此时仍可改走三食堂。若遗漏 pop_back，后续输出就会多出一个实际没有经过的地点。")
excerpt("（2）两趟路线的互补判断", "campus.cpp", 87, 95)
par("第一趟确定后，ALL 与 a.mask 按位异或得到尚未经过的地点。图 4 中第一趟的掩码为 629，计算 8191 与 629 的异或得到 7562。第二趟的掩码等于 7562，便可将两条路线一起存入 pairs。")
par("找到一组方案后仍要继续检查。相同的地点可能有不同的访问顺序。如果在第一次匹配后跳出内层循环，可能遗漏另一条符合条件的路线。")
par("comparisons 在判断之前加 1，记录每一次尝试。原图共有 217 条含北门的候选和 232 条不含北门的候选，所以共比较 217 × 232 = 50344 次，最终保存 10 组方案。")

h("五、测试数据及其结果分析", True)
section("1 测试环境及程序运行")
par("2026 年 12 月 17 日在同一台 Windows 11 电脑上完成测试。处理器为 Core Ultra 9 285H，内存 31.50 GiB。进入 code 目录，运行 build.bat，以 MinGW-w64 GCC 15.2.0、C++17 和 -O2 编译，再运行 exp.exe。")
par("图 6、7、9、12、13 取自同一次运行。菜单计时见《截图完整输出.txt》。算法对照实验单独运行，按轮次保存原始数据。")
par("依次输入 1x、6、5。第一次输入含有多余字符，第二次超出菜单范围。程序两次提示重新输入，第三次正常显示邻接表，如图 6 所示。")
pic("input", "图 6　输入 1x 和 6 均被拒绝，输入 5 后显示邻接表及边数", 12.5, 7)
par(
    "空行、多个数和整数溢出也会触发重输。另用测试程序设置输入流的 badbit，确认程序能区分正常的文件结束与读取故障。"
)
section("2 A2 物理竞赛录取及十亿取千")
par(
    "将 test_a2.cpp 与 top.cpp 一起编译，用完整排序核对前 min(N,K) 项，覆盖递增、递减、重复和随机输入。空输入应返回空序列，N<K 时全部保留，K=1 时只留最大值。另测零分、满分和同分。N 为负或 K 非正时，程序拒绝调用。"
)
section("（1）物理竞赛录取结果", True)
par(
    f"以 42 为种子生成一万人成绩。菜单 1 用时 {menu[0]:.2f} 微秒，前十名与全量排序结果逐项相同。最后进入名单的是 08165，最终排在第五位。表 2 列出了最后三次替换。"
)
pic("rank", "图 7　万人竞赛录取名单，按成绩降序列出前十名，堆顶共替换 67 次", 12, 8.4)
cap("表 2　最后三次替换与录取线变化（分）")
tab(
    ["次序", "入选考号", "入选分数", "出局考号", "新堆顶考号", "录取线"],
    [
        ["65", "06169", "96.13", "03175", "02770", "94.57"],
        ["66", "06668", "99.79", "02770", "02935", "94.59"],
        ["67", "08165", "96.34", "02935", "04524", "95.18"],
    ],
    [1.8, 2.9, 2.9, 2.9, 3.2, 2.6],
    10.5,
    22,
)
par(
    "第 66 次替换时，06668 以 99.79 分入选，最终排第一。原第十名 02770 出局，02935 成为新的第十名，录取线只提高了 0.02 分。"
)
pic("replacement", "图 8　第 67 次替换时改变的四个数组位置。每格依次为考号和成绩", 15.8)
par(
    "第 67 次替换时，08165 以 96.34 分挤掉 02935。04524、03250、00679 依次上移，08165 落在下标 8。余下 1835 人都没超过 95.18 分。入选时间取决于考号顺序，最终名次取决于排名键。"
)
section("（2）十亿取千的运行结果", True)
par(
    f"以 42 为种子，连续两次调用 next15 拼成一个 30 位整数。共生成 10 亿项，保留最大的 1000 项。堆顶共替换 13791 次。图 9 中用时 {menu[1]:.2f} 微秒，约 {menu[1]/1e6:.3f} 秒，含生成、筛选和整理，不含打印。"
)
pic("billion", "图 9　同一轮的前十项、末十项与降序检查，省略中间 980 项", 16.3)
par(
    "第 4、5 项都是 1073741820，第 998、999 项都是 1073740820。相同的值各占一个名次。若先去重，第 5 项就已经与正确结果不符。图中第一项为 1073741823，第 1000 项为 1073740819。"
)
par(
    "为避免核对时漏行，我先检查 200 行的起始名次是否依次为 1、6、11，直至 996，再把每行的五个数依次连起来。全部 1000 项与旧版逐项一致，重复次数也相同。"
)
par(
    "每个整数占 4 B。若把十亿项全部存下，需要 40 亿字节，约 3.73 GiB。筛选时只需保存 1000 个整数，共 4000 B，约 3.91 KiB。两项都只计算元素本身，不含容器、分配器及程序运行的其他开销。"
)
section("（3）全量排序与小根堆的运行时间", True)
par(
    f"固定 K=10 时，输入由 1 万增至 1000 万，均值加速比从 {a[0][7]:.2f} 增至 {a[3][7]:.2f}。固定 N=100 万时，K 从 10 增至 10000，加速比由 {a[4][7]:.2f} 降至 {a[7][7]:.2f}。"
)
pic("speedup", "图 10　全量排序与小根堆的耗时比。两组横轴均从零开始", 16.4)
par(
    "每组用 next30 生成一份输入，重复 10 轮。排序组先复制数据，再计时执行降序排序。堆组先预留空间，再计时执行 offer 和 finish。奇数轮先排序，偶数轮先用堆。生成、复制、核验和打印均不计时，每轮都比对前 K 项。"
)
cap("表 3　Windows 分组实验。每组 10 轮，时间单位为微秒")
tab(
    ["固定", "N / 万", "K", "排序均值", "排序中位", "堆均值", "堆中位", "加速比", "替换数"],
    [["K" if v[0] == "fixed_k" else "N", v[1] // 10000, v[2], *[f"{x:.2f}" for x in v[3:8]], v[8]] for v in a],
    [1.1, 1.35, 1.55, 2.25, 2.25, 2.05, 2.05, 1.75, 1.72],
    9.5,
    18,
)
note("分隔线上方固定 K，下方固定 N。中位数取排序后第 5、6 个观测值的平均数。")
par(
    "表 3 的最大规模是 1000 万项，计时从数据准备好以后开始。菜单 2 还包含十亿项的生成时间，不能用表中的倍数推算十亿项全量排序的耗时。"
)
section("（4）重复测试与堆顶替换次数", True)
pic("chart", "图 11　固定 K 与固定 N 两批独立采集的逐轮堆耗时（N=100 万，K=10）", 16.2)
par(
    f"表 3 有两行的输入完全相同，都是 100 万项选 10 项，堆顶也都替换 115 次。两次测得的加速比却分别为 {a[2][7]:.2f} 和 {a[4][7]:.2f}。先看逐轮记录，固定 K 组第 4 轮用了 1585.5 微秒，随后的六轮都低于 920 微秒。少数慢轮次拉高了均值，所以这一组的均值为 {a[2][5]:.2f} 微秒，中位数为 {a[2][6]:.2f} 微秒。现有记录无法确定第 4 轮偏慢的原因。"
)
par(
    "堆满后还要读 N−K 项，其中只有 R 项需要换入。固定 N=100 万，K 从 10、100、1000 增至 10000 时，换入比例 R/(N−K) 依次为 0.0115%、0.0922%、0.695% 和 4.68%。K 增大后，更多输入需要下沉调整，最后要排序的候选项也随之增多。此时全量排序仍处理同样的 100 万项，两种算法的耗时差距就缩小了。"
)
par(
    "固定 K=10 时，输入从 1 万增至 1000 万，前 1 万项完全相同。替换次数从 71 增至 141，说明多读的 999 万项里，只有 70 项进过堆。候选元素始终只占 40 B，排序副本却从 4 万字节增至 4000 万字节。"
)
par(
    f"表 3 中 1 万选 10 的替换次数为 71，图 7 中为 67。前者输入的是 30 位整数，后者输入的是成绩和考号组成的排名键。因此不能直接用这两行数据衡量成绩分布对筛选时间的影响。"
)
section("（5）随机取余与截断正态分布的对照实验", True)
par("万人赛最初用随机数取余生成成绩。为了模拟多数人成绩集中、少数人得高分的情形，我改用截断正态分布。两种方法都只录取十人。如果只比较菜单总时间，就无法分清多花的时间用在生成成绩还是筛选名单上。")
par("原程序用 next15 生成 0～32767 的整数，再对 10001 取余。32768 除以 10001 余 2765，所以余数 0～2764 各有四个来源，其他余数各有三个来源。这种方法简单，但各分值出现的机会不完全相等。")
par("新方法用 Box–Muller 变换。取两个样本，各加 0.5 后除以 32768，得到介于 0 和 1 之间的 u 和 v。计算 z = √(−2 ln u) × cos(2πv)，再取 60 + 12z。60 和 12 是为模拟竞赛设定的截断前均值和标准差。超出 0～100 分就重抽，合格后保留两位小数。若直接把超出 100 的数都记作满分，就会人为增加满分人数。")
par("运行 test_a2.exe --scores，两组各预热一次，再依次使用种子 42～61。每个种子下各生成一万份成绩，奇数轮先用原方法，偶数轮先用正态法。第一段计生成和编码，第二段计堆筛选和整理。预分配和独立排序核验均不计时。")
cap("表 4　万人选十的分布对照（各 20 轮，列出中位数）")
original, normal = stats["dist"]["original"], stats["dist"]["normal"]
tab(["成绩生成方法", "生成与编码 / 微秒", "堆筛选与整理 / 微秒", "替换次数"],
    [[name, f"{v[0]:.2f}", f"{v[1]:.2f}", f"{v[2]:g}"] for name, v in [("原随机取余", original), ("截断正态", normal)]],
    [3.5, 4.4, 5, 3.2], 10.5, 22)
note("40 份名单均经独立排序逐名核对。原始记录见《成绩分布对照.csv》。")
par(f"两组生成与编码的中位耗时相差 {normal[0]-original[0]:.2f} 微秒，筛选与整理只相差 {normal[1]-original[1]:.2f} 微秒。正态法每次至少取两个样本，还要算对数、平方根和余弦。进入筛选阶段后，两组都只替换了约 70 次堆顶，大多数考生只需比较一次。")
par("这次实验中，额外耗时主要来自成绩生成。表 4 为了分段计时，先把排名键写入数组。菜单 1 则边生成边筛选，所以两个中位数之和不能代表菜单运行时间。")
section("3 B2 游览校园", True)
section("（1）单次游览与两次游览的运行结果")
par("按题图建立邻接表，分别选择菜单 3 和菜单 4。图 12、图 13 中的第 6 项分别对应任务书给出的单次路线和两次游览方案。")
pic("single", "图 12　菜单 3 节选。反向路线合并后共 45 条，对应 90 种有向走法", 16.6)
par("图 12 中，路线 6 从北门出发，走完九个景点后由南门离开。路线 45 则在第四站到达南门，继续经过一食堂等七个景点，最后从东门离开。")
pic("pairs", "图 13　菜单 4 节选。方案 2、6、9 的两趟路径及配对统计", 16.6)
par(
    "任务书示例先从西门到北门，再从东门到南门。方案 6 把两趟都反过来写，让编号小的校门排在前面。道路是双向的，逐段检查就能确认走的是同一组路。"
)
par(
    "再看方案 2 和 9。它们的第二趟完全相同，第一趟只有体育场和计算机学科楼交换了顺序。两种走法见图 14。"
)
section("（2）路线核对及封路测试", True)
pic("routes", "图 14　两条第一趟的顶点编号分别为 0–4–5–6–3 和 0–5–4–6–3", 16.4)
par(
    "方案 2 和 9 的掩码都是 (121, 8070)，方案 3 和 10 的掩码都是 (249, 7942)。因此，十组走法只有八组不同的地点集合。若把掩码当作路线编号，就会漏掉两组解。"
)
par(
    "将 test_b2.cpp 与 campus.cpp 一起编译，用独立程序枚举简单路径。它用布尔数组标记访问状态，跳过图 3 中的剪枝步骤。两套程序分别输出路线、候选和配对，再逐条检查相邻关系、端点、重复顶点及景点覆盖。"
)
cap("表 5　独立枚举与正式程序逐条核对的结果")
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
    "封闭体育场到三食堂的道路之前，我先在原结果里查找相邻的 4 和 6，两个方向都算。共有 35 条单次路线和 6 组两趟方案经过这条路。删边不会增加新路线，所以预计还剩 10 条和 4 组。重新搜索后，保留下来的路线与预测逐条一致。"
)
par("第二次测试从原图重新开始，只封闭办公楼通往教学楼和南门的两条路。办公楼成了孤立点，任何走法都无法到达。程序仍找到了 178 条含北门和 177 条不含北门的候选。逐对检查 31506 次后，无一对能覆盖办公楼，符合预期。")
section("（3）布尔数组与位掩码的配对时间", True)
par(
    "原图共调用 DFS 4744 次，得到 45 条单次路线和 10 组两趟方案。每条路线可反向走，两趟又能各自选择方向，因此分别有 90 种和 40 种有向走法。两趟交换先后不另计。"
)
par(
    "先搜索一次，得到 217 条含北门和 232 条不含北门的候选。数组法先标记第一趟，再逐点检查第二趟。掩码法直接比较第二趟与第一趟的补集。两组按相同顺序检查 50344 对候选，均找到 10 组解。"
)
par(
    "预热后分 10 批，每批 100 轮，交替执行两种方法。计时包括写入和读取配对结果，不含搜索、打印与核验。每批结束后核对全部方案，再用总耗时除以 100，作为该批的单轮耗时。"
)
par(
    f"第一批数组用时 {ar[0]*100:.0f} 微秒，掩码用时 {ma[0]*100:.0f} 微秒，分别折合每轮 {ar[0]:.2f} 和 {ma[0]:.2f} 微秒。10 批的均值为 {batch[0]:.3f} 和 {batch[2]:.3f} 微秒，中位数为 {batch[1]:.3f} 和 {batch[3]:.3f} 微秒。"
)
par(
    f"数组法第 9 批用时升至 {ar[8]:.2f} 微秒，拉高了均值。掩码法最慢的一批用了 {max(ma):.2f} 微秒，仍低于数组法最快一批的 {min(ar):.2f} 微秒。两组均值之比约为 {batch[4]:.2f}，这个倍数只适用于原图的配对阶段。"
)
pic("pairtimes", "图 15　原图配对的十批记录。每个点为该批总时间除以 100，单位为微秒", 16.4)
note("两组按相同顺序检查 50344 对候选。纵轴从零开始，实点与空心方块便于黑白打印。")
h("六、课题完成过程中遇到的问题及解决方法", True)
par("问题 1　改变成绩分布后，录取名单也随之改变，原来的前十名无法再用作核对依据。")
par("解决方法　按相同种子重新生成一万份成绩，将考生按成绩降序、同分按考号升序排列，再与程序输出逐名比较。十亿取千的输入没有改变，仍沿用原来的一千项作对照。")
par("问题 2　原程序列出 90 条单次路线，现程序只列出 45 条。仅凭数量减半，无法确定是否漏掉了某条路线。")
par("解决方法　将 45 条路线分别按正向和反向展开，再与原记录逐条核对。两次游览的每组方案按四种方向组合展开，统一把含北门的一趟放在前面。展开后的 90 条路线、40 组方案均与原记录相符。")
par("问题 3　两条路线的掩码相同，若每个掩码只保存一条路线，就会遗漏一部分走法。")
par("解决方法　每条路线分别保存顶点序列与掩码。为检查这一点，另建一张测试图，使下面两条从北门出发的路线都能与同一条南门路线配对。")
mono("北门路线一    0 → 4 → 5 → 6 → 2       掩码 117\n北门路线二    0 → 5 → 4 → 6 → 2       掩码 117\n共同的第二趟  1 → 12 → 11 → 10 → 9 → 7 → 8 → 3")
par("顶点 4 和 5 的次序不同，两条路线的掩码均为 117。程序输出两组方案，与预期一致。")
par("问题 4　菜单只运行一次，显示的配对时间与分批实验的平均值不同。")
par(f"解决方法　分别核对计时范围。图 13 中搜索用时 {menu[3]:.2f} 微秒，配对用时 {menu[4]:.2f} 微秒。分批实验经过预热，还计入读取配对结果的时间，掩码法平均每轮为 {batch[2]:.3f} 微秒。比较两种配对方法时，只采用同一批实验的记录。")
par("问题 5　自动复测根据退出码判断程序是否正确，还需确认检查失败时能返回非零值。")
par("解决方法　在测试副本中反转成绩解码的断言，A2 报告“成绩反解错误”。再让 B2 的一项检查必定失败。两份测试均返回退出码 1，恢复原条件后均返回 0。")
for n in nodes[215:246]:
    item = cp(n)
    body.insert(len(body) - 1, item)
    paragraph = Paragraph(item, doc)
    heading = n is nodes[215]
    prompt = paragraph.text[:3] in ("1. ", "2. ", "3. ", "4. ", "5. ")
    style(paragraph, 27 if heading else 16, 4 if heading or prompt else 1)
    for run in paragraph.runs:
        fmt(run, 14 if heading else 10.5, "SimSun", bold=heading or prompt)
    if heading:
        paragraph.paragraph_format.page_break_before = True
section("本次课程设计中 AI 工具的使用情况", True)
par(
    "（1）使用范围。Codex 参与了需求分析、程序实现、测试、制图和报告修改。WorkBuddy 协助编写两题的算法、测试和演示网页。成绩分布调整后，程序、截图和报告中的录取名单也随之更新。"
)
par(
    "（2）交互过程。我先提供任务书、校园原图和已有程序，再逐项说明要比较什么。例如，讨论成绩生成时，我保留原随机法作对照，只新增截断正态法，并要求分开测量生成和筛选耗时。"
)
par(
    "（3）检查和修正。说明 offer 的复杂度时，容易把每次插入都写成 O(log K)。实际读到第 K 项时才首次建堆，这一次要 O(K)。堆满后，落选只需一次比较，换入才需要下沉。代码注释已区分这三种情况。"
)
par(
    "（4）局限。网页和程序用了同一张图。若录入时就少了一条边，它们可能给出同样的错误结果。所以还要回到第 1 页的题图逐条核对道路，再用封路前的输出预测封路后的解。"
)
par(
    "（5）反思。AI 能很快比完一千个数，前提是先说清楚怎样才算重复。十亿取千要保留重复值，游览路线反向只算一条，交换中间两站却可能得到新路线。我把这三种情况分开写进测试。"
)
par(
    "以剪枝条件为例，判断能否继续搜索之前，还必须检查当前路线是否已经符合要求。路线 45 从西门（2）出发，到东门（3）时刚好走遍九个景点。此时编号大于 2 的校门已经用完。"
)
par(
    "若先判断能否继续走，递归会直接返回，路线 45 就消失了。先记录当前解，再判断还有没有可走的出口，才能保留这条路线。"
)
h("八、总结", True)
par(
    "这次设计中，我在两道题里都尝试减少需要保存的数据。物理竞赛只公布前十名，已经落选的考生可以直接舍去。游览校园却要列出具体走法。方案 2 和方案 9 只交换了两站的次序，如果只保存经过的地点，就少了一组方案。"
)
par(
    f"A2 的小根堆只保留 K 项。十亿取千时，候选元素共占 4000 B，结果与旧版逐项相符。把万人赛改为截断正态分布后，生成与编码的中位耗时增加了 {normal[0]-original[0]:.2f} 微秒，筛选与整理只相差 {normal[1]-original[1]:.2f} 微秒。分开计时，才看得出时间花在了哪一步。"
)
par(
    f"B2 保留了路线顺序，同时用一个整数表示走过的地点。两种方法都核对了 50344 对候选，找到了相同的 10 组方案。掩码法平均每轮节省 {batch[0]-batch[2]:.3f} 微秒，节省的是检查两条路线能否配对的时间。"
)
par(
    "这两项结论都有范围限制。排序对照最多测到 1000 万项，无法据此推算十亿项全量排序的时间。校园图只有 13 个顶点，若扩大地图，候选路线数和需要比较的组合数都会变化，仍需重新测量。"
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
