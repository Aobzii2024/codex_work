#include "top.h"

#include <cmath>
#include <cstddef>
#include <stdexcept>

// 构造空候选区。k 是名额数，非正时拒绝构造。容量预留不会生成占位分数。
TopK::TopK(int k) : capacity(k) {
    if (k <= 0) {
        throw std::invalid_argument("TopK 保留名额 k 必须大于 0");
    }
    data.reserve(static_cast<std::size_t>(k));
}

// 在 data 的前 count 项中下沉 key。root 是空位，两个子树已成堆，原地修复。
static void sink(std::vector<Key>& data, std::size_t root, std::size_t count, Key key) {
    while (root < count / 2) {  // 非叶节点至少有左孩子
        std::size_t child = 2 * root + 1;  // 先选左孩子
        if (child + 1 < count && data[child + 1] < data[child]) {
            ++child;  // 有更小的右孩子，改选右侧
        }
        if (key <= data[child]) break;
        data[root] = data[child];  // 较小孩子上移，空位移到下一层
        root = child;
    }
    data[root] = key;
}

// 原地建堆。data 包含所有待排键，从最后一个非叶节点向根修复。
static void build(std::vector<Key>& data) {
    for (std::size_t i = data.size() / 2; i > 0; --i) {  // i-1 是当前父节点
        sink(data, i - 1, data.size(), data[i - 1]);
    }
}

// 功能：接收一个输入键，并在候选集合中维护当前最大的至多 K 项。
// 参数：heap 为候选集合，调用前须由 TopK 构造且尚未 finish；key 为新输入键。
// 返回：无返回值；heap.data 未满时追加，恰好收满时线性建堆，之后仅替换堆顶。
void offer(TopK& heap, Key key) {
    const auto limit = static_cast<std::size_t>(heap.capacity);  // 最多保留的键数
    if (heap.data.size() < limit) {
        heap.data.push_back(key);
        if (heap.data.size() == limit) build(heap.data);
    } else if (key > heap.data.front()) {  // 严格超过下界才换入
        sink(heap.data, 0, limit, key);
        ++heap.replaced;
    }
}

// 输入完毕后，将 heap 原地整理成降序。再次筛选须新建候选区。
void finish(TopK& heap) {
    auto& data = heap.data;  // 与筛选阶段共用同一数组
    if (data.size() < static_cast<std::size_t>(heap.capacity)) build(data);
    for (std::size_t n = data.size(); n > 1; --n) {  // n 是尚未排好的堆长
        const Key last = data[n - 1];  // 原末项稍后填回堆中
        data[n - 1] = data.front();    // 最小值排在有效区末尾
        sink(data, 0, n - 1, last);
    }
}

// 功能：生成指定数量的 30 位样本，并完整执行流式 Top-K 筛选及降序整理。
// 参数：seed 为随机初始状态；n 为样本总数，必须非负；k 为保留数量，必须为正。
// 返回：容量为 k、含降序结果和替换统计的 TopK；参数非法时抛出 std::invalid_argument。
TopK streamTop(uint32_t seed, int n, int k) {
    if (n < 0) {
        throw std::invalid_argument("streamTop 输入数量 n 不能为负数");
    }
    TopK heap(k);  // 由构造函数统一校验 k 并预留候选空间

    for (int i = 0; i < n; ++i) {  // i 表示当前已读取的样本数量
        offer(heap, next30(seed));
    }
    finish(heap);
    return heap;
}

// Box–Muller 变换。每次取两个开区间样本，越界重抽，避免人为堆积满分。
unsigned normalScore(Key& state) {
    constexpr double tau = 6.283185307179586;  // 一周的弧度数
    for (;;) {
        const double u = (next15(state) + 0.5) / 32768.0;  // 半径的随机输入，严格大于 0
        const double v = (next15(state) + 0.5) / 32768.0;  // 角度的随机输入
        const double z = std::sqrt(-2.0 * std::log(u)) * std::cos(tau * v);  // 标准正态样本
        const double mark = 60.0 + 12.0 * z;  // 截断前的位置参数 60，尺度参数 12
        if (mark >= 0.0 && mark <= 100.0)
            return static_cast<unsigned>(std::lround(mark * 100.0));
    }
}
