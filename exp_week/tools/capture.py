import codecs
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


here = Path(__file__).resolve().parent
screens = here.parent / "build" / "报告截图"
screens.mkdir(parents=True, exist_ok=True)
x = here / "terminal" / "node_modules" / "@xterm" / "xterm"
windows = sys.platform == "win32"
app = here.parent / ("code/exp.exe" if windows else "build/exp")


def terminal(rows, cols):
    if windows:
        from winpty import Backend, PtyProcess
        proc = PtyProcess.spawn(
            [str(app)], cwd=str(app.parent), dimensions=(rows, cols), backend=Backend.ConPTY
        )
        return proc.read, proc.write, proc.close

    import pty
    import termios
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (rows, cols))
    proc = subprocess.Popen([app], stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    decoder = codecs.getincrementaldecoder("utf-8")()

    def read(size):
        return decoder.decode(os.read(master, size))

    def close():
        os.close(master)
        proc.wait(timeout=5)

    return read, lambda s: os.write(master, s.encode("utf8")), close


def capture(browser, name, keys, cols):
    rows = 60
    page = browser.new_page(
        viewport={"width": 1900, "height": rows * 26 + 100}, device_scale_factor=2
    )
    page.set_content(
        '<style>body{margin:0;background:#2D2B2B}#app{padding:24px;display:inline-block;background:#2D2B2B}.xterm .scrollbar{display:none!important}.xterm-viewport{overflow:hidden!important}</style><div id="app"></div>'
    )
    page.add_style_tag(path=x / "css" / "xterm.css")
    page.add_script_tag(path=x / "lib" / "xterm.js")
    page.evaluate(
        """([cols,rows])=>{window.t=new Terminal({cols,rows,fontSize:20,fontFamily:'Consolas, DejaVu Sans Mono, Noto Sans Mono CJK SC, Microsoft YaHei, monospace',lineHeight:1.12,theme:{background:'#2D2B2B',foreground:'#f0f5fc'},scrollback:600,cursorInactiveStyle:'none'});t.open(document.getElementById('app'));}""",
        [cols, rows],
    )
    read_part, send, close = terminal(rows, cols)
    q = queue.Queue()

    def read():
        while True:
            try:
                part = read_part(8192)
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
                send("\x1b[1;1R")
                buf = buf.replace("\x1b[6n", "")
        if mark not in buf:
            raise ValueError((mark, repr(buf[:480]), repr(buf[-150:])))
        page.evaluate("s=>new Promise(ok=>t.write(s,ok))", buf)
        return buf

    try:
        for key in [*keys, "0"]:
            wait("至 5 >")
            send(key + "\r")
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

        # 从首次显示菜单到本轮统计结束，去掉之后重复出现的菜单。
        if name == "graph":
            return
        prompt = next(i for i, line in enumerate(lines) if "请输入" in line)
        first = next(i for i, line in enumerate(lines) if "算法与数据结构设计" in line)
        last = next(i for i in range(prompt, end) if "A2 竞赛录取" in lines[i])
        assert first < prompt < last and keys[0] in lines[prompt].split(">")[-1]
        block = lines[first:last]
        while not block[-1]:
            block.pop()
        page.evaluate("""s=>new Promise(ok=>{
            t.reset(); t.write(s,()=>requestAnimationFrame(()=>requestAnimationFrame(ok)))
        })""", "\r\n".join(block))
        box = page.locator(".xterm-screen").bounding_box()
        width = max(page.evaluate("""n => Array.from({length:n},(_,i)=>{
            let row=t.buffer.active.getLine(i), col=row.length;
            while (col && !row.getCell(col-1).getChars() && row.getCell(col-1).getWidth()) col--;
            return col;
        })""", len(block)))
        clip = dict(x=box["x"]-14, y=box["y"]-16, width=(width+2)*box["width"]/cols+28,
                    height=len(block)*box["height"]/rows+32)
        page.screenshot(path=screens / (name + ".png"), clip=clip)
        print(name, width, len(block))
    finally:
        close()
        page.close()


menus = {"rank": "1", "billion": "2", "single": "3", "pairs": "4", "graph": "5"}
with sync_playwright() as pw:
    browser = (pw.chromium.launch(channel="msedge", headless=True) if windows else
               pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True))
    try:
        for name, key in menus.items():
            capture(browser, name, [key], 96)
    finally:
        browser.close()

(screens / "截图完整输出.txt").write_text(
    "".join((screens / f"{name}.txt").read_text("utf8") for name in menus),
    encoding="utf8",
)
