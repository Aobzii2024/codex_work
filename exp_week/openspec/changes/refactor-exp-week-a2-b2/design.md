# Design

## Context

依据《4-任务书.docx》、原图 image5.png 和《重构指导.md》第 1 至 10 节。原图文件与任务书内嵌图一致。报告模板中的搜索树是示例题，正式内容使用 A2、B2。现有 01-代码.zip 的 main 目录已有五个源文件、三个头文件和 build.bat，但无独立测试及导出入口。当前已发现 Windows 11 中文版与 MinGW-w64 GCC 15.2.0，尚未进行编译或运行验收。

## Goals / Non-Goals

**Goals**

- 让候选堆与校园搜索可独立调用和验证。保留可复现输入、原图及完整正确结果，同时降低讲解代码的难度。
- 将回归数据、纯算法对比和正式程序端到端计算时间分开记录，保证报告证据可查。

**Non-Goals**

- 不扩展其他题目、外部成绩输入、推荐、路线分类、导出、命令行参数或 GUI。仅交付 Windows 构建方式，不保留 Linux 分支、build.sh，不加 CMake、第三方框架或配置系统。

## Decisions

### 1. 先取得旧版完整输出

保留原验收目录及其代码包和报告。用旧源码在隔离的工作副本重新编译，通过菜单 1、2、3、4、5 捕获完整标准输出。保存旧版输入顺序、编译选项、环境与原始文本。只解析有效记录，计时和排版不参与等价判断。以独立排序和参考 DFS 辅助检查，防止复现旧错误。一般回归数据放在 report/实验记录，旧程序与临时构建物不进入正式源码目录。

### 2. A2 在同一块候选空间中完成筛选和整理

top.h 和 top.cpp 负责键、随机序列与堆。TopK 持有 vector<Key> data、正整数 capacity、初值为零的 int replaced。校验参数后 reserve(K)，以 size() 代替 used，参数用引用。N<0 或 K<=0 拒绝，拟用标准参数异常并在测试中断言。整数下标转换以容量上界为依据，倒序使用有符号下标。

- Key 为 uint32_t，ID_BITS=16，ID_MASK=65535，SEED=42。rankKey 高 16 位为百分之一分的成绩，低 16 位为 65535 减考号，ticket 和 score 逆向解码。模拟成绩按考号 1 至 10000 依次取 next15(state)%10001u。
- next15 按 state×214013+2531011 更新，按 32 位无符号回绕，右移 16 位并与 32767 取位与。next30 先单独取高 15 位再取低 15 位。每次独立运行重置种子，不改变调用顺序，不宣称均匀无偏。
- offer 收满 K 项时由 build 自底向上建堆，耗时 O(K)。堆顶是入选下界，仅更优者替换堆顶，sink 让较小孩子上移后填入新键。与逐层交换相比，空穴法减少赋值。等值不去重，在已满且与堆顶相等时保留已有项即可。
- finish 在 N<K 时先补建堆，再原地降序整理，空集合和单项安全返回。结束后不得继续 offer，复用须重新初始化。streamTop 接收种子、N 和 K，拟返回 TopK 以保留替换统计。正式算法不使用 priority_queue 或全量排序。
- 对 1<=K<=N 和 R 次替换，时间 O(N+R log K+K log K)，最坏 O(N log K+N)，候选空间 O(K)。十亿取千只计元素为 4000 B，全量元素为 4,000,000,000 B。容器开销、实验共享数组及进程总内存分别说明。

### 3. B2 分离搜索和配对

campus.h 和 campus.cpp 管理图与算法，tour.cpp 只组织调用与展示。顶点常量按规格依次为 NORTH、SOUTH、WEST、EAST、STADIUM、CS、THIRD、SECOND、FIRST、LIBRARY、DORM、CLASSROOM、OFFICE。NODES=13，ALL=(1u<<13)-1，DOORS=15，SPOTS=ALL^DOORS。loadGraph 按原图的每条边双向追加，禁止改变边集。

Graph 使用 vector<int> adj[NODES]。Path 记录 vector<int> nodes 和初始为零的 unsigned mask。TourPair 保存 first 和 second 两条路径。Result 持有 singles、northPaths、otherPaths、pairs 四个结果容器、int calls 和 uint64_t comparisons，计数每次清零。删除 Visit、Search、Link、Display、Counts、链表、索引桶、realloc/free、函数指针及 void* 回调。

