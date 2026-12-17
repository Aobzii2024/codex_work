# A2 竞赛录取与 B2 游览校园

[报告 PDF](report/02-实验报告.pdf) · [可编辑报告](report/02-实验报告.docx) · [离线演示](report/03-演示.html) · [验收讲解](report/04-导读与验收讲解.pdf) · [实测记录](report/实验记录) · [重构指导](materials/重构指导.md)

- [解题思路 thinking.html](report/thinking.html) 从三个录取名额讲起，可逐步操作小根堆、沿第 45 条路线过南门、切换两趟方案看覆盖与次序。
- [逐行讲解 code_explain.html](report/code_explain.html) 收录正式源码、两份独立测试及 build.bat，共 11 个文件、1,268 行。可按函数或行号定位，也可搜索源码和讲解。千项基准默认折叠。

下载后保持两份 HTML 在同一目录，双击即可离线阅读和互相跳转。原演示网页中的千项结果是回放。要实际处理十亿项，请运行控制台菜单 2。

## 文件位置

| 目录 | 用途 |
| --- | --- |
| [code](code) | C++17 正式源码、Windows 构建脚本、两套独立测试 |
| [report](report) | 最新报告、演示、讲解稿及实验数据。暗色运行截图见 [报告截图](report/实验记录/报告截图)，原始 Windows 终端画面见 [终端截图](report/实验记录/终端截图) |
| [materials](materials) | [学校初始模板](materials/03-算法与数据结构设计-报告模板.docx)、[任务书](materials/4-任务书.docx)、[校园原图](materials/image5.png)、重构指导及原始验收资料 |
| [materials/原始验收](materials/原始验收) | 旧版报告、HTML、讲解稿和旧版源文件，仅用于回归。原代码包内含 exe，按仓库约定仅提取其全部源码和编译脚本。原包摘要保留在 [原件 SHA-256](report/实验记录/原件SHA256.txt) 中 |
| [tools](tools) | 报告及讲解稿生成源码、制图、终端采集、自动核对及实验脚本 |
| [openspec](openspec/changes/refactor-exp-week-a2-b2) | 变更提案、设计、需求及实施清单 |

## 编译和运行

以下命令使用 Windows 命令提示符，从本项目目录开始。正式程序只需 MinGW-w64 GCC，无需安装 Python 或 Node.js。

```bat
cd code
.\build.bat
.\exp.exe
cd ..
```

菜单依次为 1 万人选十、2 十亿取千、3 单次游览、4 两次游览、5 邻接表和 0 退出。独立测试的直接编译命令见 [实验环境](report/实验记录/实验环境.txt)。正式程序和两套独立测试于 2026 年 12 月 17 日在同一台 Windows 11 中文版电脑上用 MinGW-w64 GCC 15.2.0 编译运行。

## 读图与复核

- 正文保留两张黑白算法流程图、五张表。图 8 解释最后一次替换，图 11 展示固定参数的计时波动，图 14 解释同一组地点为何能走出两种路线。
- 保留两组原实验。A2 对照全量排序和手写小根堆，B2 对照普通访问数组和位掩码。计时引用 [Windows 原始记录](report/实验记录/实验环境.txt)，两组的计时范围见报告第 5 章。
- 五张暗色截图均由 Windows ConPTY 运行正式程序取得。菜单 1 展示完整前十，其他长列表标明节选区间。正文中菜单的耗时取自同一轮[截图完整输出](report/实验记录/截图完整输出.txt)。标准输入回归用于核对结果，单独运行的耗时允许不同。
- 报告使用桌面版 Microsoft Word 渲染。评分页、页码、第四章关键代码和统计表由 tools/check_report.py 核对。

## 继续修改报告

[report.py](tools/report.py) 包含正文、图表引用、版式和源码排版逻辑。[draw.py](tools/draw.py) 绘制流程图、地图与数据图。[guide.py](tools/guide.py) 生成讲解 PDF。人员字段取自旧报告，封面和评分页取自学校模板。改动源文件后，请同步核对报告中的文件行号及第四章摘录范围，更新逐行页内嵌的源码和讲解，运行 tools/check_reading.py 核查。

使用 Windows、Python 3.12、uv 和系统中文字体。完整渲染校验需要桌面版 Microsoft Word。所有新产物都在本机 build 目录，脚本不会更新已提交的报告或实验数据。

```bat
uv sync
uv run python -X utf8 tools\rebuild.py --word
```

不使用 Word 时可省略 `--word`，此时仅生成 DOCX 和讲解 PDF。带参数时还将导出报告 PDF、逐页 PNG，校验评分页、模板、第四章代码节选和统计表。确认后将 build/02-实验报告.docx、build/04-导读与验收讲解.pdf 和 build/final.pdf 复制至 report，最后一项改名为 02-实验报告.pdf。

## 核验与复测

以下命令均从本项目目录执行。报告重建读取已保存的 CSV、截图与截图完整输出。复测数据写入 build/benchmark，耗时随环境变化。

```bat
uv run python -X utf8 tools\integration.py
uv run python -X utf8 tools\bench.py --run
uv run python -X utf8 tools\check_reading.py
uv run python -X utf8 tools\calc.py
uv run python -X utf8 tools\cross.py
uv run python -X utf8 tools\check_html.py
```

集成测试会编译正式程序并在临时副本测试失败通道。bench 不带参数时仅复算正式 CSV。calc 重放最后几次堆顶替换，统计路线中途经过的门及封路影响。cross 需要 Node.js，比较网页和正式输出。check_html 使用已安装的 Edge，逐条验证原图与封路交互。

check_reading 用 Python 标准库逐行比对网页与 code 目录，并按终端记录核对思路页的道路、路线和方案。测试程序不参与正式菜单的构建。

如需用正式算法复核第 67 次替换和封路后的全部路线，可在完成上述步骤后执行以下命令。

```bat
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -Icode tools\probe.cpp code\top.cpp code\campus.cpp -o build\probe.exe
.\build\probe.exe
```

### 万人竞赛的两种成绩生成方法

菜单 1 使用种子 42 和 Box–Muller 变换，截断前参数为 60 和 12。超出 0～100 分则重抽，保留两位小数，同分时按考号升序。十亿取千仍使用原有的 30 位整数。

在 code 下用实验环境中的命令编译独立测试后，执行 `.\test_a2.exe --scores > scores.csv`。原随机取余和截断正态各预热一次，使用种子 42～61 各测 20 轮，交替先后。独立验证每轮的前十名。见报告第五章表 4和[成绩分布对照](report/实验记录/成绩分布对照.csv)。生成与编码、堆筛选与整理分开计时。截图使用正式菜单的流式输入。

### 重新采集报告截图

先编译正式程序，安装 Node.js 和 Edge。采集脚本通过 Windows ConPTY 运行程序，用 xterm.js 显示真实输出，只截取代表性完整行，并标注省略的区间。

```bat
npm ci --prefix tools\terminal --ignore-scripts
uv run python -X utf8 tools\capture.py
```

检查 build/报告截图 后，将五张 PNG 同名替换到 report/实验记录/报告截图，将截图完整输出.txt 复制到 report/实验记录，并在报告中同步更新采集环境与说明，再次重建报告。不要用网页静态数据代替控制台运行。
