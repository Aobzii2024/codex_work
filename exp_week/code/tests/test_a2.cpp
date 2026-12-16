#include "top.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <exception>
#include <functional>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

// 功能：表示可被测试捕获的正确性失败，并携带失败用例说明。
struct TestFailure {
    std::string message;  // 具体失败用例及首个不一致位置
};

// 功能：立即报告并抛出指定失败用例。
// 参数：message 为包含用例名称、期望值和实际值的说明。
// 返回：不返回，总是抛出 TestFailure。
[[noreturn]] static void fail(const std::string &message) {
    throw TestFailure{message};
}

// 功能：断言条件成立，否则抛出带用例说明的 TestFailure。
// 参数：condition 为待检查条件；case_name 为当前用例名称。
// 返回：无返回值；失败时不返回。
static void expect(bool condition, const std::string &case_name) {
    if (!condition) {
        fail(case_name);
    }
}

// 功能：用稳态时钟测量微秒数。
using Clock = std::chrono::steady_clock;

// 万人选十旧版基准的一条记录。
struct ContestExpectation {
    unsigned ticket_number;  // 五位考号
    unsigned score_cents;    // 以百分之一分为单位的成绩整数档
};

constexpr int OLD_CONTEST_REPLACED = 69;             // 旧版万人选十的堆顶替换次数
constexpr Key OLD_BILLION_LAST = 1073740819u;        // 旧版十亿取千的第 1000 大
constexpr int OLD_BILLION_REPLACED = 13791;          // 旧版十亿取千的堆顶替换次数

// 旧程序万人选十完整输出，用于独立核对成绩、同分规则和替换统计。
constexpr std::array<ContestExpectation, PLACES> OLD_CONTEST_TOP = {{
    {5675u, 10000u},
    {6914u, 9999u},
    {7312u, 9999u},
    {6051u, 9997u},
    {5275u, 9996u},
    {7383u, 9996u},
    {9076u, 9996u},
    {9450u, 9996u},
    {9307u, 9995u},
    {2796u, 9991u},
}};