1. search 依次从 0、1、2 开始 dfs。当前路径按引用 push_back/pop_back，掩码按值传递，跳过已访问邻点。终点为门且编号大于起点时才记录，每条简单路线与其逆序恰有一个满足条件。
2. 覆盖 SPOTS 则记录单次路线。独立检查是否恰含两个门，满足时按是否含北门保存候选，记录时同步保存掩码。到门后允许继续搜索。仅在记录之后执行 `((DOORS & ~mask) >> (start + 1)) == 0` 剪枝，此时再无可用的更大编号终点。保留所有不同节点序列。
3. matchPairs 遍历两组候选。两趟共四个不同门端点，必有且只有一趟含北门。对每个北门候选 a 计算一次 `ALL ^ a.mask`，逐个与另一组 b.mask 比较，每次累加 comparisons。合法全集子集内，互补等价于无交且覆盖全集。相同掩码的不同路径分别配对。
4. showSingles、showPairs、showGraph 直接组织相应调用，printPath 展示节点顺序。按容器大小动态求数，有向总数分别乘 2 和 4，两趟交换不再乘 2。原图回归值仅写入测试。

设两组候选数为 M、N，顶点数为 V。配对判断从普通数组最坏 O(MNV) 降至 O(MN)，限定在 13 位可放入一个机器字的原图。DFS 另计各简单路径前缀的邻边扫描、回溯栈、路径复制和结果存储。旧索引桶渐进复杂度更优，本次双循环便于解释和严格对照。两种比较方法共用双循环，不能据此断言新版比旧版快。

### 4. Windows 构建与展示

main.cpp 只负责 SetConsoleCP(CP_UTF8)、SetConsoleOutputCP(CP_UTF8)、一次身份展示、循环菜单和 switch。windows.h 限于实际需要处。移除 argc/argv、direct、strcmp、campus(mode) 等旧入口。console.h 用 chrono::steady_clock 统一微秒计时。console.cpp 使用 getline 和 istringstream 验证整行，区分 EOF、读取故障和格式错误，统一 C++ 流并恢复填充、宽度及精度。保留等待提示，打印、降序校验和格式化位于计算计时之外。

build.bat 使用 pushd "%~dp0" 定位脚本目录，保存编译退出码后 popd 并传回。按指导书第 6 节使用 g++、-std=c++17、-O2、-Wall、-Wextra、-Wpedantic、-Wconversion、-Wshadow、-Werror、-finput-charset=UTF-8、-fexec-charset=UTF-8、-static，去掉旧 -flto。仅链接 main.cpp、console.cpp、top.cpp、campus.cpp、tour.cpp，生成 exp.exe。测试按第 7.3 节分别以 -I. 链接 top.cpp 或 campus.cpp。

### 5. 对照实验与交付证据

- A2 按规格两系列每组计划 10 次，使用同一预生成未排序输入，复制后用 std::sort 降序取前 K。堆组调用正式 offer/finish。统一优化级别，交替次序，计时后使用并核对完整结果。另测实际万人排名键。十亿回归只走流式实现。
- B2 参考 DFS 从每个门出发，以独立边表、普通访问数组和节点序列构造全集，再按端点方向及北门优先规范化。独立核对候选掩码、重复项及配对。计时用同一批候选，普通组每对清空 bool visited[NODES]、标记首条、检查次条重复并核实全覆盖。掩码组调用正式互补判断逻辑。两组以相同方式消费合法路径对，计时外逐对核验。计划累计约 1000 轮并分批采样，根据时长调整，记录每批实际轮数，检查优化后工作量未被消除。
- 保存各批总耗时和每轮耗时，统一按每轮微秒统计均值与中位数，加速比取基准均值除以优化均值。写明统计口径与环境，计时分辨率不足则扩大批量。保留 A2实验数据.csv、B2实验数据.csv、正确性验证记录.txt、实验环境.txt 及必要原始证据。
- report 下计划沿用 02-实验报告.docx、03-演示.html、04-导读与验收讲解.pdf。复用原模板与必要个人信息，逐项更新截图、流程图、附录源码、引用、演示数据和代码位置。报告与演示均从同批记录取数。讲解覆盖功能、模块调用、测试准备及实际调试问题。

## Risks / Trade-offs

- [版本差异] → 现有代码无导出功能，直接采集控制台。若原图、题意、完整结果或性能出现实质冲突，保留证据并先讨论。
- [平台差异] → Windows 11 实测仅注明 Windows 11。缺少 Windows 10 环境须标记该平台未验证。静态链接失败先记录实际原因，再决定调整，不关闭警告。
- [日期冲突] → 任务书正文为 2025 年 12 月 7 日至 21 日，学期、模板和旧报告对应 2026 年，暂沿用模板的 2026 年 12 月 7 日至 21 日。测试日期按实际执行时间记录。
- [编号变化] → 任务书两趟示例在新方向规则下均需反向，按节点序列定位。HTML 原有封路演示若保留，应重新计算原图和变体结果，移除固定 90、40 差值。

## Migration Plan

先保存基准，再依次完成 A2、B2、公共模块和 Windows 构建。通过正确性验证后进行正式十亿项运行及受控实验，最后同步三份材料。所有实施工作限定在 exp_week，保留外部原件作为回退依据。验证未通过时保留差异记录，修正后重跑受影响的实验并刷新所有引用结果。
