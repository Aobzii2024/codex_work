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
            if i == 0 or (ntable == 2 and i == 4):
                tag(
                    borders,
                    "bottom",
                    val="single",
                    sz="6" if not i else "4",
                    color="000000",
                )
            p = style(c.paragraphs[0], lh)
            p.alignment = 1 if not i or w < 7 else 0
            if i and ntable in (2, 3) and j > 0:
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
par("一万名考生中只录取十人。最终名单按名次列出考号与成绩，第十名的分数就是录取线。")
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
        ["2", "十亿取千", "保留最大的 1000 项，显示前三项和末三项。"],
        ["3", "单次游览", "节点编号用短横线连接，反向走法合并展示。"],
        ["4", "两次游览", "加号分隔两趟，含北门的一趟列在前面。"],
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
par("一万名考生中只录取十人。全量排序需要 O(N log N) 时间，还会排出其余 9990 人的先后。只保留当前前十名时，每读入一份新成绩，将它与当前第十名比较，就能判断是否需要更新名单。")
par("若用无序数组保存前 K 名，每次替换后都要扫描数组，找出新的第 K 名。小根堆把最小的排名键放在堆顶 [2]，用 O(1) 时间就能读出录取门槛。新键超过堆顶时才换入，沿一条分支向下调整，最多用 O(log K) 时间。")
pic("aflow", "图 2　小根堆筛选流程", 15.3)
par("例如只取最大的三项。读入 7、4、6 后，堆为 [4, 7, 6]。读入 8 时，淘汰 4，将较小的孩子 6 上移，得到 [6, 7, 8]。再读入 6，已有三项不小于它，可以跳过。")
par("收满 K 项时，它们恰好是已读数据的前 K 项。此后，凡是跳过的数都有至少 K 项不小于它。每次换入新数，淘汰的又恰好是原来的第 K 名。因此，读完后只需对堆中这 K 项排序。")
par("十亿取千沿用同一算法，把排名键换成逐个生成的整数，令 K=1000。候选空间为 O(K)，保存这一千个 32 位整数只需 4000 字节。")

section("（2）B2 单次游览路线的搜索", True)
par("按任务书的道路图 [1]，从北门出发，0-4-6 和 0-5-6 都能到达三食堂（6）。前一条路线已经走过体育场（4），后一条还可以从 6 走到 4。即使当前位置相同，下一步能走到哪里也取决于此前经过的地点。")
par("因此采用深度优先搜索与回溯。程序沿邻接表逐个尝试当前路线尚未经过的邻点，每次只延伸一条路径。一个分支搜索完毕后，退回上一个岔路口，恢复当时的访问状态，再试下一条路。这样，同一地点可以出现在不同路线中。")
pic("bflow", "图 3　游览路线的深度优先搜索与回溯", 15.6)
par("由于道路可以双向通行，一条合法路线反向走也成立。约定起点门的编号小于终点门，就能为每条路线保留唯一的方向。四座门编号为 0～3，因此只需从 0、1、2 号门出发。")
par("到达校门时，先判断当前路线是否已经满足要求，再决定是否继续。若剩余校门的编号都小于起点，继续走也找不到符合约定的新终点，此时即可剪枝。")
par("以图 9 的路线 45 为例，从西门（2）走到南门（1）时只经过两个景点，仍可继续走向东门（3）。到达东门时恰好走遍九个景点。此时已没有编号更大的校门，若先剪枝再记录，就会漏掉这条路线。")

