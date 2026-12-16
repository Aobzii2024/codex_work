#include "campus.h"

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

namespace {

using Edge = std::pair<int, int>;                    // 一条无向道路的两个端点
using NodeSequence = std::vector<int>;               // 按行进顺序保存的顶点序列
using NodePair = std::pair<NodeSequence, NodeSequence>; // 两趟路线的节点序列对

// 原图的 23 条无向边，测试侧独立登记，不调用正式 loadGraph。
const std::vector<Edge> ORIGINAL_EDGES = {
    {NORTH, STADIUM},      {NORTH, CS},          {STADIUM, CS},
    {STADIUM, THIRD},      {CS, WEST},           {CS, THIRD},
    {CS, LIBRARY},         {THIRD, EAST},        {THIRD, SECOND},
    {EAST, SECOND},        {WEST, LIBRARY},      {WEST, CLASSROOM},
    {LIBRARY, SECOND},     {LIBRARY, DORM},      {LIBRARY, CLASSROOM},
    {SECOND, DORM},        {DORM, CLASSROOM},    {DORM, FIRST},
    {CLASSROOM, OFFICE},   {CLASSROOM, SOUTH},   {CLASSROOM, FIRST},
    {OFFICE, SOUTH},       {FIRST, SOUTH}
};

// 专门构造同掩码不同序列的图：北门到西门两条路线经过相同三个景点但顺序不同。
const std::vector<Edge> SAME_MASK_EDGES = {
    {NORTH, STADIUM},      {NORTH, CS},          {STADIUM, CS},
    {STADIUM, THIRD},      {CS, THIRD},          {THIRD, WEST},
    {SOUTH, OFFICE},       {OFFICE, CLASSROOM},  {CLASSROOM, DORM},
    {DORM, LIBRARY},       {LIBRARY, SECOND},    {SECOND, FIRST},
    {FIRST, EAST}
};

constexpr int BATCH_COUNT = 10;                   // 性能实验的分批数量
constexpr int ROUNDS_PER_BATCH = 100;             // 每批重复轮数，合计 1000 轮

// 参考 DFS 只使用普通 bool 访问数组，不读取正式剪枝和位掩码逻辑。
struct ReferenceResult {
    std::vector<NodeSequence> singles;    // 参考单次路线全集
    std::vector<NodeSequence> northPaths; // 参考含北门候选全集
    std::vector<NodeSequence> otherPaths; // 参考不含北门候选全集
    std::vector<NodePair> pairs;          // 参考两趟方案全集
};

// 保存一张图经正式实现与独立参考分别计算后的结果。
struct GraphCheck {
    Result actual;             // 正式 search 与 matchPairs 的结果
    ReferenceResult reference; // 独立参考 DFS 与 bool 配对的结果
};

// 保存一个批次原始计时与重复工作量。
struct BatchSample {
    int batch = 0;                     // 批次编号，从 1 开始
    int rounds = 0;                    // 本批实际重复轮数
    long long arrayTotalMicros = 0;    // 普通 bool 数组组总耗时，单位微秒
    long long maskTotalMicros = 0;     // 位掩码组总耗时，单位微秒
    std::uint64_t comparisons = 0u;    // 每轮执行的候选比较次数
    std::size_t legalPairs = 0u;       // 每轮得到的合法组合数
};



// 计时循环中的易失消费值，阻止编译器删除重复配对结果。
volatile std::uint64_t g_timedSink = 0u;

// 输出失败原因并返回 false；condition 为检查结果，message 为失败说明。
static bool require(bool condition, const std::string& message) {
    if (!condition) {
        std::cerr << "验证失败: " << message << '\n';
        return false;
    }
    return true;
}

// 判断无向边 edge 的两个端点是否恰为 first 与 second；相同时返回 true。
static bool sameEdge(const Edge& edge, int first, int second) {
    return (edge.first == first && edge.second == second) ||
           (edge.first == second && edge.second == first);
}

// 根据无向边表建立邻接表；edges 为测试图道路，返回双向登记的图。
static Graph buildGraph(const std::vector<Edge>& edges) {
    Graph graph; // 待返回的测试图
    for (const Edge& edge : edges) { // edge：当前无向道路
        graph.adj[edge.first].push_back(edge.second);
        graph.adj[edge.second].push_back(edge.first);
    }
    return graph;
}

// 返回原图关闭 4-6（体育场-三食堂）后的封路图边表。
static std::vector<Edge> buildClosedRoadEdges() {
    std::vector<Edge> edges; // 保留未被封闭道路的边表
    edges.reserve(ORIGINAL_EDGES.size());
    for (const Edge& edge : ORIGINAL_EDGES) { // edge：原图中的一条道路
        if (!sameEdge(edge, STADIUM, THIRD)) {
            edges.push_back(edge);
        }
    }
    return edges;
}

// 返回删除办公楼(12)全部关联边后的无解图边表，使该景点被孤立。
static std::vector<Edge> buildNoSolutionEdges() {
    std::vector<Edge> edges; // 删除办公楼关联边后的边表
    edges.reserve(ORIGINAL_EDGES.size());
    for (const Edge& edge : ORIGINAL_EDGES) { // edge：原图中的一条道路
        if (edge.first != OFFICE && edge.second != OFFICE) {
            edges.push_back(edge);
        }
    }
    return edges;
}

// 判断图中是否存在无向边 first-second；存在返回 true。
static bool hasEdge(const Graph& graph, int first, int second) {
    const std::vector<int>& neighbors = graph.adj[first]; // 第一端点的邻接表
    return std::find(neighbors.begin(), neighbors.end(), second) != neighbors.end();
}

// 由节点序列逐点置位得到访问掩码；nodes 为合法序列，返回 unsigned 掩码。
static unsigned computeMask(const NodeSequence& nodes) {
    unsigned mask = 0u;         // 逐点累加的访问位集
    for (int node : nodes) {    // node：序列中的顶点编号
        mask |= (1u << node);
    }
    return mask;
}

// 独立参考 DFS：枚举简单路线，用 bool 数组判断景点覆盖与门数量。
// 参数 graph 为参考图；start 为起点门；current 为当前顶点；
// visited 记录路径顶点；nodes 为当前路径；result 收集参考集合；返回值为空。
static void referenceDfs(const Graph& graph, int start, int current,
                         bool visited[NODES], NodeSequence& nodes,
                         ReferenceResult& result) {
    if (current < GATES && current > start) { // 只在到达编号更大的终点门时记录
        bool coversAllSpots = true;           // 是否访问全部九个景点
        for (int spot = STADIUM; spot < NODES; ++spot) { // spot：待检查景点编号
            if (!visited[spot]) {
                coversAllSpots = false;
                break;
            }
        }
        if (coversAllSpots) {
            result.singles.push_back(nodes);
        }

        int doorCount = 0; // 当前路线上已经过的校门数
        for (int door = NORTH; door <= EAST; ++door) { // door：待检查校门编号
            if (visited[door]) {
                ++doorCount;
            }
        }
        if (doorCount == 2) { // 恰好两个门时才是两次游览候选
            if (visited[NORTH]) {
                result.northPaths.push_back(nodes);
            } else {
                result.otherPaths.push_back(nodes);
            }
        }
    }

    // 参考 DFS 不执行正式剪枝，始终继续枚举全部未访问邻点。
    for (int neighbor : graph.adj[current]) { // neighbor：当前顶点的邻点
        if (visited[neighbor]) {
            continue;
        }
        visited[neighbor] = true; // 标记后递归，保证参考路径顶点不重复
        nodes.push_back(neighbor);
        referenceDfs(graph, start, neighbor, visited, nodes, result);
        nodes.pop_back();
        visited[neighbor] = false; // 回溯后恢复，供其他分支使用
    }
}

// 用普通 bool 数组对两组候选做参考配对；north 与 other 为候选，返回全部方案。
static std::vector<NodePair> buildReferencePairs(
    const std::vector<NodeSequence>& north,
    const std::vector<NodeSequence>& other) {
    std::vector<NodePair> pairs; // 参考互补方案全集
    for (const NodeSequence& first : north) { // first：含北门候选
        for (const NodeSequence& second : other) { // second：不含北门候选
            bool visited[NODES] = {};          // 普通访问数组
            bool valid = true;                 // 当前两趟是否无重叠
            for (int node : first) {           // node：第一趟中的顶点
                visited[node] = true;
            }
            for (int node : second) {          // node：第二趟中的顶点
                if (visited[node]) {
                    valid = false;
                    break;
                }
                visited[node] = true;
            }
            if (valid) {
                for (int node = NORTH; node < NODES; ++node) { // node：待检查顶点
                    if (!visited[node]) {
                        valid = false;
                        break;
                    }
                }
            }
            if (valid) {
                pairs.emplace_back(first, second);
            }
        }
    }
    return pairs;
}

// 独立计算一张图的全部路线与配对；graph 为参考图，返回完整参考结果。
static ReferenceResult buildReference(const Graph& graph) {
    ReferenceResult reference; // 汇聚独立 DFS 与 bool 配对结果
    for (int start = NORTH; start <= WEST; ++start) { // start：规范起点的较小编号门
        bool visited[NODES] = {};          // 起点对应的普通访问数组
        NodeSequence nodes;                // 当前参考回溯路径
        nodes.reserve(NODES);
        visited[start] = true;
        nodes.push_back(start);
        referenceDfs(graph, start, start, visited, nodes, reference);
    }
    reference.pairs = buildReferencePairs(reference.northPaths, reference.otherPaths);
    return reference;
}

// 对参考结果中的各容器按节点序列排序，便于进行与遍历顺序无关的全集比较。
static void sortReference(ReferenceResult& reference) {
    std::sort(reference.singles.begin(), reference.singles.end());
    std::sort(reference.northPaths.begin(), reference.northPaths.end());
    std::sort(reference.otherPaths.begin(), reference.otherPaths.end());
    std::sort(reference.pairs.begin(), reference.pairs.end());
}

// 从正式 Path 容器中提取节点序列；paths 为输入，返回已复制的序列集合。
static std::vector<NodeSequence> extractPathNodes(
    const std::vector<Path>& paths) {
    std::vector<NodeSequence> sequences; // 提取出的节点序列
    sequences.reserve(paths.size());
    for (const Path& path : paths) {     // path：待提取的正式路径
        sequences.push_back(path.nodes);
    }
    return sequences;
}

// 从正式 TourPair 容器中提取两趟节点序列；pairs 为输入，返回复制的序列对。
static std::vector<NodePair> extractPairNodes(
    const std::vector<TourPair>& pairs) {
    std::vector<NodePair> sequences; // 提取出的方案序列对
    sequences.reserve(pairs.size());
    for (const TourPair& pair : pairs) { // pair：待提取的正式方案
        sequences.emplace_back(pair.first.nodes, pair.second.nodes);
    }
    return sequences;
}

// 验证一条正式路线的形状、相邻性、唯一性、端点、覆盖或候选约束及掩码。
// 参数 graph 为当前图；path 为待检查路线；single 标记是否单次路线；label 为定位信息。
// 全部满足返回 true，否则输出原因并返回 false。
static bool validatePath(const Graph& graph, const Path& path, bool single,
                         const std::string& label) {
    if (!require(path.nodes.size() >= 2u, label + " 顶点数少于 2")) {
        return false;
    }
    if (!require(path.nodes.size() <= static_cast<std::size_t>(NODES),
                 label + " 顶点数超过 NODES")) {
        return false;
    }

    bool visited[NODES] = {}; // 用于检查顶点范围与唯一性的普通数组
    for (int node : path.nodes) { // node：待检查顶点
        if (!require(node >= NORTH && node < NODES, label + " 顶点编号越界")) {
            return false;
        }
        if (!require(!visited[node], label + " 存在重复顶点")) {
            return false;
        }
        visited[node] = true;
    }

    const int firstNode = path.nodes.front(); // 路线起点
    const int lastNode = path.nodes.back();   // 路线终点
    if (!require(firstNode >= NORTH && firstNode <= EAST &&
                     lastNode >= NORTH && lastNode <= EAST,
                 label + " 端点不是校门")) {
        return false;
    }
    if (!require(firstNode < lastNode, label + " 终点编号不大于起点编号")) {
        return false;
    }

    for (std::size_t index = 1u; index < path.nodes.size(); ++index) { // index：节点位置
        if (!require(hasEdge(graph, path.nodes[index - 1u], path.nodes[index]),
                     label + " 相邻顶点之间无道路")) {
            return false;
        }
    }

    const unsigned recomputedMask = computeMask(path.nodes); // 独立重算的路径掩码
    if (!require(path.mask == recomputedMask, label + " 掩码与顶点序列不一致")) {
        return false;
    }

    if (single) {
        for (int spot = STADIUM; spot < NODES; ++spot) { // spot：必须覆盖的景点
            if (!require(visited[spot], label + " 未覆盖全部九个景点")) {
                return false;
            }
        }
    } else {
        int doorCount = 0; // 候选路线中出现的校门数
        for (int door = NORTH; door <= EAST; ++door) { // door：校门编号
            if (visited[door]) {
                ++doorCount;
            }
        }
        if (!require(doorCount == 2, label + " 候选未恰好包含两个校门")) {
            return false;
        }
        for (std::size_t index = 1u; index + 1u < path.nodes.size();
             ++index) { // index：内部顶点位置
            if (!require(path.nodes[index] >= GATES,
                         label + " 候选内部经过校门")) {
                return false;
            }
        }
    }
    return true;
}

// 用 bool 数组验证一对方案的北门位置、互不重叠、完整覆盖与掩码互补。
// 参数 pair 为待检查方案；label 为定位信息；全部合法返回 true，否则返回 false。
static bool validatePair(const Graph& graph, const TourPair& pair,
                         const std::string& label) {
    if (!validatePath(graph, pair.first, false, label + " 第一趟") ||
        !validatePath(graph, pair.second, false, label + " 第二趟")) {
        return false;
    }

    const bool firstHasNorth =
        std::find(pair.first.nodes.begin(), pair.first.nodes.end(), NORTH) !=
        pair.first.nodes.end(); // 第一趟是否包含北门
    const bool secondHasNorth =
        std::find(pair.second.nodes.begin(), pair.second.nodes.end(), NORTH) !=
        pair.second.nodes.end(); // 第二趟是否包含北门
    if (!require(firstHasNorth && !secondHasNorth,
                 label + " 未按含北门一趟在前排列")) {
        return false;
    }

    bool covered[NODES] = {}; // 记录两趟合计访问的顶点
    for (int node : pair.first.nodes) { // node：第一趟中的顶点
        covered[node] = true;
    }
    for (int node : pair.second.nodes) { // node：第二趟中的顶点
        if (!require(!covered[node], label + " 两趟存在重复顶点")) {
            return false;
        }
        covered[node] = true;
    }
    for (int node = NORTH; node < NODES; ++node) { // node：待检查顶点
        if (!require(covered[node], label + " 两趟未覆盖全部顶点")) {
            return false;
        }
    }
    if (!require((pair.first.mask ^ pair.second.mask) == ALL,
                 label + " 两趟掩码不互补")) {
        return false;
    }
    return true;
}

// 按原图边表核对 loadGraph 的结果、邻接对称性、度数总和与中文名称。
// 参数 graph 为正式 loadGraph 返回的图；全部一致返回 true，否则返回 false。
static bool verifyOriginalGraph(const Graph& graph) {
    const char* expectedNames[NODES] = {
        "北门", "南门", "西门", "东门", "体育场", "计算机学科楼",
        "三食堂", "二食堂", "一食堂", "图书馆", "宿舍楼", "教学楼", "办公楼"
    }; // 指导书规定的顶点名称

    if (!require(ORIGINAL_EDGES.size() == 23u, "测试边表不是 23 条")) {
        return false;
    }
    for (int vertex = NORTH; vertex < NODES; ++vertex) { // vertex：待核对顶点
        if (!require(names[vertex] != nullptr &&
                         std::string(names[vertex]) == expectedNames[vertex],
                     "顶点名称不正确")) {
            return false;
        }
    }

    std::vector<Edge> actualDirections; // 正式图中实际登记的有向邻接项
    std::size_t degreeSum = 0u;         // 所有顶点度数之和
    for (int vertex = NORTH; vertex < NODES; ++vertex) { // vertex：邻接表顶点
        for (int neighbor : graph.adj[vertex]) { // neighbor：已登记邻点
            if (!require(neighbor >= NORTH && neighbor < NODES,
                         "邻接表包含越界顶点")) {
                return false;
            }
            actualDirections.emplace_back(vertex, neighbor);
            ++degreeSum;
        }
    }

    std::vector<Edge> expectedDirections; // 由独立边表展开的两个方向
    expectedDirections.reserve(ORIGINAL_EDGES.size() * 2u);
    for (const Edge& edge : ORIGINAL_EDGES) { // edge：原图无向边
        expectedDirections.emplace_back(edge.first, edge.second);
        expectedDirections.emplace_back(edge.second, edge.first);
    }
    std::sort(actualDirections.begin(), actualDirections.end());
    std::sort(expectedDirections.begin(), expectedDirections.end());

    if (!require(actualDirections.size() == 46u, "有向邻接项不是 46 项")) {
        return false;
    }
    if (!require(degreeSum == 46u, "度数和不是 46")) {
        return false;
    }
    return require(actualDirections == expectedDirections,
                   "邻接表与原图 23 条无向边不完全一致");
}

// 验证正式 search/matchPairs 与独立参考结果的全集、掩码和计数一致。
// 参数 label 为图名；actualGraph 为正式图；referenceGraph 为独立参考图；
// checked 保存两类结果；全部一致返回 true，否则输出原因并返回 false。
static bool checkGraph(const std::string& label, const Graph& actualGraph,
                       const Graph& referenceGraph, GraphCheck& checked) {
    ReferenceResult reference = buildReference(referenceGraph); // 独立参考结果
    sortReference(reference);

    Result result = search(actualGraph); // 正式 DFS 结果
    if (!require(result.pairs.empty() && result.comparisons == 0u,
                 label + " search 不应执行配对")) {
        return false;
    }
    if (!require(result.calls > 0, label + " search 调用次数应大于 0")) {
        return false;
    }

    const std::size_t singlesBefore = result.singles.size(); // 配对前单次数量
    const std::size_t northBefore = result.northPaths.size(); // 配对前北门候选数
    const std::size_t otherBefore = result.otherPaths.size(); // 配对前其他候选数
    matchPairs(result);
    if (!require(result.singles.size() == singlesBefore &&
                     result.northPaths.size() == northBefore &&
                     result.otherPaths.size() == otherBefore,
                 label + " matchPairs 改动了候选容器")) {
        return false;
    }

    const std::size_t firstPairs = result.pairs.size(); // 第一次配对后的方案数
    const std::uint64_t firstComparisons = result.comparisons; // 第一次比较数
    matchPairs(result); // 重复调用，检查计数和容器会清零重建
    if (!require(result.pairs.size() == firstPairs &&
                     result.comparisons == firstComparisons,
                 label + " matchPairs 重复调用结果不一致")) {
        return false;
    }

    const std::uint64_t expectedComparisons =
        static_cast<std::uint64_t>(result.northPaths.size()) *
        static_cast<std::uint64_t>(result.otherPaths.size()); // M*N 次比较
    if (!require(result.comparisons == expectedComparisons,
                 label + " comparisons 不等于两组候选数乘积")) {
        return false;
    }

    for (std::size_t index = 0u; index < result.singles.size(); ++index) { // index：路线下标
        if (!validatePath(actualGraph, result.singles[index], true,
                          label + " singles[" + std::to_string(index) + "]")) {
            return false;
        }
    }
    for (std::size_t index = 0u; index < result.northPaths.size(); ++index) { // index：候选下标
        const Path& path = result.northPaths[index]; // 当前含北门候选
        if (!validatePath(actualGraph, path, false,
                          label + " northPaths[" + std::to_string(index) + "]")) {
            return false;
        }
        if (!require(std::find(path.nodes.begin(), path.nodes.end(), NORTH) !=
                         path.nodes.end(),
                     label + " northPaths 含有北门候选分类错误")) {
            return false;
        }
    }
    for (std::size_t index = 0u; index < result.otherPaths.size(); ++index) { // index：候选下标
        const Path& path = result.otherPaths[index]; // 当前不含北门候选
        if (!validatePath(actualGraph, path, false,
                          label + " otherPaths[" + std::to_string(index) + "]")) {
            return false;
        }
        if (!require(std::find(path.nodes.begin(), path.nodes.end(), NORTH) ==
                         path.nodes.end(),
                     label + " otherPaths 含有北门候选分类错误")) {
            return false;
        }
    }
    for (std::size_t index = 0u; index < result.pairs.size(); ++index) { // index：方案下标
        if (!validatePair(actualGraph, result.pairs[index],
                          label + " pairs[" + std::to_string(index) + "]")) {
            return false;
        }
    }

    std::vector<NodeSequence> actualSingles = extractPathNodes(result.singles); // 单次集合
    std::vector<NodeSequence> actualNorth = extractPathNodes(result.northPaths); // 北门候选集
    std::vector<NodeSequence> actualOther = extractPathNodes(result.otherPaths); // 其他候选集
    std::vector<NodePair> actualPairs = extractPairNodes(result.pairs); // 配对全集
    std::sort(actualSingles.begin(), actualSingles.end());
    std::sort(actualNorth.begin(), actualNorth.end());
    std::sort(actualOther.begin(), actualOther.end());
    std::sort(actualPairs.begin(), actualPairs.end());

    if (!require(actualSingles == reference.singles,
                 label + " 单次完整路线集合与参考不一致")) {
        return false;
    }
    if (!require(actualNorth == reference.northPaths,
                 label + " 含北门候选全集与参考不一致")) {
        return false;
    }
    if (!require(actualOther == reference.otherPaths,
                 label + " 不含北门候选全集与参考不一致")) {
        return false;
    }
    if (!require(actualPairs == reference.pairs,
                 label + " 两次完整方案集合与参考不一致")) {
        return false;
    }

    checked.actual = result;
    checked.reference = reference;
    return true;
}

// 在路线容器中查找指定节点序列；paths 为容器，sequence 为目标，存在返回 true。
static bool containsSequence(const std::vector<Path>& paths,
                             const NodeSequence& sequence) {
    for (const Path& path : paths) { // path：当前检查路线
        if (path.nodes == sequence) {
            return true;
        }
    }
    return false;
}

// 在方案容器中查找指定节点序列对；pairs 为容器，first 与 second 为目标。
static bool containsPair(const std::vector<TourPair>& pairs,
                         const NodeSequence& first, const NodeSequence& second) {
    for (const TourPair& pair : pairs) { // pair：当前检查方案
        if (pair.first.nodes == first && pair.second.nodes == second) {
            return true;
        }
    }
    return false;
}

// 把任务书给出的有向路线统一为较小编号校门在前的规范方向；
// nodes 为输入序列，返回规范化后的新序列。
static NodeSequence normalizeDirection(NodeSequence nodes) {
    if (nodes.front() > nodes.back()) {
        std::reverse(nodes.begin(), nodes.end());
    }
    return nodes;
}

// 普通 bool 数组配对基线：与正式配对相同的两层循环和输出顺序。
// 参数 result 提供两组候选并接收 pairs、comparisons；返回值为空。
[[gnu::noinline]] void matchPairsWithBoolArray(Result& result) {
    result.pairs.clear();            // 清空上一轮方案并保留容量
    result.comparisons = 0u;         // 每轮比较次数重新计数

    for (const Path& first : result.northPaths) { // first：含北门候选
        bool firstVisited[NODES] = {};             // 第一趟的普通访问数组
        for (int node : first.nodes) {             // node：第一趟顶点
            firstVisited[node] = true;
        }

        for (const Path& second : result.otherPaths) { // second：不含北门候选
            ++result.comparisons;
            bool visited[NODES];                   // 当前组合的访问数组
            for (int node = NORTH; node < NODES; ++node) { // node：复制下标
                visited[node] = firstVisited[node];
            }

            bool valid = true; // 第二趟是否与第一趟无重叠
            for (int node : second.nodes) { // node：第二趟顶点
                if (visited[node]) {
                    valid = false;
                    break;
                }
                visited[node] = true;
            }
            if (valid) {
                for (int node = NORTH; node < NODES; ++node) { // node：覆盖检查下标
                    if (!visited[node]) {
                        valid = false;
                        break;
                    }
                }
            }
            if (valid) {
                result.pairs.push_back(TourPair{first, second});
            }
        }
    }
}

// 读取配对结果并生成轻量校验值，用于计时中的统一消费而不做正确性验证。
// 参数 result 为当轮配对输出；返回由比较数、方案数及全部方案数据组成的值。
static std::uint64_t consumePairResult(const Result& result) {
    // 累积比较次数、匹配数量和每条路线的节点顺序，供计时循环消费。
    std::uint64_t signature = static_cast<std::uint64_t>(result.comparisons) ^
                              static_cast<std::uint64_t>(result.pairs.size());
    for (const TourPair& pair : result.pairs) { // pair：当前已配对方案
        signature *= 1099511628211ULL;
        signature ^= static_cast<std::uint64_t>(pair.first.mask);
        signature ^= static_cast<std::uint64_t>(pair.second.mask) << 16u;
        for (int node : pair.first.nodes) { // node：第一趟节点
            signature = signature * 33u + static_cast<std::uint64_t>(node) + 1u;
        }
        for (int node : pair.second.nodes) { // node：第二趟节点
            signature = signature * 33u + static_cast<std::uint64_t>(node) + 1u;
        }
    }
    return signature;
}

// 调用一种配对实现指定轮数并返回总微秒数；计时包含配对与统一结果消费。
// 参数 rounds 为重复轮数；useMask 表示是否使用掩码；result 为复用的候选与输出对象；
// 返回整段循环的微秒耗时。
[[gnu::noinline]] static long long measureRounds(
    int rounds, bool useMask, Result& result) {
    const auto begin = std::chrono::steady_clock::now(); // 计时起点
    for (int round = 0; round < rounds; ++round) {       // round：当前重复轮次
        if (useMask) matchPairs(result);
        else matchPairsWithBoolArray(result);
        const std::uint64_t previousSink = g_timedSink;  // 读取易失消费值
        g_timedSink = previousSink + consumePairResult(result) + 1u;
    }
    const auto finish = std::chrono::steady_clock::now(); // 计时终点
    const auto elapsed =
        std::chrono::duration_cast<std::chrono::microseconds>(finish - begin);
    return static_cast<long long>(elapsed.count());
}

// 判断两组配对结果是否顺序、节点与掩码均完全一致。
static bool equalPairsInOrder(const std::vector<TourPair>& left,
                              const std::vector<TourPair>& right) {
    if (left.size() != right.size()) {
        return false;
    }
    for (std::size_t index = 0u; index < left.size(); ++index) { // index：方案下标
        if (left[index].first.nodes != right[index].first.nodes ||
            left[index].second.nodes != right[index].second.nodes ||
            left[index].first.mask != right[index].first.mask ||
            left[index].second.mask != right[index].second.mask) {
            return false;
        }
    }
    return true;
}

// 判断一组正式方案排序后是否与参考方案全集完全一致。
static bool pairsMatchExpected(const std::vector<TourPair>& actualPairs,
                               const std::vector<NodePair>& expectedPairs) {
    std::vector<NodePair> extracted = extractPairNodes(actualPairs); // 实际序列对
    std::sort(extracted.begin(), extracted.end());
    return extracted == expectedPairs;
}

// 计算样本均值；values 为各批每轮样本，返回算术平均值。
static double mean(const std::vector<double>& values) {
    double sum = 0.0; // 样本累计和
    for (double value : values) { // value：当前样本
        sum += value;
    }
    return sum / static_cast<double>(values.size());
}

// 计算样本中位数；values 为各批每轮样本，返回排序后的中间值。
static double median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    const std::size_t middle = values.size() / 2u; // 中间位置
    if ((values.size() % 2u) == 0u) {
        return (values[middle - 1u] + values[middle]) / 2.0;
    }
    return values[middle];
}

