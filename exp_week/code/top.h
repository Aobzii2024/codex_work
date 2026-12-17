#ifndef TOP_H
#define TOP_H

#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

constexpr int PEOPLE = 10000;       // 考号范围为 1 至 10000
constexpr int PLACES = 10;          // 万人选十的录取名额
constexpr int KEEP = 1000;          // 十亿取千的保留数量
constexpr int BILLION = 1000000000; // 扩展题的样本总数
constexpr std::uint32_t SEED = 42;  // 随机序列的初始状态

// 比较考生时先看成绩，同分才比较考号。ranksAhead(a, b) 表示 a 严格排在 b 前面。
struct Candidate {
    unsigned id;          // 考号
    unsigned scoreCents;  // 成绩，9518 表示 95.18 分
};

inline bool ranksAhead(const Candidate& a, const Candidate& b) {
    if (a.scoreCents != b.scoreCents) return a.scoreCents > b.scoreCents;
    return a.id < b.id;
}

// 十亿取千直接比较整数，重复值各占一个名额。
inline bool ranksAhead(std::uint32_t a, std::uint32_t b) {
    return a > b;
}

// 功能：推进一次线性同余状态并取其中的 15 位作为样本。
// 参数：state 为输入输出参数，进入时是旧状态，返回时更新为下一状态。
// 返回：当前状态第 16 至 30 位组成的 15 位无符号数。
inline std::uint32_t next15(std::uint32_t& state) {
    state = state * 214013u + 2531011u;
    return (state >> 16) & 32767u;
}

// 功能：连续推进两次状态，按先高后低拼接成一个 30 位样本。
// 参数：state 为输入输出参数，返回时共推进两次线性同余状态。
// 返回：第一次 next15 作为高 15 位、第二次 next15 作为低 15 位组成的样本。
inline std::uint32_t next30(std::uint32_t& state) {
    const std::uint32_t high = next15(state);  // 先生成高 15 位
    const std::uint32_t low = next15(state);   // 再生成低 15 位
    return (high << 15) | low;
}

// 两题共用小根堆。收满后，堆顶是当前入选的最后一名。
// 对 N 项输入、K 个名额和 R 次替换，1 <= K <= N 时，建堆 O(K)，
// 扫描及替换 O(N + R log K)，原地整理 O(K log K)，候选空间 O(K)。
template<typename T>
struct TopK {
    std::vector<T> data;  // 收满后为堆，整理后按优先顺序排列
    int capacity;          // 保留名额
    int replaced = 0;      // 建堆后实际替换堆顶的次数

    // 预留 k 项空间。名额非正时拒绝构造。
    explicit TopK(int k) : capacity(k) {
        if (k <= 0) throw std::invalid_argument("TopK 保留名额 k 必须大于 0");
        data.reserve(static_cast<std::size_t>(k));
    }

    // 接收一项，恰好收满时建堆。此后只有排在末位之前的项才能入选。
    void offer(T item) {
        const auto limit = static_cast<std::size_t>(capacity);
        if (data.size() < limit) {
            data.push_back(item);
            if (data.size() == limit) build();
        } else if (ranksAhead(item, data.front())) {
            sink(0, limit, item);
            ++replaced;
        }
    }

    // 输入结束后调用一次。将每轮末位放到有效区末尾，逐步得到最终顺序。
    void finish() {
        if (data.size() < static_cast<std::size_t>(capacity)) build();
        for (std::size_t n = data.size(); n > 1; --n) {
            const T last = data[n - 1];  // 先保存原末项，用它填补堆顶空位
            data[n - 1] = data.front();
            sink(0, n - 1, last);
        }
    }

private:
    // 从最后一个非叶结点向根调整，确保每次下沉时两个子树都已成堆。
    void build() {
        for (std::size_t i = data.size() / 2; i > 0; --i) {
            sink(i - 1, data.size(), data[i - 1]);
        }
    }

    // 在前 count 项中从空位 root 向下找位置。item 按值传入，移动孩子时不会被覆盖。
    void sink(std::size_t root, std::size_t count, T item) {
        while (root < count / 2) {  // 至少有一个孩子
            std::size_t child = 2 * root + 1;
            if (child + 1 < count && ranksAhead(data[child], data[child + 1])) {
                ++child;  // 左孩子更靠前，选排名靠后的右孩子
            }
            if (!ranksAhead(item, data[child])) break;
            data[root] = data[child];  // 较后者上移，空位下移
            root = child;
        }
        data[root] = item;
    }
};

// 从 seed 开始生成 n 个 30 位样本，返回最大的 k 项及替换次数。
// n 不能为负，k 必须为正。1000 个 32 位整数本身占 4000 字节。
TopK<std::uint32_t> streamTop(std::uint32_t seed, int n, int k);

// 参数 state 为可更新的随机状态。返回截断正态成绩，单位为百分之一分。
unsigned normalScore(std::uint32_t& state);

#endif