section("（3）B2 两次游览路线的配对", True)
par("第一趟走法不同，留给第二趟的地点却可能完全相同。若每确定一条第一趟路线，就从头搜索第二趟，程序会重复搜索同一组地点。为此，先找出每一趟能走通的路线，再检查哪些路线可以组成完整方案。")
par("两趟游览需要四个不同的端点，恰好用完四座校门。若途中再经过一座校门，另一趟就凑不齐两个端点。因此，程序在搜索单次游览路线时，同时保存连接两座校门且中途未经过其他校门的路径，作为配对候选。")
par("每组方案恰有一趟经过北门。按是否经过北门将候选分成两组，固定含北门的一趟在前，既能重复利用已找到的路径，又能避免交换两趟次序造成的重复计数。")
pic("campus", "图 4　校园道路及两次游览路线（粗实线为第一趟，虚线为第二趟）", 15.6)
par("按图 4 的实线从北门走到西门，途中经过体育场、三食堂、计算机学科楼和图书馆。剩下南门、东门和五个景点。图中的虚线恰好将这七个地点连成另一条路线。")
par("配对时，同一条路线要与许多候选逐一比较。校园图只有 13 个顶点，每个地点只有经过和未经过两种状态，因此可用一个整数的低 13 位保存访问情况。第 i 位为 1 表示经过顶点 i，为 0 表示尚未经过。")
par("以图 4 中的两条路线为例，第一趟经过的顶点为 0、4、6、5、9、2，第二趟经过的顶点为 1、12、11、8、10、7、3。按照顶点编号从 12 到 0 的顺序排列，得到以下掩码。", new=True)
mono("第一趟掩码     0001001110101     629", 11, 18)
mono("第二趟掩码     1110110001010    7562", 11, 18)
mono("全部顶点掩码   1111111111111    8191", 11, 18)
par("每个地点都要恰好经过一次。全集掩码 ALL 的低 13 位全为 1，与第一趟的掩码按位异或后，已去过的地点对应的位变为 0，其余位变为 1。结果就是第二趟应覆盖的地点集合。")
mono("unsigned missing = ALL ^ a.mask;", 11, 18)
par("本例中，8191 与 629 按位异或得到 7562，正好等于第二趟的掩码。两趟没有重叠，也没有遗漏。")
par("对于每条含北门的路线，程序在外层循环中只计算一次 missing，内层循环将它逐一与另外一组 232 条路线的 b.mask 比较。因此，217 条含北门的路线只需做 217 次异或，就能完成 50344 次配对判断。")
par("设两组候选分别有 M、N 条，校园图有 V 个顶点。布尔数组法为每对候选复制第一趟的 V 个访问标记，再沿第二趟路线逐点检查。遇到重复地点就停止，否则还要检查是否遗漏地点。全部判断的时间上界为 O(MNV)。")
par("本题用一个整数就能存下 13 位掩码。检查一对候选只需一次整数比较，检查全部候选对共需 O(MN) 时间。两种方法检查的候选对数相同，位掩码减少了每次判断的工作量。为检验这一点，第五章固定候选及其顺序，单独测量配对耗时。")

section("2 主要数据结构", True)
section("（1）A2 成绩与考号")
par("若堆中只存成绩，输出时就无法还原考号。因此把成绩和考号合成一个排名键 Key，键值越大，名次越靠前。")
par("成绩乘以 100 后四舍五入，得到 0～10000 的整数，考号范围为 1～10000。两者各用 16 位就足够。32 位无符号整数的高 16 位保存成绩，低 16 位保存 65535 减去考号。")
pic("ranking", "图 5　成绩和考号在排名键中的位置（各段用十进制表示）", 15.8)
par("图 5 中两人的成绩均为 79.27 分，高位同为 7927。低位分别为 65520 和 65517，可以还原两人的考号。成绩每高 0.01 分，高位对键值的贡献就增加 65536，超过低位可能产生的最大差值。")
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
par("图 10 的方案 2 和 9 中，第一趟分别为 0-4-5-6-3 和 0-5-4-6-3。两条路线的掩码都是 121，却交换了体育场和计算机学科楼的先后次序。若每个掩码只存一条路径，就会少报一组方案。因此用 mask 判断能否配对，用 nodes 还原实际走法。")
section("（5）B2 搜索结果 Result")
par("singles 保存单次游览路线。northPaths 和 otherPaths 分别保存含北门和不含北门的候选。配对成功后，用 TourPair 的 first、second 保存这两条路线，再将整组方案加入 pairs。comparisons 统计候选配对次数。")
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
par("左移 16 位给考号留出位置。低位写入 65535−id，取出时再做一次减法即可还原。")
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
section("1 A2 物理竞赛录取及十亿取千")
section("（1）基本题　从一万名考生中录取十人")
pic("rank", "图 6　录取名单及筛选结果", 9.2)
par("06668 以 99.79 分排在首位，04524 以 95.18 分排在第十位。本轮录取线为 95.18 分，十人的考号和分数均与全量排序结果一致。")
section("（2）扩展题　从十亿个整数中选出最大的千项")
pic("billion", "图 7　十亿取千的前三项、末三项与降序检查", 10.3)
par("第 998、999 项都是 1073740820，重复值各占一个名次。第 1000 项为 1073740819。测试程序另行核对了全部 1000 项，结果与基准一致。")