// 旧程序十亿取千完整输出，保留重数，用于逐项回归比较。
constexpr std::array<Key, KEEP> OLD_BILLION_TOP = {
    1073741823, 1073741822, 1073741821, 1073741820, 1073741820, 1073741819, 1073741818, 1073741817, 1073741815, 1073741814,
    1073741814, 1073741813, 1073741812, 1073741811, 1073741810, 1073741809, 1073741808, 1073741807, 1073741807, 1073741806,
    1073741805, 1073741804, 1073741802, 1073741801, 1073741801, 1073741800, 1073741799, 1073741798, 1073741797, 1073741796,
    1073741795, 1073741794, 1073741794, 1073741793, 1073741792, 1073741791, 1073741789, 1073741788, 1073741788, 1073741787,
    1073741786, 1073741785, 1073741784, 1073741783, 1073741782, 1073741781, 1073741780, 1073741780, 1073741779, 1073741777,
    1073741776, 1073741775, 1073741774, 1073741774, 1073741773, 1073741772, 1073741771, 1073741770, 1073741769, 1073741768,
    1073741767, 1073741767, 1073741766, 1073741764, 1073741763, 1073741762, 1073741761, 1073741761, 1073741760, 1073741759,
    1073741757, 1073741756, 1073741754, 1073741754, 1073741753, 1073741751, 1073741750, 1073741749, 1073741748, 1073741748,
    1073741747, 1073741746, 1073741745, 1073741744, 1073741742, 1073741742, 1073741741, 1073741741, 1073741739, 1073741737,
    1073741736, 1073741735, 1073741735, 1073741733, 1073741732, 1073741731, 1073741729, 1073741729, 1073741728, 1073741728,
    1073741726, 1073741725, 1073741724, 1073741723, 1073741722, 1073741722, 1073741721, 1073741720, 1073741719, 1073741718,
    1073741716, 1073741716, 1073741715, 1073741715, 1073741713, 1073741712, 1073741711, 1073741710, 1073741709, 1073741708,
    1073741707, 1073741706, 1073741704, 1073741703, 1073741703, 1073741702, 1073741701, 1073741700, 1073741699, 1073741698,
    1073741696, 1073741696, 1073741695, 1073741694, 1073741693, 1073741691, 1073741690, 1073741690, 1073741689, 1073741688,
    1073741687, 1073741686, 1073741685, 1073741684, 1073741683, 1073741682, 1073741681, 1073741680, 1073741678, 1073741677,
    1073741677, 1073741676, 1073741675, 1073741674, 1073741673, 1073741672, 1073741671, 1073741670, 1073741669, 1073741669,
    1073741665, 1073741664, 1073741663, 1073741663, 1073741662, 1073741661, 1073741660, 1073741659, 1073741658, 1073741656,
    1073741656, 1073741655, 1073741653, 1073741652, 1073741651, 1073741650, 1073741650, 1073741649, 1073741648, 1073741647,
    1073741646, 1073741645, 1073741644, 1073741643, 1073741643, 1073741642, 1073741640, 1073741639, 1073741638, 1073741637,
    1073741637, 1073741636, 1073741635, 1073741634, 1073741633, 1073741631, 1073741631, 1073741630, 1073741630, 1073741628,
    1073741627, 1073741626, 1073741624, 1073741624, 1073741623, 1073741622, 1073741620, 1073741618, 1073741618, 1073741617,
    1073741617, 1073741615, 1073741614, 1073741613, 1073741612, 1073741611, 1073741611, 1073741610, 1073741609, 1073741608,
    1073741606, 1073741605, 1073741605, 1073741604, 1073741603, 1073741601, 1073741600, 1073741599, 1073741598, 1073741597,
    1073741596, 1073741595, 1073741593, 1073741592, 1073741592, 1073741591, 1073741590, 1073741589, 1073741588, 1073741587,
    1073741586, 1073741585, 1073741585, 1073741583, 1073741582, 1073741580, 1073741579, 1073741579, 1073741577, 1073741576,
    1073741575, 1073741574, 1073741573, 1073741572, 1073741571, 1073741571, 1073741570, 1073741568, 1073741567, 1073741566,
    1073741565, 1073741565, 1073741563, 1073741562, 1073741560, 1073741559, 1073741558, 1073741558, 1073741557, 1073741555,
    1073741554, 1073741553, 1073741552, 1073741552, 1073741551, 1073741550, 1073741549, 1073741548, 1073741547, 1073741546,
    1073741545, 1073741545, 1073741544, 1073741542, 1073741541, 1073741540, 1073741539, 1073741539, 1073741538, 1073741537,
    1073741536, 1073741535, 1073741533, 1073741533, 1073741532, 1073741532, 1073741530, 1073741529, 1073741528, 1073741527,
    1073741526, 1073741526, 1073741525, 1073741524, 1073741523, 1073741522, 1073741520, 1073741520, 1073741519, 1073741515,
    1073741514, 1073741513, 1073741512, 1073741511, 1073741510, 1073741509, 1073741507, 1073741507, 1073741506, 1073741506,
    1073741504, 1073741503, 1073741502, 1073741501, 1073741500, 1073741499, 1073741498, 1073741497, 1073741495, 1073741494,
    1073741493, 1073741492, 1073741491, 1073741490, 1073741489, 1073741488, 1073741487, 1073741487, 1073741486, 1073741485,
    1073741484, 1073741482, 1073741481, 1073741481, 1073741480, 1073741479, 1073741478, 1073741477, 1073741476, 1073741475,
    1073741474, 1073741473, 1073741472, 1073741471, 1073741469, 1073741468, 1073741468, 1073741467, 1073741466, 1073741465,
    1073741464, 1073741463, 1073741460, 1073741460, 1073741459, 1073741457, 1073741456, 1073741455, 1073741454, 1073741454,
    1073741453, 1073741452, 1073741451, 1073741450, 1073741449, 1073741447, 1073741447, 1073741446, 1073741444, 1073741443,
    1073741442, 1073741441, 1073741441, 1073741440, 1073741439, 1073741438, 1073741437, 1073741436, 1073741435, 1073741434,
    1073741434, 1073741433, 1073741431, 1073741430, 1073741429, 1073741428, 1073741426, 1073741425, 1073741424, 1073741422,
    1073741421, 1073741421, 1073741418, 1073741417, 1073741416, 1073741415, 1073741415, 1073741414, 1073741413, 1073741412,
    1073741411, 1073741409, 1073741409, 1073741408, 1073741408, 1073741406, 1073741405, 1073741404, 1073741403, 1073741402,
    1073741401, 1073741400, 1073741399, 1073741397, 1073741396, 1073741396, 1073741395, 1073741395, 1073741393, 1073741392,
    1073741391, 1073741390, 1073741389, 1073741389, 1073741388, 1073741386, 1073741384, 1073741383, 1073741383, 1073741382,
    1073741381, 1073741380, 1073741379, 1073741378, 1073741376, 1073741376, 1073741375, 1073741374, 1073741373, 1073741371,
    1073741370, 1073741369, 1073741368, 1073741367, 1073741366, 1073741365, 1073741364, 1073741362, 1073741358, 1073741357,
    1073741356, 1073741355, 1073741354, 1073741353, 1073741352, 1073741351, 1073741350, 1073741349, 1073741349, 1073741348,
    1073741346, 1073741345, 1073741344, 1073741343, 1073741343, 1073741342, 1073741341, 1073741340, 1073741339, 1073741338,
    1073741337, 1073741336, 1073741336, 1073741335, 1073741333, 1073741332, 1073741331, 1073741330, 1073741330, 1073741329,
    1073741328, 1073741327, 1073741326, 1073741324, 1073741323, 1073741321, 1073741320, 1073741319, 1073741318, 1073741317,
    1073741317, 1073741316, 1073741315, 1073741314, 1073741313, 1073741311, 1073741310, 1073741310, 1073741308, 1073741307,
    1073741306, 1073741305, 1073741304, 1073741304, 1073741303, 1073741302, 1073741301, 1073741300, 1073741298, 1073741298,
    1073741297, 1073741297, 1073741295, 1073741293, 1073741292, 1073741291, 1073741291, 1073741290, 1073741289, 1073741288,
    1073741286, 1073741285, 1073741285, 1073741284, 1073741283, 1073741282, 1073741281, 1073741280, 1073741279, 1073741278,
    1073741278, 1073741277, 1073741276, 1073741275, 1073741273, 1073741272, 1073741272, 1073741271, 1073741270, 1073741269,
    1073741268, 1073741267, 1073741266, 1073741265, 1073741265, 1073741264, 1073741263, 1073741262, 1073741259, 1073741259,
    1073741258, 1073741257, 1073741256, 1073741255, 1073741254, 1073741253, 1073741252, 1073741251, 1073741251, 1073741248,
    1073741247, 1073741246, 1073741245, 1073741244, 1073741243, 1073741241, 1073741238, 1073741238, 1073741237, 1073741235,
    1073741234, 1073741233, 1073741232, 1073741232, 1073741231, 1073741230, 1073741229, 1073741228, 1073741227, 1073741226,
    1073741225, 1073741225, 1073741224, 1073741222, 1073741221, 1073741220, 1073741219, 1073741219, 1073741218, 1073741217,
    1073741216, 1073741215, 1073741213, 1073741213, 1073741212, 1073741212, 1073741210, 1073741209, 1073741208, 1073741207,
    1073741206, 1073741206, 1073741204, 1073741203, 1073741200, 1073741200, 1073741199, 1073741199, 1073741197, 1073741196,
    1073741195, 1073741194, 1073741193, 1073741193, 1073741192, 1073741191, 1073741190, 1073741189, 1073741187, 1073741187,
    1073741186, 1073741186, 1073741184, 1073741183, 1073741181, 1073741180, 1073741180, 1073741178, 1073741177, 1073741175,
    1073741174, 1073741174, 1073741173, 1073741172, 1073741171, 1073741170, 1073741168, 1073741167, 1073741167, 1073741166,
    1073741165, 1073741164, 1073741162, 1073741161, 1073741160, 1073741159, 1073741158, 1073741157, 1073741155, 1073741154,
    1073741153, 1073741153, 1073741152, 1073741150, 1073741148, 1073741147, 1073741147, 1073741146, 1073741145, 1073741144,
    1073741143, 1073741141, 1073741140, 1073741140, 1073741139, 1073741137, 1073741136, 1073741135, 1073741134, 1073741134,
    1073741133, 1073741132, 1073741131, 1073741130, 1073741129, 1073741128, 1073741127, 1073741127, 1073741126, 1073741124,
    1073741123, 1073741122, 1073741121, 1073741121, 1073741120, 1073741119, 1073741118, 1073741117, 1073741115, 1073741115,
    1073741114, 1073741114, 1073741112, 1073741111, 1073741110, 1073741109, 1073741108, 1073741107, 1073741106, 1073741105,
    1073741104, 1073741102, 1073741101, 1073741099, 1073741098, 1073741097, 1073741096, 1073741095, 1073741094, 1073741093,
    1073741092, 1073741091, 1073741089, 1073741089, 1073741088, 1073741088, 1073741086, 1073741085, 1073741084, 1073741083,
    1073741082, 1073741082, 1073741081, 1073741080, 1073741079, 1073741077, 1073741076, 1073741076, 1073741075, 1073741073,
    1073741072, 1073741071, 1073741070, 1073741069, 1073741069, 1073741068, 1073741067, 1073741064, 1073741063, 1073741063,
    1073741062, 1073741061, 1073741060, 1073741059, 1073741058, 1073741057, 1073741056, 1073741056, 1073741055, 1073741054,
    1073741053, 1073741051, 1073741050, 1073741050, 1073741049, 1073741048, 1073741047, 1073741046, 1073741045, 1073741044,
    1073741043, 1073741042, 1073741041, 1073741038, 1073741036, 1073741036, 1073741035, 1073741034, 1073741033, 1073741032,
    1073741031, 1073741030, 1073741029, 1073741029, 1073741028, 1073741026, 1073741025, 1073741024, 1073741023, 1073741023,
    1073741022, 1073741021, 1073741020, 1073741019, 1073741018, 1073741017, 1073741016, 1073741016, 1073741015, 1073741013,
    1073741012, 1073741011, 1073741010, 1073741010, 1073741009, 1073741008, 1073741007, 1073741006, 1073741004, 1073741004,
    1073741003, 1073741003, 1073741001, 1073741000, 1073740999, 1073740998, 1073740997, 1073740997, 1073740996, 1073740995,
    1073740994, 1073740993, 1073740991, 1073740991, 1073740990, 1073740990, 1073740988, 1073740987, 1073740986, 1073740985,
    1073740984, 1073740984, 1073740983, 1073740982, 1073740981, 1073740980, 1073740978, 1073740978, 1073740977, 1073740977,
    1073740975, 1073740974, 1073740972, 1073740971, 1073740971, 1073740969, 1073740968, 1073740966, 1073740965, 1073740965,
    1073740964, 1073740963, 1073740962, 1073740961, 1073740960, 1073740959, 1073740958, 1073740958, 1073740957, 1073740955,
    1073740953, 1073740952, 1073740952, 1073740951, 1073740950, 1073740949, 1073740948, 1073740947, 1073740946, 1073740945,
    1073740944, 1073740944, 1073740943, 1073740941, 1073740940, 1073740939, 1073740938, 1073740938, 1073740937, 1073740936,
    1073740935, 1073740934, 1073740933, 1073740931, 1073740931, 1073740930, 1073740928, 1073740927, 1073740926, 1073740925,
    1073740925, 1073740924, 1073740923, 1073740922, 1073740921, 1073740920, 1073740919, 1073740918, 1073740918, 1073740917,
    1073740915, 1073740914, 1073740913, 1073740912, 1073740912, 1073740911, 1073740910, 1073740909, 1073740908, 1073740906,
    1073740906, 1073740905, 1073740905, 1073740903, 1073740902, 1073740901, 1073740900, 1073740899, 1073740899, 1073740898,
    1073740897, 1073740896, 1073740895, 1073740893, 1073740893, 1073740892, 1073740892, 1073740890, 1073740889, 1073740886,
    1073740886, 1073740885, 1073740884, 1073740883, 1073740882, 1073740880, 1073740880, 1073740879, 1073740879, 1073740877,
    1073740876, 1073740875, 1073740874, 1073740873, 1073740873, 1073740872, 1073740870, 1073740868, 1073740867, 1073740867,
    1073740866, 1073740865, 1073740864, 1073740863, 1073740862, 1073740861, 1073740860, 1073740860, 1073740859, 1073740858,
    1073740857, 1073740855, 1073740854, 1073740854, 1073740853, 1073740852, 1073740851, 1073740850, 1073740849, 1073740848,
    1073740847, 1073740847, 1073740846, 1073740845, 1073740844, 1073740842, 1073740841, 1073740841, 1073740840, 1073740839,
    1073740838, 1073740837, 1073740836, 1073740835, 1073740833, 1073740833, 1073740832, 1073740830, 1073740829, 1073740828,
    1073740827, 1073740827, 1073740826, 1073740825, 1073740823, 1073740822, 1073740821, 1073740820, 1073740820, 1073740819,
};

