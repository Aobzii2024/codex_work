#include "campus.h"
#include <stdlib.h>

const char *const names[NODES] = {
    "北门", "南门", "西门", "东门", "体育场", "计算机学科楼", "三食堂",
    "二食堂", "一食堂", "图书馆", "宿舍楼", "教学楼", "办公楼"
};

// 按任务书 image5.png 由北向南录入，每条边只写一次。
static const uint8_t edges[][2] = {
    {NORTH, STADIUM}, {NORTH, CS}, {STADIUM, CS}, {STADIUM, THIRD},
    {CS, WEST}, {CS, THIRD}, {CS, LIBRARY}, {THIRD, EAST}, {THIRD, SECOND},
    {EAST, SECOND}, {WEST, LIBRARY}, {WEST, CLASSROOM}, {LIBRARY, SECOND},
    {LIBRARY, DORM}, {LIBRARY, CLASSROOM}, {SECOND, DORM}, {DORM, CLASSROOM},
    {DORM, FIRST}, {CLASSROOM, OFFICE}, {CLASSROOM, SOUTH}, {CLASSROOM, FIRST},
    {OFFICE, SOUTH}, {FIRST, SOUTH}
};

// 双向登记端点，避免把无向道路当成单行线。
int loadGraph(Graph *g) {
    *g = {};
    const int count = sizeof(edges) / sizeof(edges[0]);  // 表中的无向边数
    for (int i = 0; i < count; ++i) {                    // i 为边号
        const uint8_t u = edges[i][0], v = edges[i][1];  // 道路两端
        g->adj[u][g->degree[u]++] = v;
        g->adj[v][g->degree[v]++] = u;
    }
    return count;
}

struct Link {
    Path path;       // 从北门到另一门的完整候选，保留行走顺序
    int next;        // 同桶上一条记录的下标加一，0 表示结束
};

struct Search {
    const Graph *graph;            // 只读邻接表
    const Visit *visit;            // 逐条输出或收集结果的接口
    Counts *count;                 // 本次遍历的统计
    Path path;                     // 共用回溯栈，长度标记当前前缀
    int head[GATES][1 << SIGHTS];  // 按北门的搭档门和九位景点集合组织链表
    Link *links;                   // 动态数组，链表使用下标以允许扩容
    int capacity;                  // 已分配的记录槽位数
};

// 传入有向路径 p，返回反向副本，i 为反向写入位置。
static Path reversed(const Path *p) {
    Path back = {};   // 反向行进的结果
    back.len = p->len;
    for (int i = 0; i < p->len; ++i) back.node[i] = p->node[p->len - 1 - i];
    return back;
}

// s 中当前北门路线挂入 entry 指向的桶。失败保留旧指针供外层释放，返回 false。
static bool store(Search *s, int *entry) {
    const int index = s->count->stored;       // 新记录的零基下标
    if (index == s->capacity) {
        const int size = index ? index * 2 : 64;  // 本图最多 3 * sum(P(9,i)) 条北门路线
        Link *more = (Link *)realloc(s->links, sizeof(Link) * size); // 扩容后的首址
        if (!more) return false;
        s->links = more;
        s->capacity = size;
    }
    s->links[index] = {s->path, *entry};
    *entry = ++s->count->stored;
    return true;
}

// 记录一对互补的无向路径 a、b。s 保存统计与回调，两个方向分别独立选择。
static void emitPair(Search *s, const Path *a, const Path *b) {
    const int small = (a->len < b->len ? a->len : b->len) - 2;  // 较少的一趟去掉两门
    ++s->count->hits;
    s->count->pairs += 4;
    s->count->split[small] += 4;
    if (!s->visit->pair) return;
    const Path ra = reversed(a), rb = reversed(b);  // 两条路线的逆序
    void *ctx = s->visit->ctx;                       // 传给调用方的状态
    s->visit->pair(a, b, ctx);
    s->visit->pair(a, &rb, ctx);
    s->visit->pair(&ra, b, ctx);
    s->visit->pair(&ra, &rb, ctx);
}

// s 中的首个门到门前缀由 start 走到 end，seen 包含两端。索引失败返回 false。
static bool match(Search *s, int start, int end, unsigned seen) {
    ++s->count->candidates;
    if (s->visit->candidate) s->visit->candidate(&s->path, s->visit->ctx);
    if (start == NORTH) return store(s, &s->head[end][seen >> GATES]);

    // 从 1、2、3 中去掉这两门，余下的门恰好与北门配对。1+2+3=6。
    const int other = SOUTH + WEST + EAST - start - end;   // 缺少的非北门
    const unsigned missing = (SPOTS & ~seen) >> GATES;     // 其余九位景点集合
    ++s->count->probes;
    int link = s->head[other][missing];                    // 桶内当前记录的编号
    while (link) {
        const Link *item = &s->links[link - 1];            // 保留同集合的不同顺序
        emitPair(s, &item->path, &s->path);
        link = item->next;
    }
    return true;
}

// s 为本轮状态，seen 是当前路径的位集，gates 是已经走过的门数。失败返回 false。
static bool walk(Search *s, unsigned seen, int gates) {
    ++s->count->calls;
    Path *p = &s->path;                           // 栈中只读取有效前缀
    const int start = p->node[0];                 // 固定入口
    const int u = p->node[p->len - 1];            // 刚到达的顶点
    if (u < GATES && u > start) {
        // 第一次到另一座门即可作为两趟候选。单次搜索仍可穿过这座门。
        if (gates == 2 && !match(s, start, u, seen)) return false;
        if ((seen & SPOTS) == SPOTS) {
            s->count->singles += 2;
            s->count->groups[start][u] += 2;
            s->count->middle[gates - 2] += 2;
            if (s->visit->single) {
                const Path back = reversed(p);    // 无向图上的另一行进方向
                s->visit->single(p, s->visit->ctx);
                s->visit->single(&back, s->visit->ctx);
            }
        }
    }
    // 只把编号更大的门当终点。它们都访问过时，继续延长不会再产生新解。
    if (((DOORS & ~seen) >> (start + 1)) == 0) return true;
    for (int i = 0; i < s->graph->degree[u]; ++i) {  // i 为邻接表下标
        const uint8_t v = s->graph->adj[u][i];       // 待扩展邻点
        const unsigned bit = 1u << v;                // 在访问集合中的位置
        if (seen & bit) continue;
        p->node[p->len++] = v;
        const bool ok = walk(s, seen | bit, gates + (v < GATES)); // 子树执行状态
        --p->len;                                    // 兄弟分支复用原前缀
        if (!ok) return false;
    }
    return true;
}

// 先枚举北门起点建立索引，再处理南门、西门。东门编号最大，只需反向恢复。
bool solve(const Graph *g, const Visit *v, Counts *c) {
    *c = {};
    Search s = {};                       // 每次运行独立，避免上轮计数和桶头残留
    s.graph = g;
    s.visit = v;
    s.count = c;
    bool ok = true;                      // 任一分支失败则放弃本轮统计
    for (uint8_t start = 0; start < GATES - 1 && ok; ++start) { // 小编号入口
        s.path.node[0] = start;
        s.path.len = 1;
        ok = walk(&s, 1u << start, 1);
    }
    free(s.links);
    return ok;
}