section("（3）全量排序与小根堆的运行时间", True)
par("为区分输入规模 N 和保留名额 K 的影响，第一组固定 K=10，观察数据增多时的扫描和替换开销。第二组固定 N=100 万，观察名额增加时维护和整理候选的代价。")
par("两种方法按相同顺序处理同一批随机整数。全量排序将 N 项降序排列，小根堆筛选并整理前 K 项。每组测 10 轮，奇数轮先排序，偶数轮先用堆。生成、复制、预分配和打印均不计时。每轮计时后逐项核对前 K 项。")
pic("speedup", "图 8　固定录取名额和固定输入规模时的耗时比", 16.4)
cap("表 2　两种方法的耗时与堆顶替换次数（时间单位为微秒）")
tab(
    ["固定", "N / 万", "K", "排序均值", "堆均值", "堆中位数", "替换次数"],
    [["K" if v[0] == "fixed_k" else "N", v[1] // 10000, v[2],
      f"{v[3]:.2f}", f"{v[5]:.2f}", f"{v[6]:.2f}", v[8]] for v in a],
    [1.45, 1.8, 1.9, 3.05, 2.85, 2.8, 2.35], 10.5, 18,
)
note("上下两组独立计时，N=100 万、K=10 的共同参数保留了两次观测。")
par(f"固定 K=10，输入从 1 万项增至 1000 万项，堆顶替换仅从 {a[0][8]} 次增至 {a[3][8]} 次。每项都要读取，但堆满后绝大多数输入只需与堆顶比较一次。10 万项这组中，个别轮次耗时偏长，堆的平均用时为 {a[1][5]:.2f} 微秒，中位数为 {a[1][6]:.2f} 微秒。")
par(f"固定 N=100 万，K 从 10 增至 10000，替换次数由 {a[4][8]} 增至 {a[7][8]}，最后还要整理更多候选。全量排序与小根堆的平均耗时比由 {a[4][7]:.2f} 降至 {a[7][7]:.2f}。在这批数据上，保留比例越小，堆的优势越明显。十亿取千只测了堆筛选。")

section("2 B2 游览校园", True)
section("（1）基本题　单次游览")
par("先列出 13 个地点的编号和名称，再列出 45 条路线。相邻编号用短横线连接，每条路线只列一个方向。")
pic("single", "图 9　单次游览的全部 45 条路线，按行从左向右编号", 16.6, 16.6)
par("路线 6 对应题目示例。0-4-5-6-7-9-10-8-11-12-1 从北门（0）出发，走遍九个景点后到达南门（1）。")
par("路线 45 第四站到南门时还差七个景点，走到东门才能完成游览。45 条路线中有 38 条中途经过其他校门，第一次遇到校门就停止会漏解。")

section("（2）扩展题　两次游览", True)
pic("pairs", "图 10　全部 10 组方案，加号两侧分别为第一趟和第二趟", 11.7, 11.0)
par("方案 6 从北门到西门走过四个景点，从南门到东门走过其余五个，0～12 各出现一次。方案 2 和 9 交换了 4 和 5 的顺序，仍是两种走法。")
section("（3）布尔数组与位掩码的配对时间")
par("固定两组候选及顺序，每轮检查 217 × 232 = 50344 对。两种方法交替测 10 批，每批 100 轮，均得到相同的 10 组方案。计时含方案读写，不含搜索、打印和核验。")
pic("pairtimes", "图 11　每批总耗时除以 100 得到的单轮配对时间（微秒）", 12.8)
par(f"布尔数组逐点检查，位掩码每对只做一次整数比较。平均每轮分别耗时 {batch[0]:.3f} 和 {batch[2]:.3f} 微秒，中位数为 {batch[1]:.3f} 和 {batch[3]:.3f} 微秒。两者平均耗时比为 {batch[4]:.2f}，位掩码使配对平均耗时降低了 {100 * (1 - batch[2] / batch[0]):.2f}%。")

