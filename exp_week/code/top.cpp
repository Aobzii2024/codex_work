#include "top.h"

#include <cmath>

// 功能：生成指定数量的 30 位样本，并完整执行流式 Top-K 筛选及降序整理。
// 参数：seed 为随机初始状态；n 为样本总数，必须非负；k 为保留数量，必须为正。
// 返回：容量为 k、含降序结果和替换统计的 TopK；参数非法时抛出 std::invalid_argument。
TopK<std::uint32_t> streamTop(std::uint32_t seed, int n, int k) {
    if (n < 0) {
        throw std::invalid_argument("streamTop 输入数量 n 不能为负数");
    }
    TopK<std::uint32_t> heap(k);  // 由构造函数统一校验 k 并预留候选空间

    for (int i = 0; i < n; ++i) {  // i 表示当前已读取的样本数量
        heap.offer(next30(seed));
    }
    heap.finish();
    return heap;
}

// Box–Muller 变换。每次取两个开区间样本，越界重抽，避免人为堆积满分。
unsigned normalScore(std::uint32_t& state) {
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
