#include "campus.h"

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string>
#include <stdexcept>
#include <utility>
#include <vector>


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

volatile std::uint64_t g_timedSink = 0;  // 保证每轮配对结果确实被使用

// ok 为检查结果。失败时以 message 提示首个错误，main 返回非零值。
static void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

// 由独立登记的无向边 edges 构造测试图并返回。
static Graph makeGraph(const std::vector<Edge>& edges) {
    Graph g;  // 在两端分别登记邻点
    for (const auto& [u,v] : edges) {
        g.adj[u].push_back(v);
        g.adj[v].push_back(u);
    }
    return g;
}

// 核对原图 g 的所有名称、双向邻接项和度数，失败时抛异常。
static void checkMap(const Graph& g) {
    const Graph expected = makeGraph(ORIGINAL_EDGES);  // 独立边表构建的原图
    const char* labels[] = {"北门","南门","西门","东门","体育场","计算机学科楼",
                            "三食堂","二食堂","一食堂","图书馆","宿舍楼","教学楼","办公楼"};
    std::size_t sum = 0;  // 度数和
    for (int u = 0; u < NODES; ++u) {
        require(names[u] && std::string(names[u]) == labels[u], "顶点名称错误");
        require(g.adj[u] == expected.adj[u], "原图邻接关系或顺序有误");
        sum += g.adj[u].size();
    }
    require(NODES == 13 && sum == 46, "原图规模错误");
}

struct Reference {
    std::vector<NodeSequence> singles, north, other;  // 参考单次解和两组候选
    std::vector<NodePair> pairs;                     // 参考配对
};

// 枚举 g 中以 path 为前缀的全部简单路径。seen 为访问数组，答案写入 ref。
// 仅按端点编号定向，不使用正式剪枝或掩码。
static void walk(const Graph& g, NodeSequence& path, bool seen[], Reference& ref) {
    const int u = path.back();  // 当前顶点
    if (path.front() < u && u < GATES) {
        if (std::count(seen + GATES, seen + NODES, true) == NODES - GATES)
            ref.singles.push_back(path);
        if (std::count(seen, seen + GATES, true) == 2) {
            auto& group = seen[NORTH] ? ref.north : ref.other;  // 按北门分组
            group.push_back(path);
        }
    }
    for (int v : g.adj[u]) {  // 下一站
        if (seen[v]) continue;
        seen[v] = true;
        path.push_back(v);
        walk(g,path,seen,ref);
        path.pop_back();
        seen[v] = false;
    }
}

// 返回 g 的参考全集。两条路线联合排序后必须恰为 0 到 12。
static Reference enumerate(const Graph& g) {
    Reference ref;
    for (int start = 0; start < GATES; ++start) {
        NodeSequence path{start};  // 每个起点独享回溯路径
        bool seen[NODES] = {};
        seen[start] = true;
        walk(g,path,seen,ref);
    }
    for (const auto& a : ref.north) {
        for (const auto& b : ref.other) {
            if (a.size() + b.size() != NODES) continue;
            NodeSequence both = a;  // 两趟连接后检查有无重复顶点
            both.insert(both.end(),b.begin(),b.end());
            std::sort(both.begin(),both.end());
            if (std::adjacent_find(both.begin(),both.end()) == both.end())
                ref.pairs.emplace_back(a,b);
        }
    }
    return ref;
}

// 对 g 上的每条 path 独立复算掩码，核对边、唯一性与端点，返回访问掩码。
static unsigned validate(const Graph& g, const Path& path) {
    unsigned mask = 0;  // 由实际序列重建
    int last = -1;      // 上一个顶点，负数表示尚未走第一步
    for (int v : path.nodes) {
        require(v >= 0 && v < NODES, "顶点越界");
        require((mask & (1u << v)) == 0, "路线重复经过顶点");
        if (last >= 0) {
            const auto& adj = g.adj[last];  // 上一站可达的邻点
            require(std::find(adj.begin(),adj.end(),v) != adj.end(), "路线经过了不存在的边");
        }
        mask |= 1u << v;
        last = v;
    }
    require(!path.nodes.empty() && path.nodes.front() < last && last < GATES, "端点或方向错误");
    require(mask == path.mask, "掩码与节点序列不同");
    return mask;
}