h("六、课题完成过程中遇到的问题及解决方法", True)
par("问题 1　怎样验证流式筛选得到的十人名单和名次都正确？")
par("解决方法　按相同种子重新生成一万份成绩，独立排序后与程序输出逐名比较。十亿取千则与已核验的一千项基准逐项对照。")
par("问题 2　原程序列出 90 条单次路线，现程序只列出 45 条。仅凭数量减半，无法确定是否漏掉了某条路线。")
par("解决方法　将 45 条路线分别按正向和反向展开，再与原记录逐条核对。两次游览的每组方案按四种方向组合展开，统一把含北门的一趟放在前面。展开后的 90 条路线、40 组方案均与原记录相符。")
par("问题 3　两条路线的掩码相同，若每个掩码只保存一条路线，就会遗漏一部分走法。")
par("解决方法　每条路线分别保存顶点序列与掩码。为检查这一点，另建一张测试图，使下面两条从北门出发的路线都能与同一条南门路线配对。")
mono("北门路线一    0 → 4 → 5 → 6 → 2       掩码 117\n北门路线二    0 → 5 → 4 → 6 → 2       掩码 117\n共同的第二趟  1 → 12 → 11 → 10 → 9 → 7 → 8 → 3")
par("顶点 4 和 5 的次序不同，两条路线的掩码均为 117。两组方案均被保留。")
par("问题 4　菜单只运行一次，显示的配对时间与分批实验的平均值不同。")
par(f"解决方法　图 10 中的 {menu[4]:.2f} 微秒来自一次配对。图 11 的每个点则取预热后连续 100 轮的平均时间，还包含读取方案的时间。单次观测的波动较大，比较两种方法时使用同批记录。")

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
section("1. 应用场景界定").runs[0].bold = True
par("本次课程设计中，我使用 Codex辅助制作对比图、流程图等、编写 UI 界面代码、理解算法原理及数学证明，同时协助程序调试、边界测试和报告检查。例如，利用 AI 完善小根堆动态演示和校园路线可视化功能，使算法运行过程更加直观。")
section("2. 交互与提示词策略").runs[0].bold = True
par("我采用多轮提问的方式，结合任务书、已有代码和具体约束，让 AI 充当算法助教。例如，在学习 Top-K 问题时，先询问小根堆的维护过程，再追问其正确性证明、时间复杂度以及不同数据规模下的表现，逐步加深理解。")
section("3. 验证与人工修正").runs[0].bold = True
par("我通过实际运行、对照实验和手工推演检查 AI 提出的建议。例如，利用全量排序验证小根堆的筛选结果，并进一步分析建堆、比较和调整三个阶段的复杂度。同时反复核对报告中的实验数据、图表和算法描述，及时修正不严谨的表述。")
section("4. 局限性分析").runs[0].bold = True
par("AI 有时容易忽略题目的特殊约束，也可能给出过于复杂的实现。例如，B2 中两条路线即使经过相同的地点，也可能因访问顺序不同而成为不同方案。因此，我需要结合题意检查算法逻辑，主动精简代码，确保实现符合课程要求。")
section("5. 学习与反思").runs[0].bold = True
par("AI 节省了我查阅接口文档、编写界面和检查文档的时间，让我能够投入更多精力研究算法原理、推导复杂度和设计实验。在此过程中，我逐渐养成了主动提问、独立思考、反复验证和及时总结的习惯，也更加注重代码的可读性与报告的严谨性。")

h("八、总结", True)
par("本次课程设计完成了 A2 物理竞赛录取和 B2 游览校园的基本题与扩展题。从需求分析、算法设计、程序实现到实验验证及可视化展示，我对如何利用数据结构解决实际问题有了更加深入的认识。")
par("在 A2 中，我从全量排序出发，结合题目只需要前 K 项的特点，采用小根堆进行动态筛选。在十亿取千的问题中，仅需使用 4000 字节存储候选元素。通过改变数据规模和录取数量进行对照实验，我进一步理解了时间复杂度、空间复杂度以及实际运行效率之间的关系。")
par("在 B2 中，我运用邻接表、深度优先搜索、回溯和剪枝完成路线枚举，并利用位掩码优化两次游览的配对过程。最终得到 45 条单次游览路线和 10 组两次游览方案。实验中，位掩码的配对效率约为布尔数组的 4.06 倍。这让我体会到，合理的数据表示方式同样能够带来显著的性能提升。")
par("本次实践中，我还尝试通过交互式界面展示算法的执行过程，将抽象的数据结构和搜索过程直观地呈现出来。在不断完善演示效果的过程中，我也重新审视了许多容易忽略的算法细节。")
par("我认为此次课程设计最大的收获，是逐渐养成了从问题本身出发，主动思考、推导原理、设计实验、验证结论并持续改进的习惯。借助 AI 工具提高开发效率后，我能够投入更多时间钻研算法细节、完善测试和反复修改报告。这也让我更加认识到，优秀的程序需要兼顾正确性、运行效率、可读性以及实际使用体验。")

h("参考文献")
for i, s in enumerate(
    [
        "南京邮电大学计算机科学与技术系．算法与数据结构设计任务书 [Z]．课程材料《4-任务书.docx》，A2、B2 及校园道路原图。",
        "Sedgewick R, Wayne K. Algorithms, 4th Edition: 2.4 Priority Queues [EB/OL]. [2026-12-16]. https://algs4.cs.princeton.edu/24pq/",
        "Sedgewick R, Wayne K. TopM.java [EB/OL]. [2026-12-16]. https://algs4.cs.princeton.edu/24pq/TopM.java.html",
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
