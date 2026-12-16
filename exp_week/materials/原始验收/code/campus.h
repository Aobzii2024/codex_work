#ifndef CAMPUS_H
#define CAMPUS_H

#include <stdint.h>

// 四门必须居前，依次用第 0..3 位表示。其余各位与任务书九个景点对应。
enum Node {
    NORTH, SOUTH, WEST, EAST, STADIUM, CS, THIRD, SECOND, FIRST,
    LIBRARY, DORM, CLASSROOM, OFFICE, NODES
};
constexpr int GATES = 4;                       // 校门数
constexpr int SIGHTS = NODES - GATES;          // 需要全部覆盖的景点数
constexpr unsigned ALL = (1u << NODES) - 1;    // 13 位全集
constexpr unsigned DOORS = (1u << GATES) - 1;  // 四门位集
constexpr unsigned SPOTS = ALL ^ DOORS;        // 九景点位集
extern const char *const names[NODES];        // 按编号访问的顶点中文名

struct Graph {
    uint8_t adj[NODES][NODES];      // 定长邻接表，只读取各行的有效前缀
    int degree[NODES];              // 每个顶点的邻点数
};

struct Path {
    uint8_t node[NODES];            // 沿行进方向排列的顶点
    int len;                        // 有效的顶点个数，含两端
};

struct Visit {
    // 访问器可为空。路径只在回调期间有效，ctx 为调用方的输出或收集状态。
    void (*single)(const Path *route, void *ctx);  // 每条有向单次路线
    void (*pair)(const Path *a, const Path *b, void *ctx); // 含北门的一趟放在前面
    void (*candidate)(const Path *route, void *ctx); // 内部无门，只送小号到大号
    void *ctx;                      // 用户数据，搜索不解释其内容
};

struct Counts {
    int singles, pairs;             // 按行走方向计数，两趟互换不另计
    int groups[GATES][GATES];       // 无序门对的双向合计，使用上三角
    int middle[3];                  // 按途中经过 0、1、2 个门分类
    int split[SIGHTS / 2 + 1];      // 按较短一趟的景点数分类
    int candidates, stored;         // 正反合并后的候选数、实际入桶数
    int probes, hits;               // 查找互补桶次数、命中的无向路线对数
    int calls;                      // DFS 访问过的前缀数
};

// 将任务书图写入 g，返回实际无向边数。
int loadGraph(Graph *g);
// 基于只读图 g 搜索。v 指定回调，c 被清零并填写。分配失败返回 false。
bool solve(const Graph *g, const Visit *v, Counts *c);

#endif
