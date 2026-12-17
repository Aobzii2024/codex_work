#include "console.h"
#include "top.h"
#include <algorithm>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

// 整行解析一个整数。无参数，返回菜单号，正常 EOF 返回 0，设备故障返回 -1。
int choice() {
    std::cout << "\n  A2 竞赛录取                   B2 游览校园\n"
              << "  [1] 万人选十                  [3] 单次游览\n"
              << "  [2] 十亿取千                  [4] 两次游览\n"
              << "  [0] 退出                      [5] 邻接表\n";
    for (;;) {
        std::cout << "\n  请输入 0 至 5 > " << std::flush;
        std::string line;  // 本次输入的完整一行
        if (!std::getline(std::cin, line)) {
            if (std::cin.eof() && !std::cin.bad()) return 0;
            std::cerr << "\n  读取输入失败。\n";
            return -1;
        }
        std::istringstream input(line);  // 仅解析本行，坏输入不影响后续行
        int action = 0;                 // 待验证的菜单编号
        char extra = 0;                 // 整数后的首个非空白字符
        if ((input >> action) && !(input >> extra) && action >= 0 && action <= 5)
            return action;
        std::cout << "  输入无效，请只输入一个 0 至 5 的整数。\n";
    }
}

// 输出本轮统计。heap 为已完成的候选，n 为处理量，elapsed 为微秒数。无返回值。
template<typename T>
static void summary(const TopK<T>& heap, int n, double elapsed) {
    // 名单还要检查同分考号，整数序列允许相邻值相等。
    const bool descending = std::is_sorted(heap.data.begin(), heap.data.end(),
        [](const T& a, const T& b) { return ranksAhead(a, b); });
    std::ostringstream line;  // 在局部流内控制精度，避免影响下一项菜单
    line << "\n  已处理 " << n << " 项    保留 " << heap.data.size()
         << " 项    堆顶替换 " << heap.replaced << " 次\n"
         << "  计算耗时 " << std::fixed << std::setprecision(2) << elapsed
         << " 微秒    降序检查" << (descending ? "通过" : "失败") << '\n';
    std::cout << line.str();
}

// 无参数、无返回值。按考号依次生成成绩，计时覆盖生成、筛选与整理。
void contest() {
    std::cout << "\n  A2 万人选十  截断正态  种子 " << SEED << "\n"
              << "  成绩从高到低，同分时考号小者优先。\n"
              << "  正在生成并筛选成绩，请稍候。\n" << std::flush;
    TopK<Candidate> heap(PLACES);  // 前十名使用的候选堆
    std::uint32_t state = SEED;    // 本次模拟的随机状态
    const auto start = Clock::now();  // 成绩生成之前的时刻
    for (unsigned id = 1; id <= PEOPLE; ++id) {  // id 为当前考号
        heap.offer(Candidate{id, normalScore(state)});
    }
    heap.finish();
    const double elapsed = micros(start);  // 在格式化与输出前结束计时
    std::cout << "\n  名次    考号       分数\n";
    std::ostringstream row;  // 整张名单共用局部流，格式不影响别的菜单
    int place = 0;  // 已输出的名次
    for (const Candidate& candidate : heap.data) {
        const unsigned mark = candidate.scoreCents;  // 分开打印整数和小数
        row << "  " << std::setw(3) << ++place << "    " << std::setfill('0')
            << std::setw(5) << candidate.id << "     " << std::setfill(' ')
            << std::setw(3) << mark / 100 << '.' << std::setfill('0')
            << std::setw(2) << mark % 100 << std::setfill(' ') << '\n';
    }
    std::cout << row.str();
    summary(heap, PEOPLE, elapsed);
}

// 先完整筛选并排序，再根据 showAll 决定展示范围。输出耗时不计入算法时间。
void billion(bool showAll) {
    std::cout << "\n  A2 十亿取千    种子 " << SEED << "\n"
              << "  正在生成并筛选十亿项，请稍候。\n" << std::flush;
    const auto start = Clock::now();  // 开始生成数据
    const auto heap = streamTop(SEED, BILLION, KEEP);  // 已按降序整理的前千项
    const double elapsed = micros(start);  // 仅计生成、筛选和整理
    const auto& values = heap.data;
    if (showAll) {
        std::cout << "\n  名次           数值\n";
        for (std::size_t i = 0; i < values.size(); ++i) {
            std::cout << "  " << std::setw(4) << i + 1 << "     " << values[i] << '\n';
        }
    } else {
        std::cout << "\n  前三项    " << values[0] << "  " << values[1] << "  " << values[2]
                  << "\n  末三项    " << values[KEEP - 3] << "  " << values[KEEP - 2]
                  << "  " << values[KEEP - 1] << '\n';
    }
    summary(heap, BILLION, elapsed);
}
