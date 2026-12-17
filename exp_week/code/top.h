#ifndef TOP_H
#define TOP_H

#include <cstdint>
#include <vector>

// 功能：统一表示 32 位无符号随机状态与 30 位样本，保证无符号运算按 2^32 回绕。
using uint32_t = std::uint32_t;

// 排名键与十亿题样本共用的键类型，数值越大表示越应优先保留。
using Key = uint32_t;

constexpr int PEOPLE = 10000;                     // 竞赛模拟考生总数，考号范围为 1 至 10000
constexpr int PLACES = 10;                        // 万人选十保留的录取名额数
constexpr int KEEP = 1000;                        // 十亿取千保留的最大项数量
constexpr int BILLION = 1000000000;               // 扩展题顺序读取的样本总数
constexpr uint32_t SEED = 42;                     // 可复现随机序列的固定初始状态
constexpr unsigned ID_BITS = 16;                  // 排名键低 16 位用于保存反向考号
constexpr Key ID_MASK = (Key{1} << ID_BITS) - 1;  // 低 16 位掩码，值为 65535

static_assert(sizeof(uint32_t) == 4, "随机状态必须为 32 位无符号整数");
static_assert(PEOPLE <= static_cast<int>(ID_MASK), "考生考号超出排名键低 16 位容量");

// 功能：将百分之一分成绩和考号编码成一个可直接比较大小的排名键。
// 参数：cents 为 0 至 10000 的成绩整数档；id 为 1 至 10000 的考号。
// 返回：高 16 位为成绩、低 16 位为反向考号的键；同分时考号越小，返回键越大。
inline Key rankKey(unsigned cents, unsigned id) {
    return (static_cast<Key>(cents) << ID_BITS) | (ID_MASK - static_cast<Key>(id));
}

// 功能：从排名键还原考生考号。
// 参数：key 为由 rankKey 生成的合法排名键。
// 返回：原来的考号，范围为 1 至 10000。
inline unsigned ticket(Key key) {
    return static_cast<unsigned>(ID_MASK - (key & ID_MASK));
}

// 功能：从排名键还原百分之一分制成绩。
// 参数：key 为由 rankKey 生成的合法排名键。
// 返回：成绩整数档，9991 表示 99.91 分。
inline unsigned score(Key key) {
    return static_cast<unsigned>(key >> ID_BITS);
}

// 功能：推进一次线性同余状态并取其中的 15 位作为样本。
// 参数：state 为输入输出参数，进入时是旧状态，返回时更新为下一状态。
// 返回：当前状态第 16 至 30 位组成的 15 位无符号数。
inline uint32_t next15(uint32_t& state) {
    state = state * 214013u + 2531011u;
    return (state >> 16) & 32767u;
}

// 功能：连续推进两次状态，按先高后低拼接成一个 30 位样本。
// 参数：state 为输入输出参数，返回时共推进两次线性同余状态。
// 返回：第一次 next15 作为高 15 位、第二次 next15 作为低 15 位组成的样本。
inline Key next30(uint32_t& state) {
    const Key high = next15(state);  // 先生成高 15 位
    const Key low = next15(state);   // 再生成低 15 位
    return (high << 15) | low;
}

// 候选小根堆及最终降序结果共用的数据结构。
// 堆不变式：data 第一次收满 K 项后，其前 K 项构成小根堆，data[0] 是当前入选下界；
// 后续只有严格大于 data[0] 的键才替换堆顶，并由 sink 恢复小根堆性质。
// 复杂度：N 项输入、K 个名额、R 次替换且 1<=K<=N 时，建堆 O(K)、筛选 O(N+R log K)、
// 原地整理 O(K log K)，总时间 O(N+R log K+K log K)，最坏 O(N log K+N)，候选空间 O(K)。
// 存储推导：十亿取千时 K 个 32 位键占 1000*4=4000 B，而全量 10^9 个键占 4,000,000,000 B；
// 该计算仅指候选元素本身，不含 vector 容器开销，也不含实验中两种算法共享的输入数组。
struct TopK {
    std::vector<Key> data;  // 候选区：收满后为小根堆，finish 后原地存放降序结果
    int capacity;           // 保留名额 K，必须大于 0
    int replaced = 0;       // 收满后以新键替换堆顶的累计次数

    // 功能：初始化容量为 k 的空候选集合并预留 k 个元素空间。
    // 参数：k 为要保留的名额数。
    // 返回：构造对象；k 小于等于 0 时抛出 std::invalid_argument。
    explicit TopK(int k);
};

// 功能：向候选集合送入一个新键，按流式策略维护当前最大的至多 K 项。
// 参数：heap 为已构造且尚未 finish 的候选集合；key 为新到达的键。
// 返回：无返回值。首次收满建堆为 O(K)，此后跳过为 O(1)，更优键替换为 O(1 + log K)。
void offer(TopK& heap, Key key);

// 功能：将候选集合原地整理为降序序列。
// 参数：heap 为已完成输入接收但尚未 finish 的候选集合。
// 返回：无返回值；时间复杂度 O(K log K)。空集合和单项安全返回；
//       调用后不得再 offer，除非重新初始化。
void finish(TopK& heap);

// 功能：从固定种子生成 n 个 30 位样本，并以容量 k 完成流式 Top-K 筛选和整理。
// 参数：seed 为初始随机状态；n 为待处理样本数，必须非负；k 为保留名额，必须为正。
// 返回：包含降序结果、capacity 和 replaced 统计的 TopK 对象；非法参数抛 invalid_argument。
TopK streamTop(uint32_t seed, int n, int k);

// 参数 state 为可更新的随机状态。返回截断正态成绩，单位为百分之一分。
unsigned normalScore(Key& state);

#endif
