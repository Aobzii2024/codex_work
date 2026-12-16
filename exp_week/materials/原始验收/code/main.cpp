#include "console.h"
#include <stdio.h>

// 菜单只选择功能，数据由程序生成。
static void menu() {
    puts("\n  A2  竞赛录取                     B2  游览校园");
    puts("  [1] 万人选十 / 小根堆            [3] 全部单次路线");
    puts("  [2] 十亿取千 / 逐项输出          [4] 全部两次方案");
    puts("  [0] 退出                         [5] 查看邻接表");
    puts("                                   [6] 推荐行程与统计");
    printf("\n  请输入 0 至 6 > ");
    fflush(stdout);
}

// 设置 Windows 控制台编码，循环执行所选功能。
int main() {
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
    puts("\n  算法与数据结构设计    /    B240403    卜浩然    B24040307");
    puts("  指导教师  柯昌博        南京邮电大学    计算机科学与技术系");
    for (;;) {
        menu();
        char key;  // 只读取菜单编号，跳过换行和空格
        if (scanf(" %c", &key) != 1 || key == '0') break;
        const int action = key - '0';  // 数字字符转菜单编号
        if (action == 1) contest();
        else if (action == 2) billion();
        else if (action >= 3 && action <= 6 && !campus(action)) return 1;
    }
    puts("\n  已退出。");
    return 0;
}
