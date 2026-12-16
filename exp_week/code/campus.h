#ifndef CAMPUS_H
#define CAMPUS_H

#include <cstdint>
#include <vector>

// 校园顶点的固定编号：0..3 为四座校门，4..12 为九个景点。
enum Node {
    NORTH = 0,       // 北门
    SOUTH = 1,       // 南门
    WEST = 2,        // 西门
    EAST = 3,        // 东门
    STADIUM = 4,     // 体育场
    CS = 5,          // 计算机学科楼
    THIRD = 6,       // 三食堂
    SECOND = 7,      // 二食堂
    FIRST = 8,       // 一食堂
    LIBRARY = 9,     // 图书馆
    DORM = 10,       // 宿舍楼
    CLASSROOM = 11,  // 教学楼
    OFFICE = 12,     // 办公楼
    NODES = 13       // 顶点总数
};

constexpr int GATES = 4;                     // 校门数量，与编号 0..3 对应
constexpr unsigned ALL = (1u << NODES) - 1u; // 全部 13 个顶点的位掩码
constexpr unsigned DOORS = 15u;              // 四座校门的位掩码
constexpr unsigned SPOTS = ALL ^ DOORS;      // 九个景点的位掩码

// 按顶点编号顺序保存全部中文名称，供展示层查询。
extern const char* const names[NODES];

// 校园无向图：adj[v] 按登记顺序保存顶点 v 的全部邻点。
struct Graph {
    std::vector<int> adj[NODES]; // 每个顶点的邻接表
};

// 一条从较小编号校门走向较大编号校门的简单路线。
struct Path {
    std::vector<int> nodes; // 沿行进方向排列的顶点序列
    unsigned mask = 0u;     // 路线上全部顶点的位掩码
};

// 一组两趟游览方案，first 含北门，second 不含北门。
struct TourPair {
    Path first;  // 含北门的一趟
    Path second; // 不含北门的一趟
};

// 一次搜索与配对的全部原始结果和计数。
struct Result {
    std::vector<Path> singles;     // 覆盖九景点的全部规范化单次路线
    std::vector<Path> northPaths;  // 恰含两个端点且含北门的两次游览候选
    std::vector<Path> otherPaths;  // 恰含两个端点且不含北门的两次游览候选
    std::vector<TourPair> pairs;   // 互补候选组成的全部两趟方案
    int calls = 0;                 // DFS 进入的路径前缀次数
    std::uint64_t comparisons = 0u; // 配对阶段执行的掩码比较次数
};

// 按原图创建 13 个顶点的邻接表；无参数，返回登记了 23 条无向边的图。
Graph loadGraph();

// 只执行 DFS，枚举单次路线和两次游览候选。
// 参数 graph 为只读校园图；返回尚未配对的结果（pairs 为空、comparisons 为 0）。
Result search(const Graph& graph);

// 对 search 产生的两组候选做互补配对，并重置 pairs 与 comparisons。
// 参数 result 为待完成配对的结果；返回值为空，结果直接写回 result。
void matchPairs(Result& result);

#endif
