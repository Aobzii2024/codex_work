import math
import json
import os
from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from reportlab.lib.colors import HexColor as col
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

fonts = Path(os.environ["WINDIR"]) / "Fonts"
here = Path(__file__).resolve().parents[1] / "build"
stats = json.loads((here / "stats.json").read_text("utf8"))
here = here / "figures"
pdfmetrics.registerFont(TTFont("hei", str(fonts / "simhei.ttf")))
pdfmetrics.registerFont(TTFont("kai", str(fonts / "simkai.ttf")))
pdfmetrics.registerFont(TTFont("bold", str(fonts / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("regular", str(fonts / "arial.ttf")))
ink = "#18364F"
blue = "#1B5B9A"
teal = "#007969"
orange = "#AA5115"
fine = "#8D9DAA"
pale = "#EDF4FA"


def begin(w, h):
    global c, H, buf
    H = h
    buf = BytesIO()
    c = Canvas(buf, pagesize=(w, h))


def done(name):
    c.showPage()
    c.save()
    pdf = fitz.open(stream=buf.getvalue(), filetype="pdf")
    pdf[0].get_pixmap(matrix=fitz.Matrix(2.5, 2.5), alpha=False).save(
        str(here / (name + ".png"))
    )
    pdf.close()


def txt(x, y, s, sz=19, color=ink, font="hei", align="center"):
    c.setFillColor(col(color))
    c.setFont(font, sz)
    {"center": c.drawCentredString, "left": c.drawString, "right": c.drawRightString}[
        align
    ](x, H - y - sz * 0.34, s)


def chart():
    begin(880, 325)
    limit = math.ceil(max(row[7] for row in stats["a"]) / 10) * 10
    for j, title in enumerate(["固定 K = 10，改变输入量", "固定 N = 100 万，改变名额"]):
        x0 = 18 + 439 * j
        txt(x0, 23, title, 21, ink, "hei", "left")
        for k in range(4):
            a = stats["a"][4 * j + k]
            y = 78 + k * 53
            label = f"{a[1] // 10000} 万" if j == 0 else f"{a[2]:,}"
            txt(x0 + 76, y, label, 17, ink, "hei", "right")
            length = 238 * a[7] / limit
            c.setFillColor(col("#E5EDF3"))
            c.rect(x0 + 92, H - y - 8, 238, 16, fill=1, stroke=0)
            c.setFillColor(col(blue if j == 0 else teal))
            c.rect(x0 + 92, H - y - 8, length, 16, fill=1, stroke=0)
            txt(x0 + 400, y, f"{a[7]:.2f}x", 17, ink, "bold", "right")
    txt(
        440,
        298,
        f"同一刻度  0 至 {limit} 倍     /     每组 10 轮     /     加速比 = 排序耗时均值 ÷ 堆耗时均值",
        17,
        ink,
    )
    done("speedup")


chart()

from PIL import Image
from reportlab.lib.pagesizes import A4

root = here.parents[1]
ev = root / "report" / "实验记录"
W, H = A4
L = 43
R = W - L
tw = R - L
c = Canvas(
    str(root / "build" / "04-导读与验收讲解.pdf"), pagesize=A4, pageCompression=1
)
c.setTitle("A2 Top-N 问题与 B2 游览校园｜导读与验收讲解")
c.setAuthor("算法与数据结构设计")
num = 0
muted = "#435D70"
sea = "#006D62"
navy = "#142F46"


def rect(x, y, w, h, color):
    c.setFillColor(col(color))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def t(x, y, s, sz=12, color=ink, f="hei", how="left"):
    width = pdfmetrics.stringWidth(s, f, sz)
    end = x + width if how == "left" else x + width / 2 if how == "center" else x
    assert end < R + 2, (num, s, end)
    c.setFont(f, sz)
    c.setFillColor(col(color))
    getattr(
        c,
        {
            "left": "drawString",
            "center": "drawCentredString",
            "right": "drawRightString",
        }[how],
    )(x, H - y, s)


def page(cat, title, desc):
    global num
    if num:
        c.showPage()
    num += 1
    rect(0, 0, W, 6, sea)
    t(L, 38, "算法与数据结构设计     /     导读与验收讲解", 10, muted)
    t(R, 38, cat, 11, sea, "hei", "right")
    t(L, 86, title, 25, navy)
    t(L, 114, desc, 12, muted)
    rect(L, 793, tw, 0.7, "#A2BAC2")
    t(L, 814, "A2  Top-N 问题     /     B2  游览校园", 10, muted)
    t(R, 814, f"{num:02}   /   09", 10, sea, "bold", "right")
    c.bookmarkPage("p" + str(num))
    c.addOutlineEntry(title, "p" + str(num))


def lines(y, ss, sz=12.3, lh=21, x=L):
    for i, s in enumerate(ss):
        t(x, y + lh * i, s, sz, muted)


def head(y, s):
    t(L, y, s, 15, sea)


def pic(y, name, maxh, w=tw):
    path = (ev / "报告截图" if name == "billion" else here) / (name + ".png")
    a, b = Image.open(path).size
    w = min(w, maxh * a / b)
    h = b * w / a
    c.drawImage(str(path), (W - w) / 2, H - y - h, width=w, height=h)


def code(y, ss, sz=11.5):
    rect(L, y, tw, len(ss) * 17 + 21, navy)
    for i, s in enumerate(ss):
        t(L + 13, y + 21 + i * 17, s, sz, "#F7FBFF")


def table(y, rows, widths, lh=31, sz=11.6):
    for i, row in enumerate(rows):
        yy = y + i * lh
        rect(L, yy, tw, lh, navy if not i else "#EEF4F6" if i % 2 else "#FAFBFC")
        x = L
        for s, w in zip(row, widths):
            assert pdfmetrics.stringWidth(s, "hei", sz) <= w - 9, (num, s, w)
            t(x + 8, yy + lh / 2 + sz * 0.35, s, sz, "#FFFFFF" if not i else ink)
            x += w


def cue(s):
    rect(L, 729, tw, 43, "#E4F4EF")
    rect(L, 729, 3, 43, sea)
    t(L + 13, 755, s, 11.5, sea)


page(
    "现场流程",
    "先运行程序，再对照演示页",
    "从编译开始，依次展示两项录取任务、两种校园游览和原图邻接表。",
)
head(159, "准备环境")
lines(
    188,
    [
        "在 Windows 命令提示符中进入 exp_week 下的 code 目录。确认 g++ 已在 PATH 中，",
        "运行下列命令。编译成功后，终端会显示一次身份信息和六个菜单选项。",
    ],
)
code(229, ["g++ --version", r".\build.bat", r".\exp.exe"])
head(339, "按顺序输入菜单号，每次按回车")
table(
    360,
    [
        ["输入", "现场操作", "需要说明的结果"],
        ["1", "万人选十", "第 10 名为 04524，95.18 分，替换 67 次。"],
        ["2", "十亿取千", "等待计算完成，检查末行及 1000 项降序结果。"],
        ["3", "单次游览", "路线 6 是任务书示例，路线 45 第四站是南门。"],
        ["4", "两次游览", "方案 6 的两条路径互补，四座门各用一次。"],
        ["5", "邻接表", "13 个顶点，23 条无向边，度数和 46。"],
        ["0", "退出", "正常退出，返回状态 0。"],
    ],
    [54, 113, 342],
    32,
)
head(622, "演示材料怎么用")
lines(
    650,
    [
        "打开 report 中的 03-演示.html，可离线查看堆变化、千项回放与路线。",
        "演示页封路后先恢复原图，再与控制台对照。报告第五章和实验记录可核对数字。",
        "实测为 Windows 11、GCC 15.2.0。目标 Windows 10 尚未实机验证。",
    ],
)
cue("开场说明    A2 只保存仍有机会入选的键，B2 同时保留路线顺序和顶点集合。")
page(
    "菜单 1    /    A2 基本题",
    "为什么最小的入选键放在堆顶",
    "堆满后，每来一个新键，先与当前录取下界比较。",
)
head(152, "先看同分的两名考生")
lines(
    178,
    [
        "种子 42，正态参数 60 和 12。超出 0 到 100 分重抽，保留两位小数。",
        "读到第 18 人时，00015 和 00018 都是 79.27 分。小考号的低 16 位更大。",
    ],
)
code(215, ["cents = normalScore(state)", "key   = (cents << 16) | (65535 - id)"])
head(307, "手算一次筛选     K = 3")
table(
    328,
    [
        ["读入", "候选数组", "这一步发生了什么"],
        ["7、4、6", "[4, 7, 6]", "刚好收满，从最后一个非叶节点开始建堆。"],
        ["8", "[6, 7, 8]", "8 大于 4。把较小孩子 6 上移，再填入 8。"],
        ["6", "[6, 7, 8]", "与堆顶相等，保留原有候选。"],
        ["结束", "[8, 7, 6]", "逐个把最小键放到末尾，原地得到降序。"],
    ],
    [80, 111, 318],
    33,
)
head(534, "为什么跳过一项不会漏掉答案")
lines(
    562,
    [
        "新键若不大于堆顶，已经有 K 项不小于它。之后的下界只会维持或升高。",
        "首次建堆 O(K)，有 R 次替换时，总时间为 O(N + R log K + K log K)。",
        "空流返回空结果。N 小于 K 时按实际长度补建堆。K 为 1 时始终保留最大项。",
    ],
)
head(651, "第 5 名为什么最后入选")
lines(
    679,
    [
        "08165 得 96.34 分，第 67 次替换时挤出 02935。04524 上移到堆顶。",
        "后 1835 人都未超过新门槛。图 8 可核对四个槽位，代码见 top.cpp 的 sink。",
    ],
)
cue("核对结果    只输出十名。成绩降序，同分按考号升序；第 10 名为 04524。")
page(
    "菜单 2    /    A2 扩展题",
    "如何证明十亿项确实算过",
    "先让程序完整执行，等终端输出结束后再打开分页回放。",
)
pic(144, "billion", 225)
lines(388, ["左侧是每行起始名次。图中省去中间 980 项，原文见《截图完整输出.txt》。"])
head(441, "抓住三个检查点")
lines(
    470,
    [
        "1.  菜单 2 从种子 42 开始，先高后低调用两次 next15，合成一个 30 位样本。",
        "2.  处理 1000000000 项，替换 13791 次。保留 1000 项，每行五个，末行从 996 开始。",
        "3.  最大值 1073741823，第 1000 大为 1073740819。第 4、5 项都是 1073741820。",
    ],
    11.9,
)
head(564, "4000 B 是怎样算出来的")
lines(
    591,
    [
        "每个键占 4 B，1000 个候选键占 4000 B。全量保存则需 4000000000 B。",
        "这里比较的是元素空间，实际进程还有容器和运行库开销。十亿项未做全量排序。",
    ],
)
head(656, "现场追问    网页是否又算了一遍？")
lines(
    682,
    [
        "网页只回放正式菜单 2 得到的完整千项。原始运行见《新版完整输出.txt》。",
        "测试程序逐项比较完整的 1000 个位置，重复值也各自占一个名次。",
    ],
)
cue(f"计时范围    图中用时约 {stats['menu'][1]/1e6:.3f} 秒，含生成、筛选和整理，打印前结束计时。")
page(
    "菜单 3    /    B2 基本题",
    "到达一座门，为什么还要继续走",
    "路线 45 第四站已到南门，仍有七个景点未到。遇门即停会漏掉这条解。",
)
pic(132, "bflow", 274)
head(444, "沿着任务书示例走一遍")
code(463, ["0 - 4 - 5 - 6 - 7 - 9 - 10 - 8 - 11 - 12 - 1"])
lines(
    532,
    [
        "点“任务书单次示例”，对照原图路线 6。北门到南门，九个景点各到一次。",
        "只从 0、1、2 出发，终点门编号须大于起点。45 条路线分别反向后共 90 种走法。",
    ],
)
head(596, "先记录，再检查编号更大的门")
code(613, ["if (((DOORS & ~mask) >> (start + 1)) == 0u) return;"])
lines(
    680,
    [
        "未访门中没有编号更大的门时，当前终点仍须先记录，随后才能返回。",
        "mask 按值传递；路径按引用共享，每次递归返回后弹出刚进入的顶点。",
    ],
)
cue("源码定位    campus.cpp 第 34 行 dfs，第 69 行 search。原图 DFS 调用 4744 次。")
page(
    "菜单 4    /    B2 扩展题",
    "两趟合起来，恰好覆盖十三个顶点",
    "打开“任务书两次示例”，看原图方案 6。先看北门至西门，再看南门至东门。",
)
pic(132, "campus", 278)
head(447, "为什么含北门的路线要单独分组")
lines(
    472,
    [
        "两趟共需四个互异的门端点，恰好用完四座门。途中没有多余的门可用。",
        "先取含北门的一趟，再取另一趟，交换先后不另计。每趟仍然可以独立反向。",
    ],
)
code(
    516, ["ALL = 8191             a.mask = 629", "ALL ^ a.mask = 7562    b.mask = 7562"]
)
head(607, "互补值同时解决重叠与遗漏")
lines(
    635,
    [
        "在 13 位全集内，第一趟经过的位必须为 0，缺少的位必须为 1。第二趟正好满足。",
        "217 × 232 = 50344 次判断，得到 10 组方案，每组各有 4 种方向，共 40 种走法。",
        "双循环判断为 O(MN)，另计搜索和复制结果的成本。",
    ],
)
cue("源码定位    campus.cpp 第 83 行 matchPairs。相同掩码可以代表不同顺序，不能合并。")
page(
    "菜单 5    /    B2 验证",
    "用一条封路检验路线是否真的重算",
    "先在控制台核对原图，再在演示页改变道路。原始程序始终使用任务书给出的图。",
)
head(158, "从邻接表核实原图")
lines(
    184,
    [
        "0 北门、1 南门、2 西门、3 东门。4 至 12 为九个景点。每条边双向登记。",
        "例如体育场 4 与北门 0、计算机学科楼 5、三食堂 6 相邻，度为 3。",
    ],
)
head(248, "把体育场和三食堂之间的道路关闭")
lines(
    276,
    [
        "在单次或两次游览的道路下拉框选择 4–6。检查两页是否同步变化。",
        "点击“恢复原图”后应重新得到 45 条单次路线和 10 组两次方案。",
    ],
)
table(
    322,
    [
        ["图与来源", "单次", "两次", "两组候选", "判断次数"],
        ["任务书原图", "45", "10", "217 × 232", "50344"],
        ["演示页关闭 4–6", "10", "4", "124 × 168", "20832"],
        ["独立测试孤立 12", "0", "0", "178 × 177", "31506"],
    ],
    [159, 63, 63, 119, 105],
    34,
)
head(501, "为什么无解图还会做三万多次比较")
lines(
    528,
    [
        "独立测试同时去掉 11–12、12–1。办公楼已不可达，其他门之间仍有简单路线，",
        "因此能生成候选，但任何组合都不能覆盖办公楼。网页每次仅关闭一条路。",
    ],
)
head(600, "再检查同掩码的两条不同路径")
lines(
    628,
    [
        "测试图中的 0–4–5–6–2 与 0–5–4–6–2 掩码都是 117。二者各自与同一条",
        "1–12–11–10–9–7–8–3 配对，得到两组方案。若按掩码去重，将只剩一组。",
        "独立参考 DFS 用普通访问数组，逐条核对路线、候选和配对集合。",
    ],
)
cue(
    "核查位置    图 4 为校园原图，表 5 列出变图结果。测试见 tests 下的 test_b2.cpp。"
)
page(
    "对照实验    /    A2 与 B2",
    "速度差异来自哪一步",
    "同一台 Windows 11 电脑上实测。下图用每组十轮的均值计算加速比。",
)
pic(149, "speedup", 190)
head(376, "A2    同一输入，改变 N 或 K")
lines(
    403,
    [
        "排序组复制未排序输入，再降序排序。堆组用正式 offer 和 finish。轮流先执行，",
        "计时排除生成、复制、打印和验证。每轮对照全部前 K 项，共 160 条原始样本。",
        "固定 K 时，N 扩大 1000 倍，替换数只从 71 增至 141。固定 N 时，K 增至 10000，",
        "替换数升至 46363。两个系列的共同参数点分别采集，不能把计时波动当成规律。",
    ],
    12,
)
head(523, "B2    固定候选，只改变集合判断")
table(
    543,
    [
        ["方法", "均值 / 微秒", "中位数 / 微秒", "每轮比较", "合法组合"],
        ["普通数组", f"{stats['b'][0]:.3f}", f"{stats['b'][1]:.3f}", "50344", "10"],
        ["位掩码", f"{stats['b'][2]:.3f}", f"{stats['b'][3]:.3f}", "50344", "10"],
    ],
    [98, 110, 120, 98, 83],
    29,
)
lines(
    659,
    [
        "10 批，每批 100 轮，批次交替顺序。计入写入方案与相同的结果消费，排除 DFS、",
        f"打印和验证。均值之比约 {stats['b'][4]:.2f} 倍，适用于本图的配对阶段。",
    ],
    12,
)
cue(
    "复算方法    原始记录在 A2实验数据.csv 和 B2实验数据.csv，后者先将每批总时间除以 100。"
)
page(
    "复现    /    代码索引",
    "从菜单找到源码与独立测试",
    "正式程序和两个测试分别构建。所有命令都在 code 目录的 cmd.exe 中执行。",
)
pic(142, "modules", 151)
head(334, "独立复跑算法与分布对照")
code(
    354,
    [
        r'set "FLAGS=-std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -I."',
        r"g++ %FLAGS% tests\test_a2.cpp top.cpp -o test_a2.exe",
        r"g++ %FLAGS% tests\test_b2.cpp campus.cpp -o test_b2.exe",
        r".\test_a2.exe > a2.csv 2> a2.log",
        r".\test_a2.exe --scores > scores.csv",
        r".\test_b2.exe > b2.csv 2> b2.log",
    ],
    10.9,
)
lines(
    492,
    [
        "每次运行后可立即执行 echo %errorlevel% 检查退出码。成功为 0，失败为非零。",
        "原始计时写入 CSV，正确性结果写入日志。A2 测试包含十亿项完整回归。",
    ],
)
head(557, "用相同输入复跑正式菜单")
code(576, [r".\build.bat", r".\exp.exe < ..\report\实验记录\标准输入.txt > rerun.txt"])
lines(
    663,
    [
        "按名次比较数值，再比较规范方向的完整节点序列。计时字段允许不同。",
        "第四章按题目解释关键代码，标有文件名和行号。完整源码见 code 目录。",
    ],
)
cue(
    "复测    在 exp_week 运行 python tools/bench.py --run，结果在 build/benchmark。"
)
page(
    "答辩    /    常见追问",
    "用具体反例说明程序为什么正确",
    "回答时先给结论，再指出程序中可验证的例子。",
)
qa = [
    (
        "为什么不把所有分数排好再取前十？",
        "任务只要求录取名单。收满后，不超过堆顶的键可以直接跳过。十亿项全量保存",
        "仅元素就需 40 亿字节，流式筛选只需预留 1000 个键。",
    ),
    (
        "堆顶相等时跳过，会丢掉重复值吗？",
        "不会。此时堆中已有 K 个不小于新键的项，用一个相等项替换另一个不改变答案。",
        "实际结果第 4 和第 5 项相同，逐项对照时保留两份。",
    ),
    (
        "改成截断正态以后，堆筛选也变慢了吗？",
        f"20 轮中位数，原随机与正态的筛选分别为 {stats['dist']['original'][1]:.2f} 和 {stats['dist']['normal'][1]:.2f} 微秒。",
        "主要时间差来自成绩生成。表 4 分开测了生成与编码、筛选与整理。",
    ),
    (
        "从 90 条变成 45 条，怎样排除漏解？",
        "将小编号的门放在前面，方向统一后比较完整路线。再把解反向展开，逐项检查",
        "旧记录是否恰有这两个方向。两次方案还要核对四种方向组合。",
    ),
    (
        "怎样判断程序真的会报告失败？",
        "临时副本中故意破坏测试断言，两套测试都返回 1。另模拟缺少源文件，构建返回 1。",
        "输入 1x 或 1 2 会要求重输，随后输入 5 仍可查看邻接表。正常 EOF 与设备故障分开处理。",
    ),
    (
        f"能否说整套程序快了 {stats['b'][4]:.2f} 倍？",
        f"{stats['b'][4]:.2f} 倍对应 Windows 记录里的配对阶段。普通数组和掩码都要检查 50344 对候选。",
        "计时不含 DFS、打印和校验。即使配对时间下降，整套程序仍要付出搜索成本。",
    ),
]
for i, (q, s1, s2) in enumerate(qa):
    y = 162 + i * 94
    t(L, y, f"{i + 1:02}", 13, sea, "bold")
    t(L + 30, y, q, 14, navy)
    lines(y + 24, [s1, s2], 11.5, 19)
cue(
    "结束前    恢复校园原图，返回程序输入 0。需要追溯结果时打开实验记录和正确性验证记录。"
)
assert num == 9
c.showPage()
c.save()