// 功能：检查两个键序列长度及每个位置是否完全一致。
// 参数：actual 为待测结果；expected 为参考结果；case_name 为用例名称。
// 返回：无返回值；首个差异会抛出 TestFailure。
static void expectSameKeys(const std::vector<Key> &actual,
                           const std::vector<Key> &expected,
                           const std::string &case_name) {
    if (actual.size() != expected.size()) {
        fail(case_name + ": 长度不符，期望 " + std::to_string(expected.size()) +
             "，实际 " + std::to_string(actual.size()));
    }
    for (std::size_t i = 0; i < expected.size(); ++i) {  // i 为当前比较下标
        if (actual[i] != expected[i]) {
            fail(case_name + ": 下标 " + std::to_string(i) + " 不符，期望 " +
                 std::to_string(expected[i]) + "，实际 " +
                 std::to_string(actual[i]));
        }
    }
}

// 功能：检查键序列是否按非递增顺序排列。
// 参数：values 为待检查序列；case_name 为用例名称。
// 返回：无返回值；任意相邻项递增时抛出 TestFailure。
static void expectDescending(const std::vector<Key> &values,
                             const std::string &case_name) {
    for (std::size_t i = 1; i < values.size(); ++i) {  // i 为相邻比较的右下标
        if (values[i - 1] < values[i]) {
            fail(case_name + ": 下标 " + std::to_string(i - 1) + " 与 " +
                 std::to_string(i) + " 未保持降序");
        }
    }
}

// 功能：按正式随机规则生成可控输入，供算法测试和对照实验共享。
// 参数：count 为样本数量且须非负；seed 为随机初始状态。
// 返回：长度为 count、由 next30 依次生成的未排序样本。
static std::vector<Key> generateSamples(int count, uint32_t seed) {
    expect(count >= 0, "generateSamples: count 不能为负数");
    std::vector<Key> samples;  // 保存生成的全部共享输入样本
    samples.reserve(static_cast<std::size_t>(count));
    uint32_t state = seed;  // 每次调用从给定种子重新开始，保证可复现
    for (int i = 0; i < count; ++i) {  // i 为当前生成样本序号
        samples.push_back(next30(state));
    }
    return samples;
}

// 功能：用标准排序生成 Top-K 独立参考结果。
// 参数：input 为未排序输入；k 为保留数量且须大于 0。
// 返回：降序排列的前 min(input.size(), k) 项。
static std::vector<Key> sortTopReference(const std::vector<Key> &input, int k) {
    expect(k > 0, "sortTopReference: k 必须大于 0");
    std::vector<Key> sorted = input;  // 完整副本仅用于测试参考，不进入正式算法
    std::sort(sorted.begin(), sorted.end(), std::greater<Key>());
    const std::size_t kept =
        std::min(static_cast<std::size_t>(k), sorted.size());  // 实际应保留的结果数
    sorted.resize(kept);
    return sorted;
}

// 功能：用独立候选表模拟严格大于门槛时的堆顶替换，核对 replaced 统计。
// 参数：input 为输入序列；k 为保留数量且须大于 0。
// 返回：按正式“严格大于当前最弱项才替换”规则得到的替换次数。
static int countReplacedReference(const std::vector<Key> &input, int k) {
    expect(k > 0, "countReplacedReference: k 必须大于 0");
    std::vector<Key> selected;  // 当前保留的最多 k 项，不要求堆序
    selected.reserve(std::min(static_cast<std::size_t>(k), input.size()));
    int replacements = 0;  // 已发生的严格替换次数

    for (const Key key : input) {  // key 为依次到达的候选输入键
        if (selected.size() < static_cast<std::size_t>(k)) {
            selected.push_back(key);
            continue;
        }
        const auto weakest =
            std::min_element(selected.begin(), selected.end());  // 当前候选中的最弱项
        if (key > *weakest) {
            *weakest = key;
            ++replacements;
        }
    }
    return replacements;
}

// 功能：对给定的内存输入逐项调用正式 offer/finish 接口。
// 参数：input 为输入序列；k 为保留名额且须大于 0。
// 返回：整理为降序并携带替换统计的 TopK。
static TopK selectWithHeap(const std::vector<Key> &input, int k) {
    TopK heap(k);  // 显式构造并预留 k 项候选空间
    for (const Key key : input) {  // key 为送入正式实现的输入键
        offer(heap, key);
    }
    finish(heap);
    return heap;
}

// 功能：核对一次筛选的完整输出、降序性质、容量和替换次数。
// 参数：input 为输入；k 为保留数量；case_name 为用例名称。
// 返回：无返回值；任何不一致都会抛出 TestFailure。
static void expectSelectionMatches(const std::vector<Key> &input, int k,
                                   const std::string &case_name) {
    const std::vector<Key> expected = sortTopReference(input, k);  // 排序参考
    const int expected_replaced = countReplacedReference(input, k);  // 替换参考
    const TopK actual = selectWithHeap(input, k);  // 待验证的正式堆实现

    expect(actual.capacity == k, case_name + ": capacity 与请求不符");
    expect(actual.replaced == expected_replaced, case_name + ": replaced 与参考不符");
    expectSameKeys(actual.data, expected, case_name);
    expectDescending(actual.data, case_name + ": 降序检查");
}

