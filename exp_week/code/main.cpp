#include "console.h"
#include <iostream>
#ifdef _WIN32
#include <windows.h>
#endif

// 程序入口。无参数，正常退出返回 0，输入设备故障返回 1。
int main() {
#ifdef _WIN32
    SetConsoleCP(CP_UTF8);
    SetConsoleOutputCP(CP_UTF8);
#endif
    std::cout << "\n  算法与数据结构设计    /    B240403    卜浩然    B24040307\n"
              << "  指导教师  柯昌博        南京邮电大学    计算机科学与技术系\n";
    for (;;) {
        switch (choice()) {
            case 1: contest(); break;
            case 2: billion(); break;
            case 3: showSingles(); break;
            case 4: showPairs(); break;
            case 5: showGraph(); break;
            case 0: std::cout << "\n  已退出。\n"; return 0;
            default: return 1;  // choice 已报告读取故障
        }
    }
}
