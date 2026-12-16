#include "campus.h"
#include "console.h"
#include <stdio.h>

struct Display {
    int mode;                 // 3、4 为全列，6 为推荐
    int singles, pairs;       // 已经过回调的单次路线和两次方案数
    int first, second;        // 推荐路线编号和方案编号，0 表示还未取得
    Path shortTrip;           // 中间门最少的单次路线
    Path a, b;                // 景点数差最小的两趟
};

// 按行进顺序打印路径 p。
static void printPath(const Path *p) {
    for (int i = 0; i < p->len; ++i) {   // i 是行进位置
        if (i) printf(" → ");
        printf("%s", names[p->node[i]]);
    }
    putchar('\n');
}

// v 指向 Display。九景点固定，比较路径 p 的顶点数等价于比较途经门数。
static void single(const Path *p, void *v) {
    Display *d = (Display *)v;   // 本轮展示状态
    ++d->singles;
    if (!d->first || p->len < d->shortTrip.len) {
        d->shortTrip = *p;
        d->first = d->singles;
    }
    if (d->mode == 3) {
        printf("  路线 %02d   ", d->singles);
        printPath(p);
    }
}

// a、b 是两趟路线，返回景点数之差的绝对值。各自都含两门，差值中抵消。
static int gap(const Path *a, const Path *b) {
    return a->len > b->len ? a->len - b->len : b->len - a->len;
}

// v 指向 Display。用 a、b 的景点数差决定推荐，平局保留首个。
static void pair(const Path *a, const Path *b, void *v) {
    Display *d = (Display *)v;   // 本轮展示状态
    ++d->pairs;
    if (!d->second || gap(a, b) < gap(&d->a, &d->b)) {
        d->a = *a;
        d->b = *b;
        d->second = d->pairs;
    }
    if (d->mode == 4) {
        printf("  方案 %02d   第一次  ", d->pairs);
        printPath(a);
        printf("            第二次  ");
        printPath(b);
    }
}

// 逐点打印邻接表 g，edges 为无向边数。
static void showGraph(const Graph *g, int edges) {
    int sum = 0;                         // 各行度数和，用于核对无向边数
    for (int i = 0; i < NODES; ++i) {    // i 是当前节点
        printf("  %02d  度 %d  %s  / ", i, g->degree[i], names[i]);
        for (int j = 0; j < g->degree[i]; ++j) {  // j 是行内位置
            const int u = g->adj[i][j];           // 相邻节点
            printf(" %s", names[u]);
        }
        sum += g->degree[i];
        putchar('\n');
    }
    printf("\n  %d 个顶点    %d 条无向边    度数和 %d\n", NODES, edges, sum);
}

// 根据 c 的分类汇总和 d 中的最优记录解释推荐，图中没有道路长度。
static void summary(const Counts *c, const Display *d) {
    if (d->mode == 3 || d->mode == 6) {
        printf("\n  单次 %d 条，方向分别计数。按途中经过的门数分组\n", c->singles);
        printf("  0 座  %d 条      1 座  %d 条      2 座  %d 条\n", c->middle[0], c->middle[1], c->middle[2]);
        for (int i = 0; i < GATES - 1; ++i) {         // i 是较小的门号
            for (int j = i + 1; j < GATES; ++j)       // j 是较大的门号
                printf("  %s与%s %d 条  ", names[i], names[j], c->groups[i][j]);
            putchar('\n');
        }
        if (d->first) {
            printf("  途经门最少的路线之一  #%02d\n  ", d->first);
            printPath(&d->shortTrip);
        }
    }
    if (d->mode == 4 || d->mode == 6) {
        printf("\n  两次 %d 个方案，方向分别计数，两趟互换只计一次。\n", c->pairs);
        printf("  候选 %d 条（双向 %d）    存入 %d 条    查桶 %d 次    命中 %d 对\n",
               c->candidates, 2*c->candidates, c->stored, c->probes, c->hits);
        for (int i = 0; i <= SIGHTS / 2; ++i) {   // i 为较少一趟的景点数
            if (c->split[i]) printf("  %d + %d  共 %d 个    ", i, SIGHTS - i, c->split[i]);
        }
        if (d->second) {
            printf("\n  景点数最均衡的方案之一  #%02d    相差 %d 个景点\n  ", d->second, gap(&d->a, &d->b));
            printPath(&d->a);
            printf("  ");
            printPath(&d->b);
        }
        puts("  原图未标距离。这里按景点数推荐，不能据此判断步行距离。");
    }
}

// 根据菜单编号显示校园信息，搜索失败返回 false。
bool campus(int mode) {
    Graph g;                                // 由原图边表构建的邻接表
    const int edges = loadGraph(&g);         // 边表长度
    Display d = {};                         // 清除前一次展示状态
    d.mode = mode;
    puts("\n  B2   游览校园    /    四座门，九个景点\n");
    if (mode == 5) {
        showGraph(&g, edges);
        return true;
    }
    const Visit v = {single, pair, nullptr, &d}; // 输出策略
    Counts c;                               // 搜索过程的真实计数
    if (!solve(&g, &v, &c) || c.singles != d.singles || c.pairs != d.pairs) {
        fputs("搜索未完成，不能使用本轮结果。\n", stderr);
        return false;
    }
    summary(&c, &d);
    return true;
}
