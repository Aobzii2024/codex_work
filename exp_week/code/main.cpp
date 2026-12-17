#include "console.h"
#include <iostream>
#include <string_view>
#ifdef _WIN32
#include <windows.h>
#endif

// 无参数时进入菜单；--full-top 运行十亿取千并输出完整排名。用法错误返回 2。
int main(int argc, char* argv[]) {
#ifdef _WIN32
    SetConsoleCP(CP_UTF8);
    SetConsoleOutputCP(CP_UTF8);
#endif
    if (argc > 1) {
        if (argc == 2 && std::string_view(argv[1]) == "--full-top") {
            billion(true);
            return 0;
        }
        std::cerr << "用法：exp [--full-top]\n";
        return 2;
    }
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