// 功能：验证 TopK 构造函数会拒绝非正容量。
// 参数：k 为非法容量；case_name 为用例名称。
// 返回：无返回值；未抛出 std::invalid_argument 时失败。
static void expectInvalidTopK(int k, const std::string &case_name) {
    bool caught = false;  // 标记是否捕获到预期异常
    try {
        (void)TopK(k);
    } catch (const std::invalid_argument &) {
        caught = true;
    }
    expect(caught, case_name);
}

// 功能：验证 streamTop 会拒绝非法 n 或 k。
// 参数：n 为输入规模；k 为保留数量；case_name 为用例名称。
// 返回：无返回值；未抛出 std::invalid_argument 时失败。
static void expectInvalidStreamTop(int n, int k, const std::string &case_name) {
    bool caught = false;  // 标记是否捕获到预期异常
    try {
        (void)streamTop(SEED, n, k);
    } catch (const std::invalid_argument &) {
        caught = true;
    }
    expect(caught, case_name);
}

// 功能：核对常量、排名键编码解码、同分规则和成绩极值。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testConstantsAndRankKeys() {
    static_assert(PEOPLE == 10000, "PEOPLE 常量错误");
    static_assert(PLACES == 10, "PLACES 常量错误");
    static_assert(KEEP == 1000, "KEEP 常量错误");
    static_assert(BILLION == 1000000000, "BILLION 常量错误");
    static_assert(SEED == 42u, "SEED 常量错误");
    static_assert(ID_BITS == 16u, "ID_BITS 常量错误");
    static_assert(ID_MASK == 65535u, "ID_MASK 常量错误");
    static_assert(std::is_constructible<TopK, int>::value, "TopK(k) 必须可显式构造");
    static_assert(!std::is_convertible<int, TopK>::value, "TopK(k) 必须禁止隐式转换");

    const std::array<unsigned, 5> cents_values =
        {{0u, 1u, 5000u, 9991u, 10000u}};  // 覆盖最低、最高及中间成绩档
    const std::array<unsigned, 5> id_values =
        {{1u, 2u, 2796u, 9999u, 10000u}};  // 覆盖小号、旧基准考号及边界考号

    for (const unsigned cents : cents_values) {  // cents 为待编码成绩档
        for (const unsigned id : id_values) {  // id 为待编码考号
            const Key key = rankKey(cents, id);  // 待解码的排名键
            expect(score(key) == cents, "rankKey/score 成绩往返不符");
            expect(ticket(key) == id, "rankKey/ticket 考号往返不符");
        }
    }

    const Key small_ticket_key = rankKey(9991u, 7u);  // 同分时较小考号的键
    const Key large_ticket_key = rankKey(9991u, 8u);  // 同分时较大考号的键
    expect(small_ticket_key > large_ticket_key, "同分时应小考号排在前面");

    const Key lower_score_key = rankKey(9999u, 1u);  // 成绩低 0.01 分但考号最小
    const Key higher_score_key = rankKey(10000u, 10000u);  // 成绩高 0.01 分但考号最大
    expect(higher_score_key > lower_score_key, "成绩应优先于考号比较");

    const Key lowest_score_key = rankKey(0u, 10000u);  // 最低成绩与最大考号组合
    const Key highest_score_key = rankKey(10000u, 1u);  // 最高成绩与最小考号组合
    expect(score(lowest_score_key) == 0u && ticket(lowest_score_key) == 10000u,
           "最低成绩极值编码错误");
    expect(score(highest_score_key) == 10000u && ticket(highest_score_key) == 1u,
           "最高成绩极值编码错误");
}

// 功能：核对固定种子生成的 next15 与 next30 精确序列及取值范围。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testRandomSequence() {
    const std::array<uint32_t, 6> expected_states = {
        {11519557u, 26255348u, 1171099367u, 1969769998u, 1054043289u, 2991586552u}};  // 六次 LCG 状态
    const std::array<Key, 6> expected_next15 =
        {{175u, 400u, 17869u, 30056u, 16083u, 12879u}};  // 对应六次 15 位返回值
    uint32_t state = SEED;  // 从固定初始状态开始核对 next15

    for (std::size_t i = 0; i < expected_states.size(); ++i) {  // i 为第 i 次抽样
        const uint32_t actual = next15(state);  // 当前 next15 返回值
        expect(actual == expected_next15[i], "next15 固定序列值不符");
        expect(state == expected_states[i], "next15 固定序列状态不符");
    }

    const std::array<Key, 3> expected_next30 =
        {{5734800u, 585561448u, 527020623u}};  // 固定种子的前三个 30 位样本
    uint32_t state30 = SEED;  // 从同一初始状态开始核对 next30
    for (std::size_t i = 0; i < expected_next30.size(); ++i) {  // i 为第 i 个 30 位样本
        const Key actual30 = next30(state30);  // 当前 next30 返回值
        expect(actual30 == expected_next30[i], "next30 固定序列值不符");
    }
    expect(state30 == 2991586552u, "next30 连续三次应推进六次 next15");

    const Key thirty_bit_limit = Key{1} << 30;  // 30 位样本的取值上界（不含）
    for (int i = 0; i < 1024; ++i) {  // i 为范围检查的抽样序号
        const Key sample = next30(state30);  // 本次范围检查样本
        expect(sample < thirty_bit_limit, "next30 样本超出 30 位范围");
    }
}

// 功能：核对 TopK 初始化和 streamTop 对非法参数的拒绝行为。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testTopKInterface() {
    TopK empty_heap(7);  // 验证构造后的初始状态与预留容量
    expect(empty_heap.data.empty(), "TopK 构造后 data 应为空");
    expect(empty_heap.capacity == 7, "TopK 构造后 capacity 应等于 k");
    expect(empty_heap.replaced == 0, "TopK 构造后 replaced 应为 0");
    expect(empty_heap.data.capacity() >= static_cast<std::size_t>(7),
           "TopK 构造应至少预留 k 项空间");

    expectInvalidTopK(0, "TopK(0) 应被拒绝");
    expectInvalidTopK(-3, "TopK(-3) 应被拒绝");
    expectInvalidStreamTop(-1, 5, "streamTop(-1, 5) 应拒绝负 n");
    expectInvalidStreamTop(5, 0, "streamTop(5, 0) 应拒绝零 k");
    expectInvalidStreamTop(-7, -2, "streamTop(-7, -2) 应拒绝两个非法参数");
}

