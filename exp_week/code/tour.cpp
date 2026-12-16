#include "campus.h"
#include "console.h"
#include <iomanip>
#include <iostream>
#include <sstream>

// 依行走顺序打印 path 的节点。末尾换行，无返回值。
static void printPath(const Path& path) {
    for (std::size_t i = 0; i < path.nodes.size(); ++i) {  // i 为当前站点位置
        if (i != 0) std::cout << " → ";
        std::cout << names[path.nodes[i]];
    }
    std::cout << '\n';
}

// 输出搜索统计。result 为本轮结果，elapsed 为 DFS 耗时，单位微秒。无返回值。
static void searchStats(const Result& result, double elapsed) {
    std::ostringstream line;  // 隔离浮点输出精度
    line << "  DFS 调用 " << result.calls << " 次    搜索耗时 "
         << std::fixed << std::setprecision(2) << elapsed << " 微秒\n";
    std::cout << line.str();
}

// 无参数、无返回值。每条完整单次路线只列一个方向，允许经过其他门。
void showSingles() {
    const Graph graph = loadGraph();      // 本次游览的校园图
    const auto start = Clock::now();      // 搜索起点，不计构图与输出
    const Result result = search(graph);  // 搜索得到的完整路线与候选
    const double elapsed = micros(start);  // DFS 微秒数
    std::cout << "\n  B2 单次游览    覆盖九景点，途中可以经过其他门\n";
    int index = 0;  // 已展示的路线数
    for (const Path& path : result.singles) {  // path 为一条规范方向的路线
        std::cout << "  路线 " << std::setw(2) << ++index << "   ";
        printPath(path);
    }
    if (result.singles.empty()) std::cout << "  无可行的单次路线。\n";
    std::cout << "\n  单次 " << result.singles.size() << " 条，正反合并，"
              << 2 * result.singles.size() << " 种有向走法。\n";
    searchStats(result, elapsed);
}

// 无参数、无返回值。两趟各有两个方向，交换先后不另计。
void showPairs() {
    const Graph graph = loadGraph();   // 本次游览的校园图
    const auto start = Clock::now();   // 搜索开始时刻
    Result result = search(graph);     // 两组不含中间门的候选
    const double searchUs = micros(start);  // 搜索耗时，单位微秒
    const auto split = Clock::now();   // 配对开始时刻
    matchPairs(result);
    const double matchUs = micros(split);  // 配对耗时，单位微秒
    std::cout << "\n  B2 两次游览    含北门的一趟列在前面\n";
    int index = 0;  // 已展示的方案数
    for (const TourPair& pair : result.pairs) {  // pair 为两条互补路线
        std::cout << "  方案 " << std::setw(2) << ++index << "   第一次  ";
        printPath(pair.first);
        std::cout << "            第二次  ";
        printPath(pair.second);
    }
    if (result.pairs.empty()) std::cout << "  无可行的两次方案。\n";
    std::cout << "\n  两次 " << result.pairs.size() << " 组，正反合并，"
              << 4 * result.pairs.size() << " 种有向走法，两趟互换不另计。\n";
    searchStats(result, searchUs);
    std::ostringstream line;  // 在局部流中控制配对耗时精度
    line << "  候选 " << result.northPaths.size() << " × " << result.otherPaths.size()
         << "    比较 " << result.comparisons << " 次    配对耗时 "
         << std::fixed << std::setprecision(2) << matchUs << " 微秒\n";
    std::cout << line.str();
}

// 无参数、无返回值。按编号打印每个顶点的全部邻点，度数和是无向边数的两倍。
void showGraph() {
    const Graph graph = loadGraph();  // 原图的双向邻接表
    std::size_t sum = 0;             // 各顶点度数之和
    std::cout << "\n  B2 校园邻接表    编号、度数、名称和相邻地点\n\n";
    for (int u = 0; u < NODES; ++u) {  // u 为当前顶点编号
        const auto& adj = graph.adj[u];  // 顶点 u 的邻点列表
        std::cout << "  " << std::setw(2) << u << "  度 " << adj.size()
                  << "  " << names[u] << "  /";
        for (int v : adj) std::cout << ' ' << names[v];  // v 为相邻顶点编号
        std::cout << '\n';
        sum += adj.size();
    }
    std::cout << "\n  " << NODES << " 个顶点    " << sum / 2
              << " 条无向边    度数和 " << sum << '\n';
}
