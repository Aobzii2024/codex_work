#include "campus.h"

// 按顶点编号保存全部中文名称，展示层通过 names[node] 访问。
const char* const names[NODES] = {
    "北门", "南门", "西门", "东门", "体育场", "计算机学科楼",
    "三食堂", "二食堂", "一食堂", "图书馆", "宿舍楼", "教学楼", "办公楼"
};

// 原图的 23 条无向边，每条道路只在这里登记一次。
static const int EDGES[][2] = {
    {NORTH, STADIUM},      {NORTH, CS},          {STADIUM, CS},
    {STADIUM, THIRD},      {CS, WEST},           {CS, THIRD},
    {CS, LIBRARY},         {THIRD, EAST},        {THIRD, SECOND},
    {EAST, SECOND},        {WEST, LIBRARY},      {WEST, CLASSROOM},
    {LIBRARY, SECOND},     {LIBRARY, DORM},      {LIBRARY, CLASSROOM},
    {SECOND, DORM},        {DORM, CLASSROOM},    {DORM, FIRST},
    {CLASSROOM, OFFICE},   {CLASSROOM, SOUTH},   {CLASSROOM, FIRST},
    {OFFICE, SOUTH},       {FIRST, SOUTH}
};

// 按原图边表创建邻接表；无参数，返回每条道路均双向登记的图。
Graph loadGraph() {
    Graph graph;                                      // 待返回的校园图
    constexpr int edgeCount =
        static_cast<int>(sizeof(EDGES) / sizeof(EDGES[0])); // 无向边总数
    for (int edgeIndex = 0; edgeIndex < edgeCount; ++edgeIndex) { // edgeIndex：边表下标
        const int first = EDGES[edgeIndex][0];        // 当前道路的一个端点
        const int second = EDGES[edgeIndex][1];       // 当前道路的另一个端点
        graph.adj[first].push_back(second);            // 从 first 到 second 的方向
        graph.adj[second].push_back(first);            // 从 second 到 first 的方向
    }
    return graph;
}

// 深度优先枚举以 start 为起点、当前停在 current 的全部简单路线。
// 参数 graph 为只读图；start 为固定起点门；current 为当前终点；mask 为已访问位集；
// path 为当前回溯栈；result 用于收集路线与调用次数；返回值为空。
static void dfs(const Graph& graph, int start, int current, unsigned mask,
                std::vector<int>& path, Result& result) {
    ++result.calls; // 每次进入 DFS 表示处理了一个新的路线前缀

    const bool isLargerGate = current < GATES && current > start; // 是否为合法终点门
    if (isLargerGate) {
        if ((mask & SPOTS) == SPOTS) { // 所有九个景点均已覆盖
            result.singles.push_back(Path{path, mask});
        }

        const unsigned endpointDoors =
            (1u << start) | (1u << current); // 起点门与终点门组成的两位掩码
        if ((mask & DOORS) == endpointDoors) { // 路径恰好只含两个端点门
            if ((mask & (1u << NORTH)) != 0u) { // 包含北门的候选单独存放
                result.northPaths.push_back(Path{path, mask});
            } else {                            // 不含北门的候选单独存放
                result.otherPaths.push_back(Path{path, mask});
            }
        }
    }

    // 先记录当前前缀，再剪枝：没有更大的未访问门时，无法再形成规范终点。
    if (((DOORS & ~mask) >> (start + 1)) == 0u) {
        return;
    }

    for (int neighbor : graph.adj[current]) { // neighbor：当前顶点的待扩展邻点
        const unsigned bit = 1u << neighbor;  // 邻点在访问位集中的位置
        if ((mask & bit) != 0u) {             // 顶点已访问，跳过以保证简单路径
            continue;
        }
        path.push_back(neighbor);             // 进入子树前扩展当前路径
        dfs(graph, start, neighbor, mask | bit, path, result);
        path.pop_back();                      // 回溯当前路径，供兄弟分支复用
    }
}

// 只执行 DFS，从 0、1、2 号校门出发枚举全部规范化路线并返回原始结果。
Result search(const Graph& graph) {
    Result result;                          // 待返回的搜索结果
    std::vector<int> path;                  // 当前 DFS 路线回溯栈
    path.reserve(NODES);                    // 简单路线最多包含全部 13 个顶点

    for (int start = NORTH; start <= WEST; ++start) { // start：可作为较小端点的校门
        path.push_back(start);              // 将起点门放入回溯栈
        dfs(graph, start, start, 1u << start, path, result);
        path.pop_back();                    // 清空起点，准备下一座校门
    }
    return result;
}

// 对北门候选与其他候选做双层互补检查，并写回全部方案和比较次数。
void matchPairs(Result& result) {
    result.pairs.clear();                   // 防止重复调用时保留旧方案
    result.comparisons = 0u;                // 每次配对都从零累计比较次数

    for (const Path& northPath : result.northPaths) { // northPath：含北门的候选
        const unsigned missing = ALL ^ northPath.mask; // 另一趟应覆盖的互补顶点集
        for (const Path& otherPath : result.otherPaths) { // otherPath：不含北门的候选
            ++result.comparisons;
            if (otherPath.mask == missing) {  // 掩码互补即无重叠且覆盖全部顶点
                result.pairs.push_back(TourPair{northPath, otherPath});
            }
        }
    }
}
