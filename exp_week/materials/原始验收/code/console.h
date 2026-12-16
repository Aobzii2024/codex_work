#ifndef CONSOLE_H
#define CONSOLE_H

#include "top.h"
#include <windows.h>

// 单调计时，返回从性能计数器起点到当前的微秒数。仅比较两次调用的差。
inline double micros() {
    static LARGE_INTEGER freq = {};  // 缓存每秒计数，单线程使用
    LARGE_INTEGER tick;              // 当前计数
    if (!freq.QuadPart) QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&tick);
    return static_cast<double>(tick.QuadPart) * 1e6 / static_cast<double>(freq.QuadPart);
}

// 自动生成一万份成绩并打印前十名。
void contest();
// 逐项生成十亿个数，打印前千项和耗时。
void billion();
// mode 为 3 至 6，分别显示单次、两次、邻接表和推荐。搜索成功返回 true。
bool campus(int mode);

#endif
