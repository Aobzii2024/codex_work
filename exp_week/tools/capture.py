import queue
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright
from winpty import Backend, PtyProcess

here = Path(__file__).resolve().parent
screens = here.parent / "build" / "报告截图"
screens.mkdir(parents=True, exist_ok=True)
x = here / "terminal" / "node_modules" / "@xterm" / "xterm"
app = here.parent / "code" / "exp.exe"


def capture(browser, name, keys, cols):
    rows = 80
    page = browser.new_page(
        viewport={"width": 1900, "height": 2350}, device_scale_factor=2
    )
    page.set_content(
        '<style>body{margin:0;background:#101a28}#app{padding:24px;display:inline-block;background:#101a28}.xterm .scrollbar{display:none!important}.xterm-viewport{overflow:hidden!important}</style><div id="app"></div>'
    )
    page.add_style_tag(path=x / "css" / "xterm.css")
    page.add_script_tag(path=x / "lib" / "xterm.js")
    page.evaluate(
        """([cols,rows])=>{window.t=new Terminal({cols,rows,fontSize:20,fontFamily:'Consolas, Microsoft YaHei, monospace',lineHeight:1.12,theme:{background:'#101a28',foreground:'#f0f5fc'},scrollback:600,cursorInactiveStyle:'none'});t.open(document.getElementById('app'));}""",
        [cols, rows],
    )
    proc = PtyProcess.spawn(
        [str(app)], cwd=str(app.parent), dimensions=(rows, cols), backend=Backend.ConPTY
    )
    q = queue.Queue()

    def read():
        while True:
            try:
                part = proc.read(8192)
            except (EOFError, OSError):
                break
            if not part:
                break
            q.put(part)

    threading.Thread(target=read, daemon=True).start()

    def wait(mark):
        start = time.monotonic()
        buf = ""
        while mark not in buf and time.monotonic() - start < 45:
            try:
                buf += q.get(timeout=0.2)
            except queue.Empty:
                pass
            if "\x1b[6n" in buf and not "请输入" in buf:
                proc.write("\x1b[1;1R")
                buf = buf.replace("\x1b[6n", "")
        if mark not in buf:
            raise ValueError((mark, repr(buf[:480]), repr(buf[-150:])))
        page.evaluate("s=>new Promise(ok=>t.write(s,ok))", buf)
        return buf

    try:
        for key in [*keys, "0"]:
            wait("至 5 >")
            proc.write(key + "\r")
        wait("已退出。")
        page.wait_for_timeout(150)
        lines = page.evaluate(
            """()=>Array.from({length:t.buffer.active.length},(_,i)=>{
              const row=t.buffer.active.getLine(i);
              if (row.isWrapped) throw Error("终端列数不足，第 "+i+" 行换行");
              return row.translateToString(true);
            })"""
        )
        end = next(i for i, line in enumerate(lines) if "已退出。" in line) + 1
        session = "\n".join(lines[:end]) + "\n"
        assert "指导教师" in session and "请输入 0 至 5 > 0" in session
        (screens / (name + ".txt")).write_text(session, encoding="utf8")

        # 只折叠长列表中段。输入、列名、选中的整行结果和统计都来自本轮终端。
        def find(mark, offset=0):
            return next(i for i in range(offset, end) if mark in lines[i])

        first = find("请输入")
        last = find("A2 竞赛录取", first)
        excerpt = lines[first:last]
        for start, stop, label in FOLDS[name]:
            lo = next(i for i, v in enumerate(excerpt) if start in v)
            hi = next(i for i, v in enumerate(excerpt) if stop in v)
            assert lo < hi
            excerpt[lo:hi] = ["  \x1b[38;5;110m…  " + label + "  …\x1b[0m"]
        while not excerpt[-1]:
            excerpt.pop()
        page.evaluate("""s=>new Promise(ok=>{
            t.reset(); t.write(s,()=>requestAnimationFrame(()=>requestAnimationFrame(ok)))
        })""", "\r\n".join(excerpt))
        box = page.locator(".xterm-screen").bounding_box()
        width = max(page.evaluate("""n => Array.from({length:n},(_,i)=>{
            let row=t.buffer.active.getLine(i), col=row.length;
            while (col && !row.getCell(col-1).getChars() && row.getCell(col-1).getWidth()) col--;
            return col;
        })""", len(excerpt)))
        clip = dict(x=box["x"]-14, y=box["y"]-16, width=(width+2)*box["width"]/cols+28,
                    height=len(excerpt)*box["height"]/rows+32)
        page.screenshot(path=screens / (name + ".png"), clip=clip)
        print(name, width, len(excerpt))
    finally:
        proc.close()
        page.close()


FOLDS = {
    "rank": [("  4    06051", "  8    09450", "省略第 4 至 7 名")],
    "billion": [(" 11 |", " 991 |", "省略第 11 至 990 项")],
    "single": [("路线  1 ", "路线  6 ", "省略路线 1 至 5"),
               ("路线  7 ", "路线 45 ", "省略路线 7 至 44")],
    "pairs": [("方案  1 ", "方案  2 ", "省略方案 1"),
              ("方案  3 ", "方案  6 ", "省略方案 3 至 5"),
              ("方案  7 ", "方案  9 ", "省略方案 7、8"),
              ("方案 10 ", "  两次 10 组", "省略方案 10")],
    "input": [("  1  度", " 12  度", "省略顶点 1 至 11")],
}


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    try:
        capture(browser, "rank", ["1"], 64)
        capture(browser, "billion", ["2"], 66)
        capture(browser, "single", ["3"], 128)
        capture(browser, "pairs", ["4"], 104)
        capture(browser, "input", ["1x", "6", "5"], 64)
    finally:
        browser.close()

# 原文与节选配套保存，供逐项核对。顺序与菜单 1 至 5 一致。
(screens / "截图完整输出.txt").write_text(
    "".join((screens / f"{name}.txt").read_text("utf8") for name in FOLDS),
    encoding="utf8",
)
