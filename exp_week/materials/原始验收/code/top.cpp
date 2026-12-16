#include "top.h"

// a 是堆数组，n 是有效长度。把 x 从空位 root 向下放到合适的位置。
static void sink(Key *a, int root, int n, Key x) {
    while (root < n / 2) {  // 下标从 0 开始，只有前 n/2 个节点有孩子
        int child = 2 * root + 1;  // 先找左孩子，再判断右孩子是否存在且更小
        if (child + 1 < n && a[child + 1] < a[child]) ++child;
        if (x <= a[child]) break;  // x 已经不大于两个孩子，可以在此落位
        a[root] = a[child];        // 小孩子上移，空位随之下移
        root = child;
    }
    a[root] = x;
}

// 对 a 的前 n 项建小根堆。i 从最后一个有孩子的节点回到根。
static void build(Key *a, int n) {
    for (int i = n / 2 - 1; i >= 0; --i) sink(a, i, n, a[i]);
}

// h 保存当前候选，x 是新到的一项。先收满名额，再只处理能提高门槛的项。
void offer(TopK *h, Key x) {
    if (h->used < h->capacity) {
        h->data[h->used] = x;
        ++h->used;
        if (h->used == h->capacity) build(h->data, h->used);
        return;
    }
    if (x <= h->data[0]) return;  // 已有 k 项不小于 x，保留它们即可
    sink(h->data, 0, h->used, x);
    ++h->replaced;
}

// 把 h 原地排成降序。人数不足名额时，offer 还没有建堆，先补做一次。
void finish(TopK *h) {
    Key *a = h->data;                         // 和筛选共用同一块空间
    if (h->used < h->capacity) build(a, h->used);
    for (int end = h->used - 1; end > 0; --end) { // end 是本轮最小值的最终位置
        const Key last = a[end];              // 先保留尾项，用来填根部的空位
        a[end] = a[0];
        sink(a, 0, end, last);                // 已确定的尾部不再参与下沉
    }
}

// 用 seed 生成 n 项，out 存最大的 KEEP 项，replaced 记录替换数。返回实际保留项数。
int streamTop(uint32_t seed, int n, Key *out, int *replaced) {
    TopK heap = {out, KEEP, 0, 0};             // 当前输入流的候选集
    for (int i = 0; i < n; ++i) {             // i 表示此前已经读过多少项
        offer(&heap, next30(&seed));
    }
    finish(&heap);
    *replaced = heap.replaced;
    return heap.used;
}
