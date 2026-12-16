# A2 竞赛录取与 B2 游览校园

[实验报告](report/02-实验报告.docx) · [离线演示](report/03-演示.html) · [验收讲解](report/04-导读与验收讲解.pdf) · [实测记录](report/实验记录) · [重构指导](materials/重构指导.md)

下载后双击 HTML 即可离线演示。要检查十亿项的实际运行，请在控制台选择菜单 2。网页只回放计算结果。

## 文件位置

| 目录 | 用途 |
| --- | --- |
| [code](code) | C++17 正式源码、Windows 构建脚本和两套独立测试 |
| [report](report) | 最新报告、演示、讲解稿及实验数据。浅底截图见 [报告截图](report/实验记录/报告截图)，原始终端画面见 [终端截图](report/实验记录/终端截图) |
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

菜单依次为 1 万人选十、2 十亿取千、3 单次游览、4 两次游览、5 邻接表和 0 退出。独立测试的直接编译命令见 [实验环境](report/实验记录/实验环境.txt)。实际验证环境为 Windows 11 中文版、GCC 15.2.0。Windows 10 尚未实机验证。

## 继续修改报告

[report.py](tools/report.py) 包含正文、图表引用、版式和附录逻辑。[draw.py](tools/draw.py) 绘制流程图、地图与数据图。[guide.py](tools/guide.py) 生成讲解 PDF。人员字段取自旧报告，封面和评分页取自学校模板。改动源文件后，请同步核对报告中的函数行号及附录分段。

使用 Windows、Python 3.12、uv 和系统中文字体。完整渲染校验需要桌面版 Microsoft Word。所有新产物都在本机 build 目录，脚本不会更新已提交的报告或实验数据。

```bat
uv sync
uv run python -X utf8 tools\rebuild.py --word
```

不使用 Word 时可省略 `--word`，此时仅生成 DOCX 和讲解 PDF。带参数时还将导出报告 PDF、逐页 PNG，校验评分页、模板、附录和统计表。确认后把 build 下的 02 和 04 文件复制到 report。

## 核验与复测

以下命令均从本项目目录执行。报告表格取自已保存的正式实验数据。重新采集的计时因机器负载而有变化，保存在 build/benchmark。

```bat
uv run python -X utf8 tools\integration.py
uv run python -X utf8 tools\bench.py --run
uv run python -X utf8 tools\calc.py
uv run python -X utf8 tools\cross.py
uv run python -X utf8 tools\check_html.py
```

集成测试会编译正式程序并在临时副本测试失败通道。bench 不带参数时仅复算正式 CSV。calc 重放最后几次堆顶替换，统计路线中途经过的门及封路影响。cross 需要 Node.js，比较网页和正式输出。check_html 使用已安装的 Edge，逐条验证原图与封路交互。

如需用正式算法复核第 69 次替换和封路后的全部路线，可在完成上述步骤后执行以下命令。

```bat
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -Icode tools\probe.cpp code\top.cpp code\campus.cpp -o build\probe.exe
.\build\probe.exe
```

### 重新采集报告截图

先编译正式程序，安装 Node.js 和 Edge。采集脚本通过 Windows ConPTY 运行程序，用 xterm.js 显示真实输出，只截取对应的完整行。

```bat
npm ci --prefix tools\terminal --ignore-scripts
uv run python -X utf8 tools\capture.py
```

检查 build/报告截图 后，将选定的 PNG 同名替换到 report/实验记录/报告截图，再次重建报告。不要用网页静态数据代替控制台运行。