// 对原图候选执行多批 bool 数组与掩码配对对照实验。
// 参数 base 为已完成正确性验证的原图结果；reference 包含参考方案全集；
// 全部批次一致时向 stdout 输出 CSV 并向 stderr 输出摘要，返回 true；
// 任一批次出现差异时输出原因并返回 false。
static bool runPairBenchmark(const Result& base,
                             const ReferenceResult& reference) {
    const std::uint64_t expectedComparisons =
        static_cast<std::uint64_t>(base.northPaths.size()) *
        static_cast<std::uint64_t>(base.otherPaths.size()); // 每轮比较次数 M*N

    Result boolCheck = base;                 // 预先验证 bool 基线的完整输出
    matchPairsWithBoolArray(boolCheck);
    if (!require(boolCheck.comparisons == expectedComparisons,
                 "配对实验 bool 组比较次数错误")) {
        return false;
    }
    if (!require(equalPairsInOrder(boolCheck.pairs, base.pairs),
                 "配对实验 bool 组与正式组顺序不一致")) {
        return false;
    }
    if (!require(pairsMatchExpected(boolCheck.pairs, reference.pairs),
                 "配对实验 bool 组与参考方案全集不一致")) {
        return false;
    }

    Result arrayResult = base; // 普通 bool 数组组的复用结果对象
    Result maskResult = base;  // 位掩码正式组的复用结果对象

    // 预热一轮，排除方案容器首次扩容等一次性开销。
    const long long arrayWarmupUs =
        measureRounds(1, false, arrayResult); // 数组组预热
    const long long maskWarmupUs =
        measureRounds(1, true, maskResult);               // 掩码组预热
    if (!require(arrayWarmupUs >= 0 && maskWarmupUs >= 0,
                 "配对预热计时出现负值")) {
        return false;
    }

    std::cout << "batch,rounds,bool_array_total_us,mask_total_us,"
                 "comparisons_per_round,legal_pairs_per_round\n";

    std::vector<BatchSample> samples; // 保存全部批次原始计时
    samples.reserve(BATCH_COUNT);
    for (int batchIndex = 0; batchIndex < BATCH_COUNT; ++batchIndex) { // batchIndex：批次下标
        long long arrayTotalUs = 0; // 本批数组组总耗时
        long long maskTotalUs = 0;  // 本批掩码组总耗时

        // 奇偶批交换先后顺序，降低系统计时漂移对单组的影响。
        if ((batchIndex % 2) == 0) {
            arrayTotalUs =
                measureRounds(ROUNDS_PER_BATCH, false, arrayResult);
            maskTotalUs =
                measureRounds(ROUNDS_PER_BATCH, true, maskResult);
        } else {
            maskTotalUs =
                measureRounds(ROUNDS_PER_BATCH, true, maskResult);
            arrayTotalUs =
                measureRounds(ROUNDS_PER_BATCH, false, arrayResult);
        }

        if (!require(arrayTotalUs >= 0 && maskTotalUs >= 0,
                     "配对批次计时出现负值")) {
            return false;
        }
        if (!require(arrayResult.comparisons == expectedComparisons &&
                         maskResult.comparisons == expectedComparisons,
                     "配对批次比较次数与 M*N 不一致")) {
            return false;
        }
        if (!require(equalPairsInOrder(arrayResult.pairs, maskResult.pairs),
                     "配对批次两组完整组合不一致")) {
            return false;
        }
        if (!require(pairsMatchExpected(arrayResult.pairs, reference.pairs) &&
                         pairsMatchExpected(maskResult.pairs, reference.pairs),
                     "配对批次未保持参考合法组合全集")) {
            return false;
        }

        BatchSample sample; // 当前批次原始记录
        sample.batch = batchIndex + 1;
        sample.rounds = ROUNDS_PER_BATCH;
        sample.arrayTotalMicros = arrayTotalUs;
        sample.maskTotalMicros = maskTotalUs;
        sample.comparisons = maskResult.comparisons;
        sample.legalPairs = maskResult.pairs.size();
        samples.push_back(sample);

        std::cout << sample.batch << ',' << sample.rounds << ','
                  << sample.arrayTotalMicros << ',' << sample.maskTotalMicros
                  << ',' << sample.comparisons << ',' << sample.legalPairs
                  << '\n';
    }

    std::vector<double> arrayPerRound; // 每批折算的数组组每轮微秒样本
    std::vector<double> maskPerRound;  // 每批折算的掩码组每轮微秒样本
    arrayPerRound.reserve(samples.size());
    maskPerRound.reserve(samples.size());
    for (const BatchSample& sample : samples) { // sample：当前原始批次
        arrayPerRound.push_back(
            static_cast<double>(sample.arrayTotalMicros) /
            static_cast<double>(sample.rounds));
        maskPerRound.push_back(
            static_cast<double>(sample.maskTotalMicros) /
            static_cast<double>(sample.rounds));
    }

    const double arrayMean = mean(arrayPerRound);   // 数组组每轮算术平均微秒
    const double maskMean = mean(maskPerRound);     // 掩码组每轮算术平均微秒
    const double arrayMedian = median(arrayPerRound); // 数组组每轮中位微秒
    const double maskMedian = median(maskPerRound);   // 掩码组每轮中位微秒
    const double speedup =
        (maskMean > 0.0) ? (arrayMean / maskMean) : 0.0; // 数组均值除以掩码均值
    const std::uint64_t finalSink = g_timedSink;      // 最终防优化消费值

    std::cerr << std::fixed << std::setprecision(3);
    std::cerr << "摘要: 批数=" << BATCH_COUNT
              << ", 每批轮数=" << ROUNDS_PER_BATCH
              << ", 总轮数=" << (BATCH_COUNT * ROUNDS_PER_BATCH) << '\n';
    std::cerr << "摘要: 每轮比较数=" << expectedComparisons
              << ", 每轮合法组合数=" << samples.front().legalPairs
              << ", 防优化消费值=" << finalSink << '\n';
    std::cerr << "摘要: bool数组 每轮均值=" << arrayMean
              << "us, 中位数=" << arrayMedian
              << "us; 掩码 每轮均值=" << maskMean
              << "us, 中位数=" << maskMedian
              << "us; 加速比=" << speedup << '\n';
    std::cerr << "验证: 1000 轮分批配对中两组比较次数、完整合法组合集合"
                 "及结果消费均一致\n";
    return true;
}

} // namespace

