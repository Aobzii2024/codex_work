import json
from verify import normal_scores
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "report" / "03-演示.html"
WORK = ROOT / "build" / "web"
WORK.mkdir(parents=True, exist_ok=True)
DATA = json.loads(
    (ROOT / "report" / "实验记录" / "旧版规范化基准.json").read_text(
        encoding="utf-8-sig"
    )
)["largest"]


NAMES = [
    "北门",
    "南门",
    "西门",
    "东门",
    "体育场",
    "计算机学科楼",
    "三食堂",
    "二食堂",
    "一食堂",
    "图书馆",
    "宿舍楼",
    "教学楼",
    "办公楼",
]
EDGES = [
    (0, 4),
    (0, 5),
    (4, 5),
    (4, 6),
    (5, 2),
    (5, 6),
    (5, 9),
    (6, 3),
    (6, 7),
    (3, 7),
    (2, 9),
    (2, 11),
    (9, 7),
    (9, 10),
    (9, 11),
    (7, 10),
    (10, 11),
    (10, 8),
    (11, 12),
    (11, 1),
    (11, 8),
    (12, 1),
    (8, 1),
]
ALL = (1 << 13) - 1
DOORS = 15
SPOTS = ALL ^ DOORS
EXAMPLE_SINGLE = (0, 4, 5, 6, 7, 9, 10, 8, 11, 12, 1)
EXAMPLE_PAIR = ((0, 4, 6, 5, 9, 2), (1, 12, 11, 8, 10, 7, 3))


def path_names(path):
    return " → ".join(NAMES[node] for node in path)


def popcount(value):
    return value.bit_count()


def reference_campus(closed_index):
    adjacency = [[] for _ in range(13)]
    for index, (a, b) in enumerate(EDGES):
        if index == closed_index:
            continue
        adjacency[a].append(b)
        adjacency[b].append(a)

    singles = []
    north = []
    other = []
    calls = 0

    def dfs(start, current, path, mask):
        nonlocal calls
        calls += 1
        if current < 4 and current > start:
            if (mask & SPOTS) == SPOTS:
                singles.append((tuple(path), mask, "-".join(map(str, path))))
            if popcount(mask & DOORS) == 2:
                record = (tuple(path), mask, "-".join(map(str, path)))
                (north if (mask & 1) else other).append(record)
        if ((DOORS & ~mask) >> (start + 1)) == 0:
            return
        for nxt in adjacency[current]:
            bit = 1 << nxt
            if mask & bit:
                continue
            path.append(nxt)
            dfs(start, nxt, path, mask | bit)
            path.pop()

    for start in (0, 1, 2):
        dfs(start, start, [start], 1 << start)

    pairs = []
    comparisons = 0
    for a_path, a_mask, a_key in north:
        missing = ALL ^ a_mask
        for b_path, b_mask, b_key in other:
            comparisons += 1
            if b_mask == missing:
                pairs.append(
                    (
                        (a_path, a_mask, a_key),
                        (b_path, b_mask, b_key),
                        a_key + "|" + b_key,
                    )
                )

    return {
        "singles": singles,
        "north": north,
        "other": other,
        "pairs": pairs,
        "calls": calls,
        "comparisons": comparisons,
    }


EXACT_RULES = []


def make_heap_items():
    items = []
    for ticket, cents in enumerate(normal_scores(), 1):
        key = (cents << 16) | (65535 - ticket)
        items.append({"ticket": ticket, "cents": cents, "key": key})
    return items


HEAP_ITEMS = make_heap_items()


def sift_down(heap, start):
    position = start
    item = heap[position]
    child = position * 2 + 1
    while child < len(heap):
        right = child + 1
        if right < len(heap) and heap[right]["key"] < heap[child]["key"]:
            child = right
        if item["key"] <= heap[child]["key"]:
            break
        heap[position] = heap[child]
        position = child
        child = position * 2 + 1
    heap[position] = item