// 对 g 的配对结果 r 验证完整覆盖、互斥以及与 ref 相同的两趟顺序。
static void checkPairs(const Graph& g, const Result& r, const Reference& ref) {
    require(r.comparisons == ref.north.size()*ref.other.size(), "配对比较次数错误");
    std::vector<NodePair> pairs;  // 逐组提取序列，不使用掩码去重
    for (const auto& pair : r.pairs) {
        const unsigned a = validate(g,pair.first);
        const unsigned b = validate(g,pair.second);
        require((a & b) == 0 && (a | b) == ALL, "两趟重叠或漏点");
        pairs.emplace_back(pair.first.nodes,pair.second.nodes);
    }
    require(pairs == ref.pairs, "配对遗漏、重复或顺序不符");
}

// 在 g 上核对每条单次路线、两组候选和全部方案。s、p 为预期数量，返回实际结果。
static Result checkGraph(const Graph& g, std::size_t s, std::size_t p) {
    Result r = search(g);                // 正式 DFS 结果
    const Reference ref = enumerate(g);  // 遍历顺序相同，允许逐条核对
    const auto check = [&](const auto& paths, const auto& expected) {
        require(paths.size() == expected.size(), "路径数量不符");
        for (std::size_t i = 0; i < paths.size(); ++i) {
            validate(g,paths[i]);
            require(paths[i].nodes == expected[i], "路径序列不同");
        }
    };
    check(r.singles,ref.singles);
    check(r.northPaths,ref.north);
    check(r.otherPaths,ref.other);
    matchPairs(r);
    checkPairs(g,r,ref);
    require(r.singles.size() == s && r.pairs.size() == p && r.comparisons > 0, "回归数量不符");
    std::cerr << "单次 " << s << " 条，两次 " << p << " 组，比较 " << r.comparisons << " 次\n";
    return r;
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


// g 是原图，base 是已验证的候选。计时区只含配对与结果消费，输出每批原始值。
static void measure(const Graph& g, const Result& base) {
    const Reference ref = enumerate(g);
    Result array = base, mask = base;  // 两组各自复用结果空间
    measureRounds(1,false,array);
    measureRounds(1,true,mask);
    std::cout << "batch,rounds,bool_array_total_us,mask_total_us,comparisons_per_round,legal_pairs_per_round\n";
    for (int batch = 1; batch <= BATCH_COUNT; ++batch) {
        long long arrayUs = 0, maskUs = 0;  // 批次总微秒
        const bool maskFirst = batch % 2 == 0;  // 每批交替测量次序
        for (bool useMask : {maskFirst,!maskFirst}) {
            if (useMask) maskUs = measureRounds(ROUNDS_PER_BATCH,true,mask);
            else arrayUs = measureRounds(ROUNDS_PER_BATCH,false,array);
        }
        checkPairs(g,array,ref);
        checkPairs(g,mask,ref);
        require(arrayUs > 0 && maskUs > 0, "批次耗时无效");
        std::cout << batch << ',' << ROUNDS_PER_BATCH << ',' << arrayUs << ',' << maskUs
                  << ',' << mask.comparisons << ',' << mask.pairs.size() << '\n';
    }
    std::cerr << "每轮消费结果，逐批核对完整集合。校验值 " << g_timedSink << '\n';
}

// 无参数。验证四张图和任务书示例后计时，成功返回 0，失败返回 1。
int main() {
    try {
        const Graph g = loadGraph();  // 正式原图
        checkMap(g);
        const Result base = checkGraph(g,45,10);
        require(base.calls == 4744 && base.comparisons == 50344, "原图工作量错误");
        require(base.singles[5].nodes == NodeSequence{0,4,5,6,7,9,10,8,11,12,1}, "单次示例错误");
        require(base.pairs[5].first.nodes == NodeSequence{0,4,6,5,9,2} &&
                base.pairs[5].second.nodes == NodeSequence{1,12,11,8,10,7,3}, "两次示例错误");

        std::vector<Edge> closed, isolated;  // 两张变图都从原图独立删边
        for (const auto& [u,v] : ORIGINAL_EDGES) {
            if (!(u == STADIUM && v == THIRD)) closed.emplace_back(u,v);
            if (u != OFFICE && v != OFFICE) isolated.emplace_back(u,v);
        }
        checkGraph(makeGraph(closed),10,4);
        checkGraph(makeGraph(isolated),0,0);
        const Graph small = makeGraph(SAME_MASK_EDGES);  // 同集合不同顺序
        const Result same = checkGraph(small,0,2);
        const auto& a = same.pairs[0];  // 第一种顺序
        const auto& b = same.pairs[1];  // 第二种顺序
        require(a.first.mask == b.first.mask && a.first.nodes != b.first.nodes &&
                a.second.nodes == b.second.nodes, "同掩码的路径被合并");
        measure(g,base);
    } catch (const std::exception& error) {
        std::cerr << "[FAIL] " << error.what() << '\n';
        return 1;
    }
    return 0;
}