int main() {
#ifdef B2_TEST_FORCE_FAILURE
    if (!require(false, "强制失败注入用于确认非零退出码")) {
        return 1;
    }
#endif

    const Graph loadedGraph = loadGraph(); // 正式加载的原图
    if (!verifyOriginalGraph(loadedGraph)) {
        return 1;
    }

    const Graph originalReferenceGraph = buildGraph(ORIGINAL_EDGES); // 独立参考原图
    GraphCheck originalCheck; // 原图的正式与参考结果
    if (!checkGraph("原图", loadedGraph, originalReferenceGraph, originalCheck)) {
        return 1;
    }
    if (!require(originalCheck.actual.singles.size() == 45u,
                 "原图单次路线数不是 45")) {
        return 1;
    }
    if (!require(originalCheck.actual.pairs.size() == 10u,
                 "原图两次方案数不是 10")) {
        return 1;
    }

    const NodeSequence taskSingleInput = {
        NORTH, STADIUM, CS, THIRD, SECOND, LIBRARY, DORM, FIRST,
        CLASSROOM, OFFICE, SOUTH
    }; // 任务书单次路线示例：0-4-5-6-7-9-10-8-11-12-1
    const NodeSequence taskSingle = normalizeDirection(taskSingleInput); // 规范化示例
    if (!require(containsSequence(originalCheck.actual.singles, taskSingle),
                 "任务书单次示例未出现在原图结果中")) {
        return 1;
    }

    const NodeSequence taskPairFirstInput = {
        WEST, LIBRARY, CS, THIRD, STADIUM, NORTH
    }; // 任务书两趟示例第一趟：2-9-5-6-4-0
    const NodeSequence taskPairSecondInput = {
        EAST, SECOND, DORM, FIRST, CLASSROOM, OFFICE, SOUTH
    }; // 任务书两趟示例第二趟：3-7-10-8-11-12-1
    const NodeSequence taskPairFirst = normalizeDirection(taskPairFirstInput);   // 规范化第一趟
    const NodeSequence taskPairSecond = normalizeDirection(taskPairSecondInput); // 规范化第二趟
    if (!require(containsSequence(originalCheck.actual.northPaths, taskPairFirst) &&
                     containsSequence(originalCheck.actual.otherPaths, taskPairSecond) &&
                     containsPair(originalCheck.actual.pairs,
                                  taskPairFirst, taskPairSecond),
                 "任务书两次示例未出现在规范化候选与配对中")) {
        return 1;
    }

    const std::vector<Edge> closedEdges = buildClosedRoadEdges(); // 关闭 4-6 的边表
    const Graph closedGraph = buildGraph(closedEdges);             // 封路测试图
    GraphCheck closedCheck; // 封路图的正式与参考结果
    if (!checkGraph("封路图(关闭4-6)", closedGraph, closedGraph, closedCheck)) {
        return 1;
    }
    if (!require(closedCheck.actual.singles.size() != 45u ||
                     closedCheck.actual.pairs.size() != 10u,
                 "封路图结果与原图没有变化")) {
        return 1;
    }

    const std::vector<Edge> noSolutionEdges = buildNoSolutionEdges(); // 孤立 12 的边表
    const Graph noSolutionGraph = buildGraph(noSolutionEdges);          // 无解测试图
    GraphCheck noSolutionCheck; // 无解图的正式与参考结果
    if (!checkGraph("无解图(孤立12办公楼)", noSolutionGraph,
                    noSolutionGraph, noSolutionCheck)) {
        return 1;
    }
    if (!require(noSolutionCheck.actual.singles.empty() &&
                     noSolutionCheck.actual.pairs.empty(),
                 "无解图仍得到单次路线或两次方案")) {
        return 1;
    }
    if (!require(noSolutionCheck.actual.comparisons > 0u,
                 "无解图未实际执行候选配对比较")) {
        return 1;
    }

    const Graph sameMaskGraph = buildGraph(SAME_MASK_EDGES); // 同掩码不同序列测试图
    GraphCheck sameMaskCheck; // 同掩码图的正式与参考结果
    if (!checkGraph("同掩码图", sameMaskGraph, sameMaskGraph, sameMaskCheck)) {
        return 1;
    }
    const NodeSequence sameMaskFirst = {
        NORTH, STADIUM, CS, THIRD, WEST
    }; // 北门到西门的第一种景点顺序
    const NodeSequence sameMaskSecond = {
        NORTH, CS, STADIUM, THIRD, WEST
    }; // 北门到西门的第二种景点顺序，顶点集合相同
    const NodeSequence sameMaskOther = {
        SOUTH, OFFICE, CLASSROOM, DORM, LIBRARY, SECOND, FIRST, EAST
    }; // 与上述两条共享掩码互补的另一趟
    const unsigned sharedMask = computeMask(sameMaskFirst); // 两条不同序列的公共掩码

    std::size_t sameMaskCount = 0u; // 共享同一掩码的北门候选数量
    for (const Path& path : sameMaskCheck.actual.northPaths) { // path：北门候选
        if (path.mask == sharedMask) {
            ++sameMaskCount;
        }
    }
    std::size_t sameMaskPairCount = 0u; // 使用该共享掩码形成的合法方案数
    for (const TourPair& pair : sameMaskCheck.actual.pairs) { // pair：合法方案
        if (pair.first.mask == sharedMask) {
            ++sameMaskPairCount;
        }
    }
    if (!require(sameMaskCount == 2u &&
                     containsSequence(sameMaskCheck.actual.northPaths, sameMaskFirst) &&
                     containsSequence(sameMaskCheck.actual.northPaths, sameMaskSecond) &&
                     sameMaskPairCount == 2u &&
                     containsPair(sameMaskCheck.actual.pairs,
                                  sameMaskFirst, sameMaskOther) &&
                     containsPair(sameMaskCheck.actual.pairs,
                                  sameMaskSecond, sameMaskOther),
                 "同掩码不同序列未分别保留或未分别配对")) {
        return 1;
    }

    const std::size_t originalDirectedSingles =
        originalCheck.actual.singles.size() * 2u; // 原图单次有向走法数
    const std::size_t originalDirectedPairs =
        originalCheck.actual.pairs.size() * 4u;   // 原图两次有向走法数

    std::cerr << "验证: 原图 13 顶点 23 边 度数和 46；单次 "
              << originalCheck.actual.singles.size() << " 条/"
              << originalDirectedSingles << " 有向；两次 "
              << originalCheck.actual.pairs.size() << " 组/"
              << originalDirectedPairs << " 有向；候选 "
              << originalCheck.actual.northPaths.size() << "+"
              << originalCheck.actual.otherPaths.size() << "，调用 "
              << originalCheck.actual.calls << "，比较 "
              << originalCheck.actual.comparisons << '\n';
    std::cerr << "验证: 封路图关闭 4-6：单次 "
              << closedCheck.actual.singles.size() << " 条/"
              << (closedCheck.actual.singles.size() * 2u) << " 有向；两次 "
              << closedCheck.actual.pairs.size() << " 组/"
              << (closedCheck.actual.pairs.size() * 4u) << " 有向；候选 "
              << closedCheck.actual.northPaths.size() << "+"
              << closedCheck.actual.otherPaths.size() << "，比较 "
              << closedCheck.actual.comparisons << '\n';
    std::cerr << "验证: 无解图孤立 12 办公楼：单次 0 条、两次 0 组；候选 "
              << noSolutionCheck.actual.northPaths.size() << "+"
              << noSolutionCheck.actual.otherPaths.size() << "，比较 "
              << noSolutionCheck.actual.comparisons << '\n';
    std::cerr << "验证: 同掩码图保留 2 条不同顺序候选并形成 2 组配对；"
                 "任务书单次与两次示例均命中\n";

    if (!runPairBenchmark(originalCheck.actual, originalCheck.reference)) {
        return 1;
    }
    return 0;
}