def make_heap_snapshots(needed):
    heap = []
    replaced = 0
    comparisons = 0
    snapshots = {0: {"heap": [], "replaced": 0, "comparisons": 0, "action": "empty"}}
    for n in range(1, 10001):
        item = HEAP_ITEMS[n - 1]
        if n < 10:
            heap.append(item)
            action = "collect"
        elif n == 10:
            heap.append(item)
            for position in range(len(heap) // 2 - 1, -1, -1):
                sift_down(heap, position)
            action = "build"
        else:
            comparisons += 1
            if item["key"] > heap[0]["key"]:
                heap[0] = item
                sift_down(heap, 0)
                replaced += 1
                action = "replace"
            else:
                action = "skip"
        if n in needed:
            snapshots[n] = {
                "heap": [dict(value) for value in heap],
                "replaced": replaced,
                "comparisons": comparisons,
                "action": action,
            }
    return snapshots


def score_text(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def set_input(page, selector, value, event_name="change"):
    page.locator(selector).evaluate(
        "(el, payload) => { el.value = String(payload.value); el.dispatchEvent(new Event(payload.eventName, {bubbles: true})); }",
        {"value": value, "eventName": event_name},
    )


def assert_true(condition, message):
    if not condition:
        raise AssertionError(message)


def expect_eq(actual, expected, message):
    if actual != expected:
        raise AssertionError(
            f"{message}\n  actual:   {actual!r}\n  expected: {expected!r}"
        )


class Checker:
    def __init__(self):
        self.passed = []
        self.console_errors = []
        self.page_errors = []
        self.requests = []

    def mark(self, name):
        self.passed.append(name)
        print(f"PASS {name}")

    def ensure_clean_runtime(self, page):
        expect_eq(self.console_errors, [], "console errors")
        expect_eq(self.page_errors, [], "page errors")


def wait_for_condition(page, expression, timeout=5000):
    page.wait_for_function(expression, timeout=timeout)


def main():
    checker = Checker()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context(
            viewport={"width": 1600, "height": 1000}, device_scale_factor=1
        )
        page = context.new_page()
        page.on(
            "console",
            lambda msg: (
                checker.console_errors.append(msg.text) if msg.type == "error" else None
            ),
        )
        page.on("pageerror", lambda err: checker.page_errors.append(str(err)))
        page.on("request", lambda req: checker.requests.append(req.url))

        page.goto(HTML.as_uri(), wait_until="load")
        page.wait_for_timeout(150)

        # --------------------------------------------------------------
        # Offline / initial state
        # --------------------------------------------------------------
        expect_eq(
            checker.requests, [HTML.as_uri()], "only the local file should be requested"
        )
        checker.ensure_clean_runtime(page)
        checker.mark("offline-load-only-local-request")

        expect_eq(page.locator("html").get_attribute("lang"), "zh-CN", "html lang")
        expect_eq(
            page.locator("#tab-heap").get_attribute("aria-selected"),
            "true",
            "initial tab selected",
        )
        expect_eq(page.locator("#panel-heap").is_visible(), True, "heap panel visible")
        for panel_id in ("panel-billion", "panel-single", "panel-pair"):
            expect_eq(
                page.locator(f"#{panel_id}").is_visible(),
                False,
                f"{panel_id} initially hidden",
            )

        # Accessibility basics
        unnamed_buttons = page.locator("button").evaluate_all(
            """els => els.filter(el => {
                const name = (el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || '').trim();
                return !name;
            }).map(el => el.id || el.className || el.outerHTML.slice(0, 60))"""
        )
        expect_eq(unnamed_buttons, [], "all buttons have accessible names")
        unlabeled_controls = page.locator("select, input").evaluate_all(
            """els => els.filter(el => {
                if (el.getAttribute('aria-label')) return false;
                if (el.id && document.querySelector(`label[for="${el.id}"]`)) return false;
                if (el.closest('label')) return false;
                return true;
            }).map(el => el.id || el.outerHTML.slice(0, 80))"""
        )
        expect_eq(unlabeled_controls, [], "all form controls have labels")
        expect_eq(
            page.locator("[role=tab][aria-controls]").count(), 4, "tab controls count"
        )
        expect_eq(
            page.locator("[role=tabpanel][aria-labelledby]").count(),
            4,
            "tabpanel count",
        )
        checker.mark("semantics-and-accessible-controls")

        # --------------------------------------------------------------
        # A2 Heap: exact snapshots and all controls
        # --------------------------------------------------------------
        ranked = sorted(HEAP_ITEMS, key=lambda row: (-row["cents"], row["ticket"]))
        final_winners = [
            (str(i), f"{v['ticket']:05}", f"{v['cents']/100:.2f}", "堆顶" if i==10 else "")
            for i, v in enumerate(ranked[:10], 1)
        ]
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "10,000",
            "heap initial processed",
        )
        expect_eq(
            page.locator("#heapRootValue").inner_text(),
            "#04524 · 95.18",
            "heap initial root",
        )
        expect_eq(
            page.locator("#heapReplaced").inner_text(), "67", "heap initial replaced"
        )
        expect_eq(
            page.locator("#heapCompared").inner_text(), "9,990", "heap initial compared"
        )
        rows = page.locator("#topRows tr").evaluate_all(
            "rows => rows.map(row => Array.from(row.cells).map(cell => cell.innerText.trim()))"
        )
        expect_eq([tuple(row) for row in rows], final_winners, "final top-10 rows")
        heap_note = page.locator("#heapNote").inner_text()
        assert_true("堆顶对应当前第 10 名" in heap_note, f"heap note wrong: {heap_note}")
        expect_eq(
            page.locator("#heapStageBadge").inner_text(),
            "读取完成",
            "final stage badge",
        )
        expect_eq(
            page.locator("#heapActionBadge").inner_text(),
            "直接跳过",
            "final action badge",
        )
        checker.mark("a2-final-results-and-threshold")

        needed_snapshots = {0, 1, 9, 10, 11, 12, 16, 18, 100, 5000, 6668, 8164, 8165, 10000}
        snapshots = make_heap_snapshots(needed_snapshots)
        action_badges = {
            "empty": "等待输入",
            "collect": "收满候选",
            "build": "线性建堆",
            "replace": "替换并下沉",
            "skip": "直接跳过",
        }
        for n in sorted(needed_snapshots):
            set_input(page, "#heapSlider", n, "input")
            snapshot = snapshots[n]
            expect_eq(
                page.locator("#heapProcessed").inner_text().replace(",", ""),
                str(n),
                f"heap processed at {n}",
            )
            expect_eq(
                page.locator("#heapReplaced").inner_text().replace(",", ""),
                str(snapshot["replaced"]),
                f"heap replaced at {n}",
            )
            expect_eq(
                page.locator("#heapCompared").inner_text().replace(",", ""),
                str(snapshot["comparisons"]),
                f"heap compared at {n}",
            )
            if n < 10:
                expect_eq(
                    page.locator("#heapRootValue").inner_text(),
                    "未满 10 人",
                    f"heap root at {n}",
                )
            else:
                root = snapshot["heap"][0]
                expect_eq(
                    page.locator("#heapRootValue").inner_text(),
                    f"#{root['ticket']:05d} · {score_text(root['cents'])}",
                    f"heap root at {n}",
                )
            expected_ticket = "—" if n == 0 else f"#{HEAP_ITEMS[n - 1]['ticket']:05d}"
            expected_score = "—" if n == 0 else score_text(HEAP_ITEMS[n - 1]["cents"])
            expected_key = "—" if n == 0 else f"{HEAP_ITEMS[n - 1]['key']:,}"
            expect_eq(
                page.locator("#heapStreamTicket").inner_text(),
                expected_ticket,
                f"heap stream ticket at {n}",
            )
            expect_eq(
                page.locator("#heapStreamScore").inner_text(),
                expected_score,
                f"heap stream score at {n}",
            )
            expect_eq(
                page.locator("#heapStreamKey").inner_text(),
                expected_key,
                f"heap stream key at {n}",
            )
            expect_eq(
                page.locator("#heapActionBadge").inner_text(),
                action_badges[snapshot["action"]],
                f"heap action at {n}",
            )

            sorted_heap = sorted(
                snapshot["heap"], key=lambda item: item["key"], reverse=True
            )
            dom_rows = page.locator("#topRows tr").evaluate_all(
                "rows => rows.map(row => Array.from(row.cells).map(cell => cell.innerText.trim()))"
            )
            for rank in range(10):
                if rank < len(sorted_heap):
                    item = sorted_heap[rank]
                    expect_eq(
                        dom_rows[rank][0], str(rank + 1), f"rank {rank + 1} at {n}"
                    )
                    expect_eq(
                        dom_rows[rank][1],
                        f"{item['ticket']:05d}",
                        f"ticket row {rank + 1} at {n}",
                    )
                    expect_eq(
                        dom_rows[rank][2],
                        score_text(item["cents"]),
                        f"score row {rank + 1} at {n}",
                    )
                    if n >= 10 and rank == 9:
                        expect_eq(dom_rows[rank][3], "堆顶", f"root row marker at {n}")
                else:
                    expect_eq(
                        dom_rows[rank][:3],
                        [str(rank + 1), "—", "—"],
                        f"empty row {rank + 1} at {n}",
                    )

            tree_nodes = page.locator("#heapSvg .heap-node").evaluate_all(
                """nodes => nodes.map(node => ({
                    ticket: node.querySelector('.heap-ticket').textContent,
                    score: node.querySelector('.heap-score').textContent,
                }))"""
            )
            expected_tree = [
                {"ticket": f"#{item['ticket']:05d}", "score": score_text(item["cents"])}
                for item in snapshot["heap"]
            ]
            expect_eq(tree_nodes, expected_tree, f"heap tree order at {n}")
            if n >= 10:
                keys = [item["key"] for item in snapshot["heap"]]
                for child in range(1, len(keys)):
                    parent = (child - 1) // 2
                    assert_true(
                        keys[parent] <= keys[child], f"min-heap invariant at {n}"
                    )

            if n == 0:
                expect_eq(
                    page.locator("#heapPrev").is_disabled(), True, "prev disabled at 0"
                )
                expect_eq(
                    page.locator("#heapNext").is_disabled(), False, "next enabled at 0"
                )
            if n == 10000:
                expect_eq(
                    page.locator("#heapNext").is_disabled(),
                    True,
                    "next disabled at end",
                )
                expect_eq(
                    page.locator("#heapNextReplace").is_disabled(),
                    True,
                    "next replace disabled at end",
                )
            if n in (6668, 8164, 8165):
                expect_eq(
                    page.locator("#heapNextReplace").is_disabled(),
                    n == 8165,
                    f"next replace at {n}",
                )

        checker.mark("a2-heap-snapshots-minheap-and-tree")

        # Navigation controls and playback
        page.locator("[data-heap-jump='0']").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "0",
            "reset to zero via quick button",
        )
        page.locator("#heapNext").click()
        expect_eq(page.locator("#heapProcessed").inner_text(), "1", "next one person")
        page.locator("#heapPrev").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(), "0", "previous one person"
        )
        page.locator("[data-heap-jump='10']").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(), "10", "quick jump to build"
        )
        page.locator("#heapNextReplace").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "11",
            "next replacement from build",
        )
        set_input(page, "#heapSlider", 12, "input")
        page.locator("#heapNextReplace").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "13",
            "next replacement from 12",
        )
        page.locator("[data-heap-jump='first']").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "11",
            "first replacement quick jump",
        )
        page.locator("#heapReset").click()
        expect_eq(page.locator("#heapProcessed").inner_text(), "0", "reset button")

        page.locator("#heapPlay").click()
        wait_for_condition(
            page, "() => Number(document.getElementById('heapSlider').value) >= 12"
        )
        playing_label = page.locator("#heapPlay").inner_text()
        expect_eq(playing_label, "暂停播放", "play button toggles to pause")
        page.locator("#heapPlay").click()
        paused_value = page.locator("#heapSlider").input_value()
        page.wait_for_timeout(850)
        expect_eq(
            page.locator("#heapSlider").input_value(),
            paused_value,
            "paused playback stays stable",
        )
        page.locator("[data-heap-jump='10000']").click()
        page.locator("#heapPlay").click()
        expect_eq(
            page.locator("#heapProcessed").inner_text(),
            "10",
            "replay from end restarts at build",
        )
        page.locator("#heapPlay").click()
        page.locator("[data-heap-jump='10000']").click()
        checker.mark("a2-heap-navigation-and-playback")

        # --------------------------------------------------------------
        # A2 Billion: pagination, all 1000 values, duplicate detail
        # --------------------------------------------------------------
        page.locator("#tab-billion").click()
        expect_eq(
            page.locator("#panel-billion").is_visible(), True, "billion panel visible"
        )
        expect_eq(page.locator("#billionMax").inner_text(), "1073741823", "billion max")
        expect_eq(
            page.locator("#billionLast").inner_text(), "1073740819", "billion last"
        )
        expect_eq(page.locator("#billionCount").inner_text(), "1,000", "billion count")
        expect_eq(
            page.locator("#billionSortCheck").inner_text(), "通过", "billion sort check"
        )
        assert_true(
            "数据来自已核验的千项基准" in page.locator("#panel-billion").inner_text(),
            "source label missing",
        )
        ends = [int(v) for v in page.locator("#billionEnds span").all_inner_texts()]
        expect_eq(ends, DATA[:3] + DATA[-3:], "billion first and last three")
        assert_true(not page.locator("#billionGrid").is_visible(), "archive should start closed")
        page.locator("#billionArchive summary").click()
        expect_eq(
            page.locator("#billionRange").inner_text(),
            "第 1–20 项 / 共 1,000 项",
            "billion initial range",
        )
        grid_values = page.locator("#billionGrid .bi-value").all_inner_texts()
        expect_eq(
            grid_values,
            [str(value) for value in DATA[:20]],
            "billion first page values",
        )
        expect_eq(
            page.locator("#billionDetail .detail-value").inner_text(),
            str(DATA[0]),
            "billion selected first value",
        )
        expect_eq(
            page.locator("#billionPageLabel").inner_text(),
            "第 1 / 50 页 · 每页 20 项",
            "billion initial page label",
        )

        page.locator("#billionNext").click()
        expect_eq(
            page.locator("#billionRange").inner_text(),
            "第 21–40 项 / 共 1,000 项",
            "billion page 2 range",
        )
        expect_eq(
            page.locator("#billionGrid .bi-value").all_inner_texts(),
            [str(v) for v in DATA[20:40]],
            "billion page 2 values",
        )

        page.locator("#billionLastBtn").click()
        expect_eq(
            page.locator("#billionRange").inner_text(),
            "第 981–1,000 项 / 共 1,000 项",
            "billion last range",
        )
        expect_eq(
            page.locator("#billionPageLabel").inner_text(),
            "第 50 / 50 页 · 每页 20 项",
            "billion last page label",
        )
        last_values = page.locator("#billionGrid .bi-value").all_inner_texts()
        expect_eq(
            last_values, [str(v) for v in DATA[980:1000]], "billion last page values"
        )
        expect_eq(
            page.locator("#billionDetail .detail-value").inner_text(),
            "1073740819",
            "billion last selected value",
        )
        expect_eq(
            page.locator(
                "#billionGrid .billion-item[aria-pressed='true'] .bi-rank"
            ).inner_text(),
            "#1000",
            "billion last selected item",
        )

        set_input(page, "#billionJumpInput", 128, "input")
        page.locator("#billionJumpBtn").click()
        expect_eq(
            page.locator("#billionRange").inner_text(),
            "第 121–140 项 / 共 1,000 项",
            "billion jump range",
        )
        expect_eq(
            page.locator("#billionDetail .detail-value").inner_text(),
            str(DATA[127]),
            "billion jump value",
        )
        expect_eq(
            page.locator(
                "#billionGrid .billion-item[aria-pressed='true'] .bi-rank"
            ).inner_text(),
            "#0128",
            "billion jump selected item",
        )

        # Enter key jump
        page.locator("#billionJumpInput").fill("1000")
        page.locator("#billionJumpInput").press("Enter")
        expect_eq(
            page.locator("#billionDetail .detail-value").inner_text(),
            "1073740819",
            "billion Enter jump",
        )

        # Duplicate item detail
        page.locator("#billionFirstBtn").click()
        page.locator("#billionGrid .billion-item[data-rank='5']").click()
        detail = page.locator("#billionDetail").inner_text().replace("\n", " ")
        assert_true(
            "1073741820" in detail
            and "出现 2 次" in detail
            and "第 4 项" in detail
            and "第 5 项" in detail,
            detail,
        )
        expect_eq(
            page.locator(
                "#billionGrid .billion-item[data-rank='5'] .bi-repeat"
            ).inner_text(),
            "重复 ×2",
            "billion duplicate badge",
        )

        # Page size 100 and traverse all 1000 values.
        set_input(page, "#billionPageSize", 100, "change")
        expect_eq(
            page.locator("#billionPageLabel").inner_text(),
            "第 1 / 10 页 · 每页 100 项",
            "billion 100 per page",
        )
        collected = []
        for page_number in range(1, 11):
            if page_number > 1:
                page.locator("#billionNext").click()
            page_values = [
                int(v) for v in page.locator("#billionGrid .bi-value").all_inner_texts()
            ]
            expect_eq(len(page_values), 100, f"billion page {page_number} length")
            collected.extend(page_values)
        expect_eq(collected, DATA, "all 1000 values shown through pagination")
        expect_eq(
            page.locator("#billionNext").is_disabled(),
            True,
            "billion next disabled on last page",
        )
        set_input(page, "#billionPageSize", 20, "change")
        page.locator("#billionFirstBtn").click()
        checker.mark("a2-billion-all-1000-pages-duplicates")

        # --------------------------------------------------------------
        # B2 reference and baseline UI
        # --------------------------------------------------------------
        reference_base = reference_campus(-1)
        example_single_key = "-".join(map(str, EXAMPLE_SINGLE))
        example_pair_key = "|".join("-".join(map(str, path)) for path in EXAMPLE_PAIR)
        assert_true(
            any(
                record[2] == example_single_key for record in reference_base["singles"]
            ),
            "reference single example",
        )
        assert_true(
            any(record[2] == example_pair_key for record in reference_base["pairs"]),
            "reference pair example",
        )

        page.locator("#tab-single").click()
        expect_eq(
            page.locator("#panel-single").is_visible(), True, "single panel visible"
        )
        expect_eq(
            page.locator(".intro-badges [data-bind='singleNorm']").first.inner_text(),
            "45",
            "single baseline 45",
        )
        expect_eq(
            page.locator(
                ".intro-badges [data-bind='singleDirected']"
            ).first.inner_text(),
            "90",
            "single baseline 90",
        )
        expect_eq(
            page.locator(".intro-badges [data-bind='pairNorm']").first.inner_text(),
            "10",
            "pair baseline count shown in single",
        )
        expect_eq(
            page.locator("#singlePosition").inner_text(),
            "06",
            "single default example index",
        )
        expect_eq(
            page.locator("#singleExampleNote").is_visible(),
            True,
            "single example note visible",
        )
        expect_eq(
            page.locator("#singlePath").get_attribute("aria-label"),
            path_names(EXAMPLE_SINGLE),
            "single example path",
        )
        baseline_single_options = page.locator("#singleSelect option").evaluate_all(
            "els => els.map(el => el.value)"
        )
        expect_eq(
            baseline_single_options,
            [record[2] for record in reference_base["singles"]],
            "single option full ordered set",
        )
        baseline_pair_options = page.locator("#pairSelect option").evaluate_all(
            "els => els.map(el => el.value)"
        )
        expect_eq(
            baseline_pair_options,
            [record[2] for record in reference_base["pairs"]],
            "pair option full ordered set",
        )
        expect_eq(
            page.locator(".road-select-input").first.locator("option").count(),
            24,
            "road options count",
        )
        checker.mark("b2-baseline-counts-and-example")

        # SVG geometry: 23 roads, 13 nodes, labels fit, no overlaps, within viewBox.
        svg_geometry = page.locator("#singleMap").evaluate(
            """svg => {
                const shapes = Array.from(svg.querySelectorAll('.map-node')).map(node => {
                    const shape = node.querySelector('.node-shape').getBBox();
                    const label = node.querySelector('.node-label').getBBox();
                    return {
                        x: shape.x, y: shape.y, right: shape.x + shape.width, bottom: shape.y + shape.height,
                        labelX: label.x, labelY: label.y, labelRight: label.x + label.width, labelBottom: label.y + label.height,
                        name: node.querySelector('.node-label').textContent,
                    };
                });
                const overlaps = [];
                for (let i = 0; i < shapes.length; i += 1) {
                    for (let j = i + 1; j < shapes.length; j += 1) {
                        const a = shapes[i], b = shapes[j];
                        if (a.x < b.right && a.right > b.x && a.y < b.bottom && a.bottom > b.y) {
                            overlaps.push([a.name, b.name]);
                        }
                    }
                }
                const labelsFit = shapes.every(s => s.labelX >= s.x && s.labelRight <= s.right && s.labelY >= s.y && s.labelBottom <= s.bottom);
                const inside = shapes.every(s => s.x >= 0 && s.y >= 0 && s.right <= 680 && s.bottom <= 620);
                return {
                    roads: svg.querySelectorAll('.road-edge').length,
                    nodes: shapes.length,
                    overlaps,
                    labelsFit,
                    inside,
                };
            }"""
        )
        expect_eq(svg_geometry["roads"], 23, "SVG road count")
        expect_eq(svg_geometry["nodes"], 13, "SVG node count")
        expect_eq(svg_geometry["overlaps"], [], "SVG node overlaps")
        expect_eq(svg_geometry["labelsFit"], True, "SVG labels fit in nodes")
        expect_eq(svg_geometry["inside"], True, "SVG nodes within viewBox")
        checker.mark("b2-svg-geometry")

        # All 45 single routes, line by line, including intermediate doors and masks.
        single_records = reference_base["singles"]
        intermediate_checked = 0
        for index, (path, mask, key) in enumerate(single_records):
            set_input(page, "#singleSelect", key, "change")
            expect_eq(
                page.locator("#singlePath").get_attribute("aria-label"),
                path_names(path),
                f"single path {index + 1}",
            )
            expect_eq(
                page.locator("#singlePosition").inner_text(),
                f"{index + 1:02d}",
                f"single position {index + 1}",
            )
            expect_eq(
                page.locator("#singleMapBadge").inner_text(),
                f"路线 {index + 1:02d} / 45",
                f"single map badge {index + 1}",
            )
            expect_eq(
                page.locator("#singleMap .map-node.tone-a").count(),
                len(path),
                f"single map active nodes {index + 1}",
            )
            expect_eq(
                page.locator("#singleMap .route-line.tone-a").count(),
                len(path) - 1,
                f"single map active edges {index + 1}",
            )
            badge_orders = sorted(
                int(value)
                for value in page.locator(
                    "#singleMap .node-badge-text"
                ).all_text_contents()
            )
            expect_eq(
                badge_orders,
                list(range(1, len(path) + 1)),
                f"single map orders {index + 1}",
            )
            expect_eq(
                page.locator("#singleMaskPanel .bit-cell.bit-1").count(),
                popcount(mask),
                f"single mask ones {index + 1}",
            )
            caption = page.locator("#singleMaskPanel .mask-caption").inner_text()
            assert_true(
                f"mask = {mask}" in caption, f"single mask text {index + 1}: {caption}"
            )
            assert_true(
                "覆盖 9 个景点 ✓" in page.locator("#singleMaskPanel").inner_text(),
                f"single coverage {index + 1}",
            )
            expect_eq(
                page.locator("#singleExampleNote").is_visible(),
                key == example_single_key,
                f"example note visibility {index + 1}",
            )
            internal_doors = [node for node in path[1:-1] if node < 4]
            if internal_doors:
                intermediate_checked += 1
                insight = page.locator("#singleInsight").inner_text()
                assert_true(
                    "途中校门" in insight,
                    f"intermediate door insight {index + 1}: {insight}",
                )
                expect_eq(
                    page.locator("#singlePath .path-node.is-intermediate-door").count(),
                    len(internal_doors),
                    f"intermediate door styling {index + 1}",
                )
            else:
                assert_true(
                    "端点校门" in page.locator("#singleInsight").inner_text(),
                    f"endpoint insight {index + 1}",
                )
        assert_true(
            intermediate_checked > 0, "reference has routes passing through other doors"
        )
        set_input(page, "#singleSelect", single_records[0][2], "change")
        expect_eq(
            page.locator("#singlePrev").is_disabled(),
            True,
            "single prev disabled at first",
        )
        page.locator("#singleNext").click()
        expect_eq(
            page.locator("#singleSelect").input_value(),
            single_records[1][2],
            "single next button",
        )
        page.locator("#singlePrev").click()
        expect_eq(
            page.locator("#singleSelect").input_value(),
            single_records[0][2],
            "single prev button",
        )
        checker.mark("b2-all-45-single-routes-and-masks")

        # All 10 pair results, bitmask complement, SVG highlighting.
        page.locator("#tab-pair").click()
        expect_eq(page.locator("#panel-pair").is_visible(), True, "pair panel visible")
        expect_eq(
            page.locator(".intro-badges [data-bind='pairNorm']").first.inner_text(),
            "10",
            "pair baseline 10",
        )
        expect_eq(
            page.locator(".intro-badges [data-bind='pairDirected']").first.inner_text(),
            "40",
            "pair baseline 40",
        )
        expect_eq(
            page.locator("#pairPosition").inner_text(),
            "06",
            "pair default example index",
        )
        expect_eq(
            page.locator("#pairExampleNote").is_visible(),
            True,
            "pair example note visible",
        )
        pair_records = reference_base["pairs"]
        for index, (a_record, b_record, key) in enumerate(pair_records):
            a_path, a_mask, _ = a_record
            b_path, b_mask, _ = b_record
            set_input(page, "#pairSelect", key, "change")
            labels = page.locator("#pairTrips .trip-block .route-path").evaluate_all(
                "els => els.map(el => el.getAttribute('aria-label'))"
            )
            expect_eq(
                labels,
                [path_names(a_path), path_names(b_path)],
                f"pair paths {index + 1}",
            )
            expect_eq(
                page.locator("#pairPosition").inner_text(),
                f"{index + 1:02d}",
                f"pair position {index + 1}",
            )
            expect_eq(
                page.locator("#pairMapBadge").inner_text(),
                f"方案 {index + 1:02d} / 10",
                f"pair map badge {index + 1}",
            )
            expect_eq(
                page.locator("#pairExampleNote").is_visible(),
                key == example_pair_key,
                f"pair example visibility {index + 1}",
            )
            assert_true(
                0 in a_path and 0 not in b_path, f"north path placement {index + 1}"
            )
            assert_true(
                len({a_path[0], a_path[-1], b_path[0], b_path[-1]}) == 4,
                f"four doors {index + 1}",
            )
            assert_true(
                (a_mask | b_mask) == ALL and (a_mask & b_mask) == 0,
                f"complement masks {index + 1}",
            )
            expect_eq(
                page.locator("#pairMap .map-node.tone-a").count(),
                len(a_path),
                f"pair A active nodes {index + 1}",
            )
            expect_eq(
                page.locator("#pairMap .map-node.tone-b").count(),
                len(b_path),
                f"pair B active nodes {index + 1}",
            )
            expect_eq(
                page.locator("#pairMap .route-line.tone-a").count(),
                len(a_path) - 1,
                f"pair A edges {index + 1}",
            )
            expect_eq(
                page.locator("#pairMap .route-line.tone-b").count(),
                len(b_path) - 1,
                f"pair B edges {index + 1}",
            )
            expect_eq(
                page.locator("#pairMap .map-node").count(),
                13,
                f"pair map all nodes {index + 1}",
            )
            expect_eq(
                page.locator(
                    "#pairMap .map-node.tone-a, #pairMap .map-node.tone-b"
                ).count(),
                13,
                f"pair map all colored {index + 1}",
            )
            expect_eq(
                page.locator("#pairMaskPanel .bit-grid").count(),
                3,
                f"pair mask rows {index + 1}",
            )
            expect_eq(
                page.locator("#pairMaskPanel .bit-cell.matched").count(),
                26,
                f"pair mask all bits matched {index + 1}",
            )
            mask_text = page.locator("#pairMaskPanel .mask-equation").last.inner_text()
            assert_true(
                f"ALL ^ {a_mask} = {ALL ^ a_mask}" in mask_text
                and f"B = {b_mask}" in mask_text,
                f"mask equation {index + 1}: {mask_text}",
            )
            assert_true(
                "B.mask == missing ✓" in page.locator("#pairMaskPanel").inner_text(),
                f"pair match label {index + 1}",
            )
        set_input(page, "#pairSelect", pair_records[0][2], "change")
        expect_eq(
            page.locator("#pairPrev").is_disabled(), True, "pair prev disabled at first"
        )
        page.locator("#pairNext").click()
        expect_eq(
            page.locator("#pairSelect").input_value(),
            pair_records[1][2],
            "pair next button",
        )
        page.locator("#pairPrev").click()
        expect_eq(
            page.locator("#pairSelect").input_value(),
            pair_records[0][2],
            "pair prev button",
        )
        checker.mark("b2-all-10-pairs-and-complement-masks")

        # --------------------------------------------------------------
        # B2 dynamic road recomputation for all 23 single-edge closures
        # --------------------------------------------------------------
        page.locator("#tab-single").click()
        for edge_index, (a, b) in enumerate(EDGES):
            expected = reference_campus(edge_index)
            set_input(page, "#singleRoadSelect", edge_index, "change")
            expect_eq(
                page.locator("#pairRoadSelect").input_value(),
                str(edge_index),
                f"road selects synced {edge_index}",
            )
            expected_single_keys = [record[2] for record in expected["singles"]]
            expected_pair_keys = [record[2] for record in expected["pairs"]]
            actual_single_keys = page.locator("#singleSelect option").evaluate_all(
                "els => els.map(el => el.value)"
            )
            actual_pair_keys = page.locator("#pairSelect option").evaluate_all(
                "els => els.map(el => el.value)"
            )
            expect_eq(
                actual_single_keys,
                expected_single_keys,
                f"closure {edge_index} complete single set",
            )
            expect_eq(
                actual_pair_keys,
                expected_pair_keys,
                f"closure {edge_index} complete pair set",
            )
            for bind, value in (
                ("singleNorm", len(expected["singles"])),
                ("singleDirected", len(expected["singles"]) * 2),
                ("pairNorm", len(expected["pairs"])),
                ("pairDirected", len(expected["pairs"]) * 4),
                ("candNorth", len(expected["north"])),
                ("candOther", len(expected["other"])),
                ("pairComparisons", expected["comparisons"]),
            ):
                text = (
                    page.locator(f"[data-bind='{bind}']")
                    .first.inner_text()
                    .replace(",", "")
                )
                expect_eq(text, str(value), f"closure {edge_index} {bind}")
            expected_status = f"已封：{NAMES[a]} — {NAMES[b]}"
            expect_eq(
                page.locator("#singleRoadStatus").inner_text(),
                expected_status,
                f"closure status single {edge_index}",
            )
            expect_eq(
                page.locator("#pairRoadStatus").inner_text(),
                expected_status,
                f"closure status pair {edge_index}",
            )
            expect_eq(
                page.locator("#singleMap .road-edge.is-closed").count(),
                1,
                f"single closed edge draw {edge_index}",
            )
            expect_eq(
                page.locator("#pairMap .road-edge.is-closed").count(),
                1,
                f"pair closed edge draw {edge_index}",
            )
            closed_draw = page.locator("#singleMap .road-edge.is-closed").get_attribute(
                "data-edge"
            )
            expect_eq(
                closed_draw, str(edge_index), f"single closed edge index {edge_index}"
            )
            expect_eq(
                page.locator("#singleRecomputeBadge").inner_text(),
                "封路重算",
                f"single recompute badge {edge_index}",
            )
            expect_eq(
                page.locator("#pairRecomputeBadge").inner_text(),
                "封路重算",
                f"pair recompute badge {edge_index}",
            )
            expect_eq(
                page.locator("#singleNoSolution").is_visible(),
                len(expected["singles"]) == 0,
                f"single no-solution {edge_index}",
            )
            expect_eq(
                page.locator("#singleEmpty").is_visible(),
                len(expected["singles"]) == 0,
                f"single empty state {edge_index}",
            )
            if len(expected["singles"]) == 0:
                expect_eq(
                    page.locator("#singleMap .map-node.tone-a").count(),
                    0,
                    f"single empty map {edge_index}",
                )
            page.locator("#tab-pair").click()
            expect_eq(
                page.locator("#pairNoSolution").is_visible(),
                len(expected["pairs"]) == 0,
                f"pair no-solution {edge_index}",
            )
            expect_eq(
                page.locator("#pairEmpty").is_visible(),
                len(expected["pairs"]) == 0,
                f"pair empty state {edge_index}",
            )
            if len(expected["pairs"]) == 0:
                expect_eq(
                    page.locator(
                        "#pairMap .map-node.tone-a, #pairMap .map-node.tone-b"
                    ).count(),
                    0,
                    f"pair empty map {edge_index}",
                )
            page.locator("#tab-single").click()
            recompute_note = page.locator("#singleRecomputeNote").inner_text()
            assert_true(
                "已移除路段" in recompute_note,
                f"recompute note {edge_index}: {recompute_note}",
            )
        checker.mark("b2-all-23-single-edge-closures-recomputed")

        # Unchanged closure note and restoration controls
        set_input(
            page, "#singleRoadSelect", 16, "change"
        )  # Dorm—Teaching: baseline counts unchanged
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "45",
            "unchanged closure singles",
        )
        expect_eq(
            page.locator("[data-bind='pairNorm']").first.inner_text(),
            "10",
            "unchanged closure pairs",
        )
        unchanged_note = page.locator("#singleRecomputeNote").inner_text()
        assert_true(
            "已移除路段" in unchanged_note and "仍按新图完成了枚举" in unchanged_note,
            unchanged_note,
        )

        page.locator("#panel-single [data-road-reset]").first.click()
        expect_eq(
            page.locator("#singleRoadSelect").input_value(),
            "-1",
            "restore select value",
        )
        expect_eq(
            page.locator("#singleRoadStatus").inner_text(),
            "原图 · 全部通行",
            "restore status",
        )
        expect_eq(
            page.locator("#singleMap .road-edge.is-closed").count(),
            0,
            "restore closed edges",
        )
        expect_eq(
            page.locator("#singleNorm").count()
            if page.locator("#singleNorm").count()
            else 0,
            0,
            "unused id absent",
        )
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "45",
            "restore single count",
        )
        expect_eq(
            page.locator("[data-bind='pairNorm']").first.inner_text(),
            "10",
            "restore pair count",
        )
        expect_eq(
            page.locator("#panel-single [data-road-reset]").first.is_disabled(),
            True,
            "restore disabled on original",
        )

        # Quick no-solution button, empty state restore, example buttons
        page.locator("#panel-single [data-road-close='1-12']").click()
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "0",
            "quick zero single",
        )
        expect_eq(
            page.locator("[data-bind='pairNorm']").first.inner_text(),
            "0",
            "quick zero pair",
        )
        expect_eq(
            page.locator("#singleEmpty").is_visible(),
            True,
            "single empty after quick zero",
        )
        page.locator("#panel-single .route-empty [data-road-reset]").click()
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "45",
            "empty state restore single",
        )
        expect_eq(
            page.locator("[data-bind='pairNorm']").first.inner_text(),
            "10",
            "empty state restore pair",
        )

        page.locator("#panel-single [data-example='single']").click()
        expect_eq(
            page.locator("#singleSelect").input_value(),
            example_single_key,
            "single example button selects example",
        )
        expect_eq(
            page.locator("#singleExampleNote").is_visible(),
            True,
            "single example note after button",
        )
        page.locator("#tab-pair").click()
        page.locator("#panel-pair [data-example='pair']").click()
        expect_eq(
            page.locator("#pairSelect").input_value(),
            example_pair_key,
            "pair example button selects example",
        )
        expect_eq(
            page.locator("#pairExampleNote").is_visible(),
            True,
            "pair example note after button",
        )
        pair_example_text = page.locator("#pairExampleNote").inner_text()
        assert_true(
            "2-9-5-6-4-0" in pair_example_text
            and "3-7-10-8-11-12-1" in pair_example_text,
            pair_example_text,
        )
        page.locator("#tab-single").click()
        expect_eq(
            page.locator("#singleExampleNote").is_visible(),
            True,
            "single example retained when switching tabs",
        )
        checker.mark("b2-restoration-empty-state-and-both-examples")

        # Map click, keyboard toggle and focus retention.
        page.locator("#tab-single").click()
        edge_to_toggle = 20  # 11-8, one canteen—teaching building
        page.locator(f"#singleMap [data-edge='{edge_to_toggle}'] .road-hit").click(
            force=True
        )
        expect_eq(
            page.locator("#singleRoadSelect").input_value(),
            str(edge_to_toggle),
            "map click closes road",
        )
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "23",
            "map click recompute singles",
        )
        expect_eq(
            page.locator("[data-bind='pairNorm']").first.inner_text(),
            "0",
            "map click recompute pairs",
        )
        expect_eq(
            page.locator("#pairEmpty").is_visible(),
            False,
            "hidden pair empty panel not visible",
        )
        page.locator("#tab-pair").click()
        expect_eq(
            page.locator("#pairEmpty").is_visible(),
            True,
            "pair empty after map click closure",
        )
        page.locator("#tab-single").click()
        page.locator(f"#singleMap [data-edge='{edge_to_toggle}']").focus()
        page.keyboard.press("Enter")
        expect_eq(
            page.locator("#singleRoadSelect").input_value(),
            "-1",
            "map keyboard Enter restores road",
        )
        focused_edge = page.evaluate(
            "() => document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.edge : null"
        )
        expect_eq(
            focused_edge,
            str(edge_to_toggle),
            "map keyboard focus retained after rerender",
        )
        expect_eq(
            page.locator("[data-bind='singleNorm']").first.inner_text(),
            "45",
            "map keyboard restore count",
        )
        checker.mark("b2-map-click-keyboard-and-focus")

        # --------------------------------------------------------------
        # Tab keyboard and fullscreen
        # --------------------------------------------------------------
        page.locator("#tab-heap").focus()
        page.keyboard.press("ArrowRight")
        expect_eq(
            page.locator("#tab-billion").get_attribute("aria-selected"),
            "true",
            "tab arrow right",
        )
        page.keyboard.press("End")
        expect_eq(
            page.locator("#tab-pair").get_attribute("aria-selected"), "true", "tab End"
        )
        page.keyboard.press("Home")
        expect_eq(
            page.locator("#tab-heap").get_attribute("aria-selected"), "true", "tab Home"
        )
        page.keyboard.press("4")
        expect_eq(
            page.locator("#tab-pair").get_attribute("aria-selected"),
            "true",
            "number shortcut 4",
        )
        page.keyboard.press("1")
        expect_eq(
            page.locator("#tab-heap").get_attribute("aria-selected"),
            "true",
            "number shortcut 1",
        )
        checker.mark("keyboard-navigation")

        # --------------------------------------------------------------
        # Responsive layout sweep
        # --------------------------------------------------------------
        viewports = [
            (1920, 1080),
            (1440, 900),
            (1366, 768),
            (1024, 768),
            (768, 1024),
            (390, 844),
        ]
        # Ensure clean baseline state before layout sweep.
        page.locator("#singleRoadSelect").evaluate(
            "(el) => { el.value = '-1'; el.dispatchEvent(new Event('change', {bubbles: true})); }"
        )
        page.locator("[data-heap-jump='10000']").click()
        page.locator("#billionPageSize").evaluate(
            "(el) => { el.value = '20'; el.dispatchEvent(new Event('change', {bubbles: true})); }"
        )

        layout_report = {}
        for width, height in viewports:
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(80)
            for tab_id, panel_id in (
                ("tab-heap", "panel-heap"),
                ("tab-billion", "panel-billion"),
                ("tab-single", "panel-single"),
                ("tab-pair", "panel-pair"),
            ):
                page.locator(f"#{tab_id}").click()
                # 等待面板入场动画结束，避免变换中的亚像素误差影响尺寸判断。
                page.locator(f"#{panel_id}").evaluate(
                    "el => Promise.all(el.getAnimations().map(a => a.finished))"
                )
                result = page.evaluate(
                    """panelId => {
                        const panel = document.getElementById(panelId);
                        const viewportWidth = window.innerWidth;
                        const docOverflow = document.documentElement.scrollWidth - viewportWidth;
                        const offenders = [];
                        const clipped = [];
                        const ignored = '.tabs, .code-block, .formula';
                        for (const el of panel.querySelectorAll('button, select, input, .card, h2, h3, p, table, .bit-grid, .stat-card, .billion-item, .route-path, .road-bar')) {
                            if (el.closest(ignored) || el.hidden) continue;
                            const style = getComputedStyle(el);
                            if (style.display === 'none' || style.visibility === 'hidden') continue;
                            const rect = el.getBoundingClientRect();
                            if (rect.width <= 0 || rect.height <= 0) continue;
                            if (rect.left < -1.5 || rect.right > viewportWidth + 1.5) {
                                offenders.push({tag: el.tagName, cls: el.className, id: el.id, left: rect.left, right: rect.right});
                            }
                        }
                        for (const el of panel.querySelectorAll('button, select, input, h2, h3, p, td, th, .badge, .stat-label, .stat-note, .card-sub, .section-lead')) {
                            if (el.closest('.code-block, .formula, .route-select, select, input')) continue;
                            const style = getComputedStyle(el);
                            if (style.display === 'none' || style.visibility === 'hidden') continue;
                            const overflowX = style.overflowX;
                            if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 3 && overflowX === 'visible') {
                                clipped.push({tag: el.tagName, cls: el.className, id: el.id, scrollWidth: el.scrollWidth, clientWidth: el.clientWidth, text: (el.innerText || '').slice(0, 40)});
                            }
                        }
                        const smallTargets = Array.from(panel.querySelectorAll('button, select, input')).filter(el => {
                            const style = getComputedStyle(el);
                            if (style.display === 'none' || style.visibility === 'hidden') return false;
                            const rect = el.getBoundingClientRect();
                            return rect.width > 0 && rect.height > 0 && rect.height < 30;
                        }).map(el => ({id: el.id, cls: el.className, height: el.getBoundingClientRect().height}));
                        return {docOverflow, offenders, clipped, smallTargets, scrollWidth: document.documentElement.scrollWidth, viewportWidth};
                    }""",
                    panel_id,
                )
                layout_report[f"{width}x{height}-{panel_id}"] = result
                assert_true(
                    result["docOverflow"] <= 1,
                    f"horizontal document overflow {width}x{height} {panel_id}: {result}",
                )
                expect_eq(
                    result["offenders"],
                    [],
                    f"elements outside viewport {width}x{height} {panel_id}",
                )
                expect_eq(
                    result["clipped"], [], f"text clipping {width}x{height} {panel_id}"
                )
                expect_eq(
                    result["smallTargets"],
                    [],
                    f"small controls {width}x{height} {panel_id}",
                )
            if (width, height) in ((1920, 1080), (390, 844)):
                page.locator("#tab-heap").click()
                page.wait_for_timeout(350)
                page.screenshot(
                    path=str(WORK / f"layout-{width}x{height}-heap.png"), full_page=True
                )
                page.locator("#tab-single").click()
                page.wait_for_timeout(350)
                page.screenshot(
                    path=str(WORK / f"layout-{width}x{height}-single.png"),
                    full_page=True,
                )
        (WORK / "layout-report.json").write_text(
            json.dumps(layout_report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        checker.mark("responsive-layout-all-modules")

        # --------------------------------------------------------------
        # Final runtime cleanliness and file-wide textual checks
        # --------------------------------------------------------------
        checker.ensure_clean_runtime(page)
        visible_text = page.locator("body").inner_text()
        for forbidden in (
            "推荐",
            "分类",
            "旧桶",
            "索引桶",
            "桶",
            "耗时",
            "毫秒",
            "微秒",
        ):
            assert_true(
                forbidden not in visible_text, f"forbidden UI text appears: {forbidden}"
            )
        expect_eq(
            page.locator("[data-bind]").evaluate_all(
                "els => els.filter(el => el.textContent.trim() === '—').length"
            ),
            0,
            "unbound placeholders remain",
        )
        checker.mark("runtime-clean-and-no-forbidden-ui-text")

        browser.close()

    print(f"\nALL {len(checker.passed)} CHECK GROUPS PASSED")
    for name in checker.passed:
        print(" -", name)


if __name__ == "__main__":
    main()