// 功能：核对空输入、K=1、N<K、N=K、重复值与全相等输入。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testControlledBoundaries() {
    const std::vector<Key> empty_input;  // 空输入
    const TopK empty_result = selectWithHeap(empty_input, 3);  // 空输入筛选结果
    expect(empty_result.data.empty(), "空输入应返回空序列");
    expect(empty_result.capacity == 3 && empty_result.replaced == 0,
           "空输入的容量或替换次数错误");
    expectSelectionMatches(empty_input, 3, "空输入");

    const std::vector<Key> k1_repeated = {9u, 1u, 9u};  // K=1 且最大值重复
    expectSelectionMatches(k1_repeated, 1, "K=1 重复最大值");
    const TopK k1_repeated_result = selectWithHeap(k1_repeated, 1);  // 显式核对替换
    expect(k1_repeated_result.replaced == 0, "相等最大值不应触发堆顶替换");

    const std::vector<Key> k1_upgrade = {1u, 9u, 8u};  // K=1 出现更大值
    const TopK k1_upgrade_result = selectWithHeap(k1_upgrade, 1);  // 单名额替换结果
    expect(k1_upgrade_result.data == std::vector<Key>{9u}, "K=1 应保留最大值");
    expect(k1_upgrade_result.replaced == 1, "K=1 只在严格更大时替换一次");

    const std::vector<Key> shorter_input = {3u, 1u, 2u};  // N<K 输入
    const TopK shorter_result = selectWithHeap(shorter_input, 5);  // 不足名额结果
    expect(shorter_result.data == std::vector<Key>{3u, 2u, 1u},
           "N<K 应完整降序输出全部输入");
    expect(shorter_result.replaced == 0, "N<K 不应发生堆顶替换");

    const std::vector<Key> equal_length_input = {9u, 1u, 9u};  // N=K 输入
    expectSelectionMatches(equal_length_input, 3, "N=K");

    const std::vector<Key> repeated_max = {9u, 1u, 9u};  // 规格给出的重复最大值用例
    expectSelectionMatches(repeated_max, 1, "9,1,9 且 K=1");
    expectSelectionMatches(repeated_max, 2, "9,1,9 且 K=2");
    expectSelectionMatches(repeated_max, 3, "9,1,9 且 K=3");

    const std::vector<Key> duplicates = {7u, 3u, 7u, 7u, 1u};  // 多个重复值
    const TopK duplicate_result = selectWithHeap(duplicates, 3);  // K=3 重复值结果
    expect(duplicate_result.data == std::vector<Key>{7u, 7u, 7u},
           "重复值必须按重数保留");
    expect(duplicate_result.replaced == 1, "重复 7 替换当前最小 3 应计一次");
    expectSelectionMatches(duplicates, 3, "重复值筛选");

    const std::vector<Key> all_equal(static_cast<std::size_t>(32), 77u);  // 全相等输入
    const TopK equal_ten_result = selectWithHeap(all_equal, 10);  // 保留前十项
    expect(equal_ten_result.data == std::vector<Key>(static_cast<std::size_t>(10), 77u),
           "全相等 N>K 应保留 K 个相同值");
    expect(equal_ten_result.replaced == 0, "全相等输入不应触发替换");
    expectSelectionMatches(all_equal, 10, "全相等 N>K");
    expectSelectionMatches(all_equal, 32, "全相等 N=K");
    expectSelectionMatches(all_equal, 40, "全相等 N<K");
}

// 功能：核对升序、降序、同分考号及成绩极值组成的数据。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testMonotonicAndRankingExtremes() {
    const int sequence_length = 64;  // 单调序列长度
    const int keep_count = 10;       // 单调序列保留数量
    std::vector<Key> ascending_input;  // 1 至 64 的升序输入
    ascending_input.reserve(static_cast<std::size_t>(sequence_length));
    for (unsigned value = 1u; value <= static_cast<unsigned>(sequence_length); ++value) {
        // value 为逐项递增的输入值
        ascending_input.push_back(value);
    }

    const TopK ascending_result = selectWithHeap(ascending_input, keep_count);  // 升序筛选结果
    expect(ascending_result.replaced == sequence_length - keep_count,
           "升序输入每次新增值都应替换堆顶");
    for (std::size_t i = 0; i < ascending_result.data.size(); ++i) {  // i 为结果位置
        const Key wanted =
            static_cast<Key>(sequence_length) - static_cast<Key>(i);  // 该位置应有的值
        expect(ascending_result.data[i] == wanted, "升序输入前 K 大结果错误");
    }
    expectSelectionMatches(ascending_input, keep_count, "升序输入");

    const std::vector<Key> descending_input(ascending_input.rbegin(),
                                            ascending_input.rend());  // 64 至 1 输入
    const TopK descending_result = selectWithHeap(descending_input, keep_count);  // 降序筛选结果
    expect(descending_result.replaced == 0, "降序输入不应触发堆顶替换");
    expectSelectionMatches(descending_input, keep_count, "降序输入");

    const std::vector<Key> ranked_input = {
        rankKey(9991u, 30u), rankKey(0u, 1u), rankKey(10000u, 10000u),
        rankKey(9991u, 5u), rankKey(10000u, 2u), rankKey(5000u, 10000u),
        rankKey(0u, 10000u),
    };  // 同时包含同分和最高、最低成绩的乱序排名键
    const TopK ranked_result = selectWithHeap(ranked_input, 5);  // 保留五项排名键
    const std::vector<Key> expected_ranked = sortTopReference(ranked_input, 5);  // 排序参考
    expectSameKeys(ranked_result.data, expected_ranked, "同分与成绩极值乱序筛选");
    expect(ranked_result.data[0] == rankKey(10000u, 2u), "最高分小考号应排第一");
    expect(ranked_result.data[1] == rankKey(10000u, 10000u), "最高分大考号应排第二");
    expect(ranked_result.data[2] == rankKey(9991u, 5u), "同分小考号应先入选");
    expect(ranked_result.data[3] == rankKey(9991u, 30u), "同分大考号应后入选");
    expect(ranked_result.data[4] == rankKey(5000u, 10000u), "中间成绩应排最后");

    const TopK all_extremes_result = selectWithHeap(ranked_input, 7);  // 包含最低成绩的完整结果
    const std::vector<Key> expected_extremes = sortTopReference(ranked_input, 7);  // 完整参考
    expectSameKeys(all_extremes_result.data, expected_extremes, "成绩极值完整筛选");
    expect(ticket(all_extremes_result.data[5]) == 1u &&
               score(all_extremes_result.data[5]) == 0u,
           "最低成绩同分时应小考号在前");
    expect(ticket(all_extremes_result.data[6]) == 10000u &&
               score(all_extremes_result.data[6]) == 0u,
           "最低成绩同分时应大考号在后");
}

// 功能：用多个 K 核对随机输入与独立排序参考的完整结果和替换次数。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testRandomAgainstSort() {
    const int random_count = 4096;  // 随机输入规模
    const std::vector<Key> random_input =
        generateSamples(random_count, static_cast<uint32_t>(SEED + 1u));  // 固定种子随机输入
    const std::array<int, 6> keep_cases = {{1, 2, 7, 10, 100, 4096}};  // 覆盖多种 K

    for (const int k : keep_cases) {  // k 为当前保留数量
        expectSelectionMatches(random_input, k,
                               "随机输入 K=" + std::to_string(k));
    }
    expectSelectionMatches(random_input, 5000, "随机输入 N<K");

    std::vector<Key> bounded_input = random_input;  // 模运算制造重复值的输入副本
    for (Key &value : bounded_input) {  // value 为待压缩到 0..16 的样本
        value %= 17u;
    }
    expectSelectionMatches(bounded_input, 10, "随机重复输入 K=10");
    expectSelectionMatches(bounded_input, 100, "随机重复输入 K=100");
}

