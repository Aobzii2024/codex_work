#include "top.h"

#include <cstddef>
#include <stdexcept>

// 功能：构造指定容量的空候选集合，并预分配恰好足够的候选元素空间。
// 参数：k 为保留名额数，必须大于 0。
// 返回：不返回；参数非法时抛出 std::invalid_argument。
TopK::TopK(int k) : data(), capacity(k), replaced(0) {
    if (k <= 0) {
        throw std::invalid_argument("TopK 保留名额 k 必须大于 0");
    }
    data.reserve(static_cast<std::size_t>(k));
}

// 功能：用空穴法将键 key 下沉到小根堆中的正确位置。
// 参数：data 为堆数组；root 为待修复子树的根下标；count 为有效堆长度；
//       key 为待填入该子树的键，可以来自新输入或末尾元素。
// 返回：无返回值；root 对应的子树恢复小根堆性质。
static void sink(std::vector<Key> &data, int root, int count, Key key) {
    // 下标从 0 开始，只有满足 root < count / 2 的节点才有孩子。
    while (root < count / 2) {
        int child = root * 2 + 1;  // 空位先指向左孩子，若有更小右孩子则改为右孩子
        const std::size_t left_index = static_cast<std::size_t>(child);  // 左孩子下标
        const std::size_t right_index = left_index + 1;  // 可能越界的右孩子下标
        if (child + 1 < count && data[right_index] < data[left_index]) {
            ++child;
        }

        const std::size_t child_index = static_cast<std::size_t>(child);  // 较小孩子下标
        if (key <= data[child_index]) {
            break;  // key 已不大于较小孩子，可停止下沉
        }

        // 较小孩子上移填洞，空位继续沿该孩子向下移动。
        data[static_cast<std::size_t>(root)] = data[child_index];
        root = child;
    }
    data[static_cast<std::size_t>(root)] = key;  // 将待下沉键落入最终空位
}

// 功能：使用自底向上的线性建堆方法建立小根堆。
// 参数：data 的前 count 项为待建堆元素，其余容量不作为有效元素。
// 返回：无返回值；data 的前 count 项整体满足小根堆性质。
static void build(std::vector<Key> &data, int count) {
    // 从最后一个非叶节点向前调整；count 为 0 时初始 root 为 -1，循环直接跳过。
    for (int root = count / 2 - 1; root >= 0; --root) {  // root 是当前子树根下标
        const Key key = data[static_cast<std::size_t>(root)];  // 本棵子树待调整的原根
        sink(data, root, count, key);
    }
}

// 功能：接收一个输入键，并在候选集合中维护当前最大的至多 K 项。
// 参数：heap 为候选集合，调用前须由 TopK 构造且尚未 finish；key 为新输入键。
// 返回：无返回值；heap.data 未满时追加，恰好收满时线性建堆，之后仅替换堆顶。
void offer(TopK &heap, Key key) {
    const int count = static_cast<int>(heap.data.size());  // 有效项数，最大为 int 型容量
    if (count < heap.capacity) {
        heap.data.push_back(key);
        if (heap.data.size() == static_cast<std::size_t>(heap.capacity)) {
            build(heap.data, heap.capacity);  // 候选第一次收满时建立小根堆
        }
        return;
    }

    // 堆顶是当前入选者的最小键；相等时不替换，但重复值仍按原重数保留。
    if (key <= heap.data[0]) {
        return;
    }
    sink(heap.data, 0, heap.capacity, key);
    ++heap.replaced;
}

// 功能：将小根堆原地排序为降序候选结果。
// 参数：heap 为已送入全部输入、尚未 finish 的候选集合。
// 返回：无返回值；heap.data 变为降序，之后再次使用须重新初始化。
void finish(TopK &heap) {
    const int count = static_cast<int>(heap.data.size());  // 有效项数，最大为 int 型容量
    if (count < heap.capacity) {
        build(heap.data, count);  // 输入不足 K 项时 offer 尚未触发建堆
    }

    // 每轮把最小堆顶移到未排序尾部，再缩小堆并修复根部空穴。
    for (int end = count - 1; end > 0; --end) {  // end 是本轮最小键的终点
        const Key last = heap.data[static_cast<std::size_t>(end)];  // 填补堆顶的原末项
        heap.data[static_cast<std::size_t>(end)] = heap.data[0];
        sink(heap.data, 0, end, last);
    }
}

// 功能：生成指定数量的 30 位样本，并完整执行流式 Top-K 筛选及降序整理。
// 参数：seed 为随机初始状态；n 为样本总数，必须非负；k 为保留数量，必须为正。
// 返回：容量为 k、含降序结果和替换统计的 TopK；参数非法时抛出 std::invalid_argument。
TopK streamTop(uint32_t seed, int n, int k) {
    if (n < 0) {
        throw std::invalid_argument("streamTop 输入数量 n 不能为负数");
    }
    TopK heap(k);  // 由构造函数统一校验 k 并预留候选空间

    for (int i = 0; i < n; ++i) {  // i 表示当前已读取的样本数量
        offer(heap, next30(seed));
    }
    finish(heap);
    return heap;
}
