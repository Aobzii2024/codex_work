#include "console.h"
#include <stdio.h>

// 考号按生成顺序分配。每产生一份成绩就更新候选堆。
void contest() {
    Key best[PLACES];                        // 只保存十名候选
    TopK heap = {best, PLACES, 0, 0};        // 初始人数和替换次数均为零
    uint32_t state = SEED;                   // 伪随机状态，便于复现实验
    const double start = micros();           // 生成前开始计时
    for (unsigned id = 1; id <= PEOPLE; ++id) {
        const unsigned cents = next15(&state) % 10001u;  // 0 至 10000，单位为百分之一分
        offer(&heap, rankKey(cents, id));
    }
    finish(&heap);
    const double elapsed = micros() - start; // 生成、筛选与整理，不含打印
    const int compared = PEOPLE - PLACES;    // 满额后的比较次数
    printf("\n  A2   %d 人选 %d 人   /   小根堆   /   随机种子 %u\n", PEOPLE, PLACES, SEED);
    printf("  生成、筛选与整理 %.2f 微秒    候选数组 %zu 字节\n", elapsed, sizeof(best));
    printf("  满额后比较 %d 次    堆顶替换 %d 次    直接跳过 %d 人\n\n",
           compared, heap.replaced, compared - heap.replaced);
    puts("  名次    考号       分数      同分按考号升序");
    for (int i = 0; i < PLACES; ++i) {    // i 为录取下标
        const unsigned mark = score(best[i]);   // 成绩按整数和两位小数分别打印
        printf("  %3d    %05u     %3u.%02u\n", i + 1, ticket(best[i]), mark / 100, mark % 100);
    }
}

// 每五项输出一行，重复的数按出现次数保留。
void billion() {
    Key best[KEEP];     // 堆与最终降序结果共用一块空间
    int replaced;       // 满额后替换次数
    printf("\n  A2 扩展   正在生成 %d 项，种子 %u，保留最大的 %d 项……\n", BILLION, SEED, KEEP);
    fflush(stdout);
    const double start = micros();                      // 生成前时间戳
    const int n = streamTop(SEED, BILLION, best, &replaced); // 实际输出数
    const double ms = (micros() - start) / 1000;        // 含最终整理的毫秒数
    int distinct = 1;                                   // 不同数值个数
    for (int i = 1; i < n; ++i) {                       // i 指向相邻两项中的后者
        if (best[i - 1] != best[i]) ++distinct;
    }
    for (int i = 0; i < n; ++i) {                       // i 为降序输出下标
        if (i % 5 == 0) printf("  %4d |", i + 1);
        printf(" %10u", best[i]);
        if (i % 5 == 4 || i + 1 == n) putchar('\n');
    }
    printf("\n  已处理 %d 项    最大值 %u    第 %d 大 %u\n", BILLION, best[0], n, best[n-1]);
    printf("  不同值 %d 个    堆顶替换 %d 次    候选数组 %zu 字节\n", distinct, replaced, sizeof(best));
    printf("  生成、筛选和降序整理合计 %.3f 毫秒，显示另计。\n", ms);
}
