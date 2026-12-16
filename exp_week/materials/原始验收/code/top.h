#ifndef TOP_H
#define TOP_H

#include <stdint.h>

using Key = uint32_t;                       // 竞赛用排名键，十亿题用原数值，都是越大越好
constexpr int PEOPLE = 10000;               // 考号从 1 到 10000
constexpr int PLACES = 10;                  // 竞赛录取人数
constexpr int KEEP = 1000;                  // 十亿题保留项数
constexpr int BILLION = 1000000000;         // 十亿题输入总数
constexpr uint32_t SEED = 42;               // 可复现实验的起始状态
constexpr unsigned ID_BITS = 16;            // 低半部留给考号，高半部留给分档
constexpr Key ID_MASK = (1u << ID_BITS) - 1; // 低 16 位全为 1，即 65535
static_assert(PEOPLE <= ID_MASK, "Exam number exceeds the low field");

// cents 是百分之一分的整数档，id 是考号。低位反向编号，使同分时小考号的键更大。
inline Key rankKey(unsigned cents, unsigned id) {
    return (cents << ID_BITS) | (ID_MASK - id);
}

// 从排名键 x 取回考号。先用掩码保留低位，再撤销反向编号。
inline unsigned ticket(Key x) { return ID_MASK - (x & ID_MASK); }
// 从排名键 x 丢弃低位，返回原分档，例如 9991 表示 99.91 分。
inline unsigned score(Key x) { return x >> ID_BITS; }

// 更新 state 并返回 15 位模拟样本。无符号运算按 2^32 回绕。
inline uint32_t next15(uint32_t *state) {
    *state = *state * 214013u + 2531011u;
    return (*state >> 16) & 32767u;
}

// 连续更新两次 state，按先高后低拼成一个 30 位样本。
inline Key next30(uint32_t *state) {
    const Key high = next15(state);         // 样本的高 15 位
    return (high << 15) | next15(state);
}

struct TopK {
    Key *data;       // 调用方分配的候选数组，最后直接用作降序输出
    int capacity;    // 要保留的名额 k，必须大于 0
    int used;        // 已占槽位数，满额前按到达顺序收集
    int replaced;    // 满额后淘汰堆顶的次数
};

// 将新键 x 送入候选集 h。满额后 data[0] 始终是入选者中最弱的一项。
void offer(TopK *h, Key x);
// 输入结束时对 h 中已有项降序整理。此后直接读 data，不再追加数据。
void finish(TopK *h);
// 从 seed 开始读取 n 项，out 至少有 KEEP 个槽，replaced 接收替换数。返回实际保留项数。
int streamTop(uint32_t seed, int n, Key *out, int *replaced);

#endif