// 功能：核对 streamTop 的生成顺序、短流完整输出、替换统计和重复调用一致性。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testStreamTop() {
    const int short_count = 25;  // 短流输入规模
    const int short_keep = 5;    // 短流保留数量
    const std::vector<Key> short_input = generateSamples(short_count, SEED);  // 独立生成输入
    const std::vector<Key> short_expected = sortTopReference(short_input, short_keep);  // 排序参考
    const int short_expected_replaced =
        countReplacedReference(short_input, short_keep);  // 独立替换统计
    expect(short_expected_replaced > 0, "短流用例应实际触发堆顶替换");

    const TopK short_result = streamTop(SEED, short_count, short_keep);  // 正式流式接口结果
    expect(short_result.capacity == short_keep, "streamTop 返回容量不符");
    expect(short_result.replaced == short_expected_replaced,
           "streamTop 替换次数不符");
    expectSameKeys(short_result.data, short_expected, "streamTop 短流完整输出");
    expectDescending(short_result.data, "streamTop 短流降序");

    const TopK repeated_result = streamTop(SEED, short_count, short_keep);  // 相同参数第二次运行
    expect(repeated_result.replaced == short_result.replaced &&
               repeated_result.data == short_result.data,
           "streamTop 相同种子和参数应可复现");

    const TopK empty_result = streamTop(SEED, 0, 8);  // 空流结果
    expect(empty_result.data.empty() && empty_result.capacity == 8 &&
               empty_result.replaced == 0,
           "streamTop 空流状态错误");

    const TopK insufficient_result = streamTop(SEED, 3, 5);  // N<K 流式结果
    const std::vector<Key> insufficient_expected =
        sortTopReference(generateSamples(3, SEED), 5);  // 三项输入的排序参考
    expectSameKeys(insufficient_result.data, insufficient_expected,
                   "streamTop N<K 完整输出");
    expect(insufficient_result.replaced == 0, "streamTop N<K 不应替换");

    const TopK equal_result = streamTop(SEED, 7, 7);  // N=K 流式结果
    const std::vector<Key> equal_expected =
        sortTopReference(generateSamples(7, SEED), 7);  // 七项输入的排序参考
    expectSameKeys(equal_result.data, equal_expected, "streamTop N=K 完整输出");
    expect(equal_result.replaced == 0, "streamTop N=K 不应替换");

    const int single_count = 100;  // K=1 流式计算长度
    const std::vector<Key> single_input = generateSamples(single_count, SEED);  // K=1 参考输入
    const TopK single_result = streamTop(SEED, single_count, 1);  // K=1 实际结果
    expect(single_result.data == sortTopReference(single_input, 1),
           "streamTop K=1 最大值错误");
    expect(single_result.replaced == countReplacedReference(single_input, 1),
           "streamTop K=1 替换次数错误");

    TopK live = TopK(4);  // 手工检查初始化、未满状态和 finish 后状态
    expect(live.data.empty() && live.capacity == 4 && live.replaced == 0,
           "TopK 手工初始化状态错误");
    offer(live, 2u);
    offer(live, 9u);
    expect(live.data.size() == 2 && live.replaced == 0,
           "未收满时 offer 应只追加");
    finish(live);
    expect(live.data == std::vector<Key>{9u, 2u} && live.replaced == 0,
           "未收满时 finish 应补建堆并降序整理");
}

// 功能：生成万人成绩，核对前十名、同分顺序、旧版基准和替换次数。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testRealContest() {
    struct ContestRecord {
        unsigned cents;  // 百分之一分制成绩
        unsigned id;     // 考生考号
    };

    std::vector<ContestRecord> records;  // 按考号顺序保存生成的全部成绩记录
    records.reserve(static_cast<std::size_t>(PEOPLE));
    uint32_t state = SEED;  // 万人成绩模拟的独立随机状态
    for (unsigned id = 1u; id <= static_cast<unsigned>(PEOPLE); ++id) {  // id 为当前考号
        const unsigned cents = static_cast<unsigned>(next15(state) % 10001u);  // 本次成绩整数档
        records.push_back({cents, id});
    }

    std::vector<ContestRecord> ranked_records = records;  // 独立排序用的全部记录副本
    // left 与 right 为待比较的两条记录；先比成绩降序，再比考号升序。
    std::sort(ranked_records.begin(), ranked_records.end(),
              [](const ContestRecord &left, const ContestRecord &right) {
                  return left.cents != right.cents ? left.cents > right.cents
                                                   : left.id < right.id;
              });

    TopK heap(PLACES);  // 正式选手堆只保留十个候选
    for (const ContestRecord &record : records) {  // record 为按考号生成的成绩记录
        offer(heap, rankKey(record.cents, record.id));
    }
    finish(heap);

    expect(heap.data.size() == static_cast<std::size_t>(PLACES),
           "万人选十应恰好返回十项");
    expect(heap.capacity == PLACES, "万人选十容量错误");
    expect(heap.replaced == OLD_CONTEST_REPLACED,
           "万人选十替换次数与旧版不一致");

    for (std::size_t i = 0; i < static_cast<std::size_t>(PLACES); ++i) {  // i 为录取名次下标
        const Key expected_key =
            rankKey(ranked_records[i].cents, ranked_records[i].id);  // 独立排序参考键
        expect(heap.data[i] == expected_key, "万人排名键与独立排序不符");
        expect(ticket(heap.data[i]) == ranked_records[i].id,
               "万人结果考号与独立排序不符");
        expect(score(heap.data[i]) == ranked_records[i].cents,
               "万人结果成绩与独立排序不符");
        expect(ticket(heap.data[i]) == OLD_CONTEST_TOP[i].ticket_number,
               "万人前十考号与旧版完整基准不符");
        expect(score(heap.data[i]) == OLD_CONTEST_TOP[i].score_cents,
               "万人前十成绩与旧版完整基准不符");

        if (i > 0 && score(heap.data[i - 1]) == score(heap.data[i])) {
            expect(ticket(heap.data[i - 1]) < ticket(heap.data[i]),
                   "同分相邻项的考号未按升序排列");
        }
    }

    expect(ticket(heap.data[PLACES - 1]) == 2796u,
           "万人第 10 名考号应为 02796");
    expect(score(heap.data[PLACES - 1]) == 9991u,
           "万人第 10 名成绩应为 99.91 分");
    expectDescending(heap.data, "万人降序检查");
}

// 功能：完整运行十亿项流式筛选，与旧版完整 1000 项及重数逐项回归比较。
// 参数：无参数。
// 返回：无返回值；失败时抛出 TestFailure。
static void testBillionRegression() {
    const TopK result = streamTop(SEED, BILLION, KEEP);  // 正式流式算法处理全部十亿项
    expect(result.capacity == KEEP, "十亿取千容量应为 1000");
    expect(result.data.size() == static_cast<std::size_t>(KEEP),
           "十亿取千应恰好返回 1000 项");
    expect(result.replaced == OLD_BILLION_REPLACED,
           "十亿取千替换次数与旧版不一致");
    expect(result.data.back() == OLD_BILLION_LAST,
           "十亿取千第 1000 大应为 1073740819");

    for (std::size_t i = 0; i < static_cast<std::size_t>(KEEP); ++i) {  // i 为完整基准下标
        if (result.data[i] != OLD_BILLION_TOP[i]) {
            fail("十亿取千完整回归在下标 " + std::to_string(i) + " 不符，期望 " +
                 std::to_string(OLD_BILLION_TOP[i]) + "，实际 " +
                 std::to_string(result.data[i]));
        }
    }

    const auto actual_last_count =
        std::count(result.data.begin(), result.data.end(), OLD_BILLION_LAST);  // 实际末项重数
    const auto expected_last_count =
        std::count(OLD_BILLION_TOP.begin(), OLD_BILLION_TOP.end(),
                   OLD_BILLION_LAST);  // 旧版末项重数
    expect(actual_last_count == expected_last_count, "十亿取千末项重数不符");
    expectDescending(result.data, "十亿取千降序检查");
}

// 一组对照实验的输入规模与保留数量。
struct ExperimentGroup {
    int n;  // 输入样本数量
    int k;  // 候选保留数量
};

