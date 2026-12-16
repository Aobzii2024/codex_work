import queue
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright
from winpty import Backend, PtyProcess

here = Path(__file__).resolve().parent
e = here.parent / "report" / "实验记录"
screens = here.parent / "build" / "报告截图"
screens.mkdir(parents=True, exist_ok=True)
x = here / "terminal" / "node_modules" / "@xterm" / "xterm"
app = here.parent / "code" / "exp.exe"


def capture(browser, key, cols, rows, clips):
    page = browser.new_page(
        viewport={"width": 1800, "height": 1200}, device_scale_factor=3
    )
    page.set_content(
        '<style>body{margin:0;background:#f5f6f7}#app{padding:14px;display:inline-block;background:#f5f6f7}.xterm .scrollbar{display:none!important}.xterm-viewport{overflow:hidden!important}</style><div id="app"></div>'
    )
    page.add_style_tag(path=x / "css" / "xterm.css")
    page.add_script_tag(path=x / "lib" / "xterm.js")
    page.evaluate(
        """([cols,rows])=>{window.t=new Terminal({cols,rows,fontSize:19,fontFamily:'Consolas, Microsoft YaHei, monospace',lineHeight:1.25,theme:{background:'#f5f6f7',foreground:'#14171a'},scrollback:600,cursorInactiveStyle:'none'});t.open(document.getElementById('app'));}""",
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
        while mark not in buf and time.monotonic() - start < 12:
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
        wait("至 5 >")
        if key == "bad":
            proc.write("1x\r")
            wait("至 5 >")
            proc.write("6\r")
            wait("至 5 >")
            proc.write("5\r")
            wait("至 5 >")
        else:
            proc.write(key + "\r")
            wait("至 5 >")
        page.wait_for_timeout(170)
        lines = page.evaluate(
            """()=>Array.from({length:t.buffer.active.length},(_,i)=>t.buffer.active.getLine(i).translateToString(true))"""
        )
        for name, start, stop in clips:
            first = next(i for i, line in enumerate(lines) if start in line)
            last = next(
                i for i, line in enumerate(lines[first:], first) if stop in line
            )
            while last + 1 < len(lines) and page.evaluate(
                "i=>t.buffer.active.getLine(i).isWrapped", last + 1
            ):
                last += 1
            page.evaluate("i=>t.scrollToLine(i)", first)
            page.wait_for_timeout(120)
            top = page.evaluate("()=>t.buffer.active.viewportY")
            box = page.locator(".xterm-screen").bounding_box()
            assert top <= first <= last < top + rows, (top, first, last)
            h = box["height"] / rows
            page.locator(".xterm-screen").evaluate(
                "(el,cut)=>el.style.clipPath='inset('+cut[0]+'px 0 '+cut[1]+'px 0)'",
                [(first - top) * h, (top + rows - last - 1) * h],
            )
            clip = dict(
                x=box["x"] - 12,
                y=box["y"] + (first - top) * h - 7,
                width=box["width"] + 24,
                height=(last - first + 1) * h + 14,
            )
            page.screenshot(path=screens / (name + ".png"), clip=clip)
            print(name, first, last)
        proc.write("0\r")
        wait("已退出")
    finally:
        proc.close()
        page.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    try:
        cases = [
            ("1", 47, 40, [("rank", "名次", "02796")]),
            (
                "2",
                65,
                32,
                [("head", "1 | 1073741823", "6 | "), ("tail", "986 |", "堆顶替换")],
            ),
            (
                "3",
                78,
                40,
                [("route", "路线  6", "路线  6"), ("via", "路线 45", "单次 45 条")],
            ),
            (
                "4",
                88,
                40,
                [("pair2", "方案  2", "第二次"), ("pair9", "方案  9", "第二次")],
            ),
            ("bad", 66, 40, [("input", "> 1x", "> 5")]),
        ]
        for args in cases:
            capture(b, *args)
    finally:
        b.close()
