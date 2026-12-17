#ifndef CONSOLE_H
#define CONSOLE_H

#include <chrono>

// 统一使用单调时钟，系统时间调整不会改变计时区间。
using Clock = std::chrono::steady_clock;

// start 为区间起点，返回从起点到当前的微秒数。
inline double micros(Clock::time_point start) {
    return std::chrono::duration<double, std::micro>(Clock::now() - start).count();
}

// 无参数。显示菜单并读入选择，返回 0 至 5，EOF 返回 0，读取故障返回 -1。
int choice();
// 无参数、无返回值。模拟竞赛，展示前十名。
void contest();
// 处理十亿项。showAll 为真时逐项输出完整排名，否则只展示前三项和末三项。
void billion(bool showAll = false);
// 无参数、无返回值。展示全部单次路线和搜索统计。
void showSingles();
// 无参数、无返回值。展示全部两次方案及搜索和配对统计。
void showPairs();
// 无参数、无返回值。展示校园图各顶点的邻接表和规模。
void showGraph();

#endif