// 单次算法运行的原始观测及计时外校验结果。
struct ExperimentSample {
    double elapsed_us;           // 纯算法阶段耗时，单位微秒
    int replaced;                // 堆顶替换次数；排序基准无此字段时为 -1
    std::size_t storage_bytes;   // 本次算法工作元素存储字节数
    std::vector<Key> keys;       // 计时结束后复制出的完整 Top-K 结果
    bool verified = false;       // 是否已与另一算法逐项核对并通过
};

constexpr int EXPERIMENT_REPEATS = 10;  // 每个实验组内两种算法的重复次数

// 功能：计算两个稳态时间点之间相差的微秒数。
// 参数：start 为计时开始点；end 为计时结束点。
// 返回：以 double 表示的微秒耗时。
static double elapsedMicroseconds(Clock::time_point start, Clock::time_point end) {
    return std::chrono::duration<double, std::micro>(end - start).count();
}

// 功能：对共享输入副本执行降序全量排序并记录纯算法耗时。
// 参数：input 为预先生成的只读未排序输入；k 为取前 K 项的数量。
// 返回：含耗时、完整 Top-K、全量排序存储量和校验占位的结果。
static ExperimentSample runSortSample(const std::vector<Key> &input, int k) {
    std::vector<Key> sorted = input;  // 复制不进入计时，避免混入基准算法开销
    const Clock::time_point start = Clock::now();  // 纯排序计时起点
    std::sort(sorted.begin(), sorted.end(), std::greater<Key>());
    const Clock::time_point end = Clock::now();  // 纯排序计时终点

    ExperimentSample sample;  // 保存一次排序基线的计时外输出
    sample.elapsed_us = elapsedMicroseconds(start, end);
    sample.replaced = -1;
    sample.storage_bytes = input.size() * sizeof(Key);
    const std::size_t kept =
        std::min(static_cast<std::size_t>(k), sorted.size());  // 计时后复制的 Top-K 数量
    sample.keys.assign(sorted.begin(),
                       sorted.begin() + static_cast<std::ptrdiff_t>(kept));
    return sample;
}

// 功能：逐项读取共享输入并调用正式手写堆，记录包含建堆和最终整理的耗时。
// 参数：input 为预先生成的只读未排序输入；k 为候选保留数量。
// 返回：含耗时、完整 Top-K、候选存储量和替换次数的结果。
static ExperimentSample runHeapSample(const std::vector<Key> &input, int k) {
    TopK heap(k);  // 候选空间预留与排序组副本准备对称地置于计时之外
    const Clock::time_point start = Clock::now();  // 纯堆筛选计时起点
    for (const Key key : input) {  // key 为只读共享输入中的当前样本
        offer(heap, key);
    }
    finish(heap);
    const Clock::time_point end = Clock::now();  // 纯堆筛选计时终点

    ExperimentSample sample;  // 保存一次堆算法的计时外输出
    sample.elapsed_us = elapsedMicroseconds(start, end);
    sample.replaced = heap.replaced;
    sample.storage_bytes = static_cast<std::size_t>(k) * sizeof(Key);
    sample.keys = heap.data;
    return sample;
}

// 功能：在计时之外逐项核对排序与堆的完整 Top-K 结果。
// 参数：sort_sample 为排序结果；heap_sample 为堆结果；case_name 为当前组和轮次说明。
// 返回：无返回值；数量或任一项不符时抛出 TestFailure。
static void verifyExperimentPair(const ExperimentSample &sort_sample,
                                 const ExperimentSample &heap_sample,
                                 const std::string &case_name) {
    expectDescending(sort_sample.keys, case_name + ": 排序结果降序检查");
    expectDescending(heap_sample.keys, case_name + ": 堆结果降序检查");
    expectSameKeys(heap_sample.keys, sort_sample.keys, case_name);
    expect(heap_sample.replaced >= 0, case_name + ": 堆替换次数不应为负");
}

// 功能：输出一行无额外说明的标准 CSV 原始观测。
// 参数：series 为系列名；group 为当前 N/K；repeat 为轮次；order 为执行顺序；
//       algorithm 为算法名；storage_scope 为存储字段含义；sample 为本次观测。
// 返回：无返回值；写入标准输出。
static void printCsvRow(const char *series, const ExperimentGroup &group,
                        int repeat, const char *order, const char *algorithm,
                        const char *storage_scope, const ExperimentSample &sample) {
    std::cout << series << ',' << group.n << ',' << group.k << ',' << repeat << ','
              << order << ',' << algorithm << ',' << std::fixed
              << std::setprecision(3) << sample.elapsed_us << ',';
    if (sample.replaced < 0) {
        std::cout << "NA";
    } else {
        std::cout << sample.replaced;
    }
    std::cout << ',' << sample.storage_bytes << ',' << storage_scope << ','
              << (sample.verified ? 1 : 0) << '\n';
}

// 功能：计算微秒样本的算术平均值。
// 参数：values 为非空耗时序列。
// 返回：平均值，单位微秒。
static double meanTime(const std::vector<double> &values) {
    expect(!values.empty(), "meanTime: 样本不能为空");
    double sum = 0.0;  // 累计全部样本耗时
    for (const double value : values) {  // value 为当前待累加的原始耗时
        sum += value;
    }
    return sum / static_cast<double>(values.size());
}

// 功能：计算微秒样本的中位数。
// 参数：values 为非空耗时序列；传入副本以便排序而不改动原始记录。
// 返回：偶数样本取中间两项平均值，奇数样本取中间项。
static double medianTime(std::vector<double> values) {
    expect(!values.empty(), "medianTime: 样本不能为空");
    std::sort(values.begin(), values.end());
    const std::size_t middle = values.size() / 2;  // 中位元素下标（偶数时取右中位）
    if (values.size() % 2 == 0) {
        return (values[middle - 1] + values[middle]) / 2.0;
    }
    return values[middle];
}

// 功能：把当前组均值、中位数、加速比、替换数与存储量写入标准错误。
// 参数：series 为系列名；group 为 N/K；sort_times、heap_times 为两种算法原始耗时；
//       heap_replacements 为堆原始替换次数。
// 返回：无返回值；仅向标准错误输出摘要。
static void printGroupSummary(const char *series, const ExperimentGroup &group,
                              const std::vector<double> &sort_times,
                              const std::vector<double> &heap_times,
                              const std::vector<int> &heap_replacements) {
    const double sort_mean = meanTime(sort_times);  // 排序组平均耗时
    const double heap_mean = meanTime(heap_times);  // 堆组平均耗时
    const double sort_median = medianTime(sort_times);  // 排序组中位耗时
    const double heap_median = medianTime(heap_times);  // 堆组中位耗时
    const double sort_min =
        *std::min_element(sort_times.begin(), sort_times.end());  // 排序最小耗时
    const double sort_max =
        *std::max_element(sort_times.begin(), sort_times.end());  // 排序最大耗时
    const double heap_min =
        *std::min_element(heap_times.begin(), heap_times.end());  // 堆最小耗时
    const double heap_max =
        *std::max_element(heap_times.begin(), heap_times.end());  // 堆最大耗时
    const double speedup = heap_mean > 0.0 ? sort_mean / heap_mean : 0.0;  // 均值加速比
    double replaced_sum = 0.0;  // 用于计算平均替换次数的累计值
    for (const int count : heap_replacements) {  // count 为本轮替换次数
        replaced_sum += static_cast<double>(count);
    }
    const double replaced_mean =
        replaced_sum / static_cast<double>(heap_replacements.size());  // 平均替换次数
    const std::size_t sort_storage =
        static_cast<std::size_t>(group.n) * sizeof(Key);  // 全量排序元素存储量
    const std::size_t heap_storage =
        static_cast<std::size_t>(group.k) * sizeof(Key);  // 堆候选元素存储量

    std::cerr << "SUMMARY series=" << series << " n=" << group.n
              << " k=" << group.k << " repeats=" << EXPERIMENT_REPEATS << '\n'
              << "  SORT mean_us=" << sort_mean << " median_us=" << sort_median
              << " min_us=" << sort_min << " max_us=" << sort_max
              << " storage_bytes=" << sort_storage << '\n'
              << "  HEAP mean_us=" << heap_mean << " median_us=" << heap_median
              << " min_us=" << heap_min << " max_us=" << heap_max
              << " replaced_mean=" << replaced_mean
              << " storage_bytes=" << heap_storage << '\n'
              << "  SPEEDUP=" << speedup << " shared_input_bytes="
              << static_cast<std::size_t>(group.n) * sizeof(Key) << '\n';
}

// 功能：对一组 N/K 交替运行排序与堆各 10 次，校验后输出原始样本和摘要。
// 参数：series 为固定 K 或固定 N 系列名；group 为当前组合。
// 返回：无返回值；失败时抛出 TestFailure。
static void runExperimentGroup(const char *series, const ExperimentGroup &group) {
    const std::vector<Key> input = generateSamples(group.n, SEED);  // 共享输入，生成不计时
    std::vector<double> sort_times;  // 保存本组排序算法的十次原始耗时
    std::vector<double> heap_times;  // 保存本组堆算法的十次原始耗时
    std::vector<int> heap_replacements;  // 保存本组堆算法的十次替换次数
    sort_times.reserve(static_cast<std::size_t>(EXPERIMENT_REPEATS));
    heap_times.reserve(static_cast<std::size_t>(EXPERIMENT_REPEATS));
    heap_replacements.reserve(static_cast<std::size_t>(EXPERIMENT_REPEATS));

    std::cerr << "RUN series=" << series << " n=" << group.n << " k=" << group.k
              << " repeats=" << EXPERIMENT_REPEATS << '\n';

    for (int repeat = 1; repeat <= EXPERIMENT_REPEATS; ++repeat) {  // repeat 为一基轮次
        ExperimentSample sort_sample;  // 本轮全量排序观测
        ExperimentSample heap_sample;  // 本轮正式堆观测
        const char *order = "";        // 本轮两种算法的实际先后顺序

        if (repeat % 2 == 1) {
            order = "sort_first";
            sort_sample = runSortSample(input, group.k);
            heap_sample = runHeapSample(input, group.k);
        } else {
            order = "heap_first";
            heap_sample = runHeapSample(input, group.k);
            sort_sample = runSortSample(input, group.k);
        }

        const std::string case_name =
            std::string(series) + " n=" + std::to_string(group.n) +
            " k=" + std::to_string(group.k) + " repeat=" +
            std::to_string(repeat);  // 本轮完整用例说明
        verifyExperimentPair(sort_sample, heap_sample, case_name);
        sort_sample.verified = true;
        heap_sample.verified = true;

        if (repeat % 2 == 1) {
            printCsvRow(series, group, repeat, order, "sort", "full_sort_copy",
                        sort_sample);
            printCsvRow(series, group, repeat, order, "heap", "candidate_heap",
                        heap_sample);
        } else {
            printCsvRow(series, group, repeat, order, "heap", "candidate_heap",
                        heap_sample);
            printCsvRow(series, group, repeat, order, "sort", "full_sort_copy",
                        sort_sample);
        }

        sort_times.push_back(sort_sample.elapsed_us);
        heap_times.push_back(heap_sample.elapsed_us);
        heap_replacements.push_back(heap_sample.replaced);
    }

    for (std::size_t i = 1; i < heap_replacements.size(); ++i) {  // i 为相邻轮次下标
        expect(heap_replacements[i] == heap_replacements[0],
               std::string(series) + ": 相同输入每轮替换次数应一致");
    }
    printGroupSummary(series, group, sort_times, heap_times, heap_replacements);
    std::cout.flush();
}

// 功能：依次完成固定 K、固定 N 两系列共八组各十轮的 A2 对照实验。
// 参数：无参数。
// 返回：无返回值；向标准输出写原始 CSV，向标准错误写摘要。
static void runExperiments() {
    const std::array<ExperimentGroup, 4> fixed_k_groups = {{
        {10000, 10},
        {100000, 10},
        {1000000, 10},
        {10000000, 10},
    }};  // 固定 K=10，逐步扩大 N 的四个实验组
    const std::array<ExperimentGroup, 4> fixed_n_groups = {{
        {1000000, 10},
        {1000000, 100},
        {1000000, 1000},
        {1000000, 10000},
    }};  // 固定 N=1000000，逐步扩大 K 的四个实验组

    std::cerr << "CSV_LEGEND elapsed_us=algorithm_only; "
                 "replaced=heap_strict_replacements_or_NA; "
                 "storage_bytes=full_sort_copy_or_candidate_heap; "
                 "order=alternating_execution_order; "
                 "shared_input_bytes=experiment_only_not_candidate_storage\n";
    std::cout << "series,n,k,repeat,order,algorithm,elapsed_us,replaced,"
                 "storage_bytes,storage_scope,verified\n";
    std::cout.flush();

    for (const ExperimentGroup &group : fixed_k_groups) {  // group 为固定 K 系列当前组
        runExperimentGroup("fixed_k", group);
    }
    for (const ExperimentGroup &group : fixed_n_groups) {  // group 为固定 N 系列当前组
        runExperimentGroup("fixed_n", group);
    }
}

// 功能：按正确性优先的顺序运行全部 A2 验证并输出各阶段通过标记。
// 参数：无参数。
// 返回：无返回值；任一项失败时抛出 TestFailure。
static void runCorrectnessTests() {
    testConstantsAndRankKeys();
    std::cerr << "[PASS] constants_rank_keys\n";
    testRandomSequence();
    std::cerr << "[PASS] random_sequence\n";
    testTopKInterface();
    std::cerr << "[PASS] interface_and_invalid_parameters\n";
    testControlledBoundaries();
    std::cerr << "[PASS] controlled_boundaries\n";
    testMonotonicAndRankingExtremes();
    std::cerr << "[PASS] monotonic_and_ranking_extremes\n";
    testRandomAgainstSort();
    std::cerr << "[PASS] random_against_sort\n";
    testStreamTop();
    std::cerr << "[PASS] stream_top_and_replacements\n";
    testRealContest();
    std::cerr << "[PASS] real_contest_top10\n";
    testBillionRegression();
    std::cerr << "[PASS] billion_complete_1000_regression\n";
}

// 功能：独立运行 A2 正确性验证与两系列对照实验，无命令行参数。
// 参数：无参数。
// 返回：全部成功返回 0；正确性失败返回 1；意外异常返回 2。
int main() {
    std::cerr << std::fixed << std::setprecision(3);
    try {
        runCorrectnessTests();
        std::cerr << "[PASS] correctness_complete\n";
        runExperiments();
    } catch (const TestFailure &failure) {  // failure 为正确性命名的首个失败用例
        std::cerr << "[FAIL] " << failure.message << '\n';
        return 1;
    } catch (const std::exception &error) {  // error 为未预期的标准异常
        std::cerr << "[ERROR] unexpected exception: " << error.what() << '\n';
        return 2;
    }
    std::cerr << "[PASS] experiments_complete\n";
    return 0;
}
