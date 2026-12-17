import datetime
import os
import re
import shutil
import subprocess as sp

from verify import check_reference, ev, here, parse

root = here.parent
here = root / "build"
here.mkdir(exist_ok=True)
code = root / "code"
evidence = ev
ev = here / "integration"
ev.mkdir(exist_ok=True)


def run(cmd, folder, data=b"", expect=0):
    p = sp.run(cmd, cwd=folder, capture_output=True, input=data, timeout=95)
    if p.returncode != expect or expect == 0 and p.stderr:
        print(p.returncode, p.stderr.decode("utf8", "replace")[:1400])
        raise RuntimeError(cmd)
    return p.stdout.decode("utf8"), p.stderr.decode("utf8", "replace")


def save(name, s):
    (ev / name).write_text(re.sub(r"[ \t]+$", "", s, flags=re.M), "utf8")


flags = (
    "-std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -I.".split()
)


def build(folder, prog, sources):
    cmd = ["g++", *flags, *sources, "-o", str(prog)]
    print(" ".join(cmd), flush=True)
    assert not run(cmd, folder)[0]


if __name__ == "__main__":
    logs = []

    def log(s):
        logs.append(s)
        print(s, flush=True)

    tmp = here / "integration"
    tmp.mkdir(exist_ok=True)
    for sub, src in [("a2", "top.cpp"), ("b2", "campus.cpp")]:
        name = "test_" + sub
        build(code, here / (name + ".exe"), ["tests/" + name + ".cpp", src])
        # 仅在独立临时副本引入确定的错误，验证失败通道
        t = (code / "tests" / (name + ".cpp")).read_text("utf8")
        if sub == "a2":
            t = t.replace(
                "expect(ranksAhead(smallerId, largerId),",
                "expect(!ranksAhead(smallerId, largerId),",
                1,
            )
        else:
            t = t.replace(
                "int main() {\n    try {",
                'int main() {\n    try {\n        require(false, "测试错误通道");',
                1,
            )
        assert t != (code / "tests" / (name + ".cpp")).read_text("utf8")
        test = tmp / (name + ".cpp")
        test.write_text(t, "utf8")
        build(code, tmp / (name + ".exe"), [str(test), src])
        out, err = run([str(tmp / (name + ".exe"))], code, expect=1)
        log(f"{name} 严格编译通过，临时失败用例退出码 1，诊断为 " + err.strip()[:180])
    log(
        "构建时间 " + datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    )
    if os.name == "nt":
        (tmp / "bad").mkdir(exist_ok=True)
        shutil.copy2(code / "build.bat", tmp / "bad" / "build.bat")
        bat = tmp / "check.bat"
        bat.write_text(
            '@echo off\nsetlocal\nset "OLD=%CD%"\ncall "%~1"\nset RESULT=%ERRORLEVEL%\nif not "%CD%"=="%OLD%" exit /b 70\nexit /b %RESULT%\n',
            "ascii",
        )
        for folder, rc in [(tmp / "bad", 1), (code, 0)]:
            out, err = run(
                ["cmd.exe", "/d", "/c", str(bat), str(folder / "build.bat")], tmp, expect=rc
            )
            assert not out
            log(
                ("模拟缺少源代码" if rc else "正式构建")
                + f"，从其他目录执行脚本，退出码 {rc}，调用目录已恢复。"
                + ("已核实预期编译错误。" if rc else "零警告。")
            )
        dlls = run(["objdump", "-p", str(code / "exp.exe")], code)[0]
        deps = re.findall("DLL Name: ([^\\r\\n]+)", dlls)
        assert not any(re.search("libstdc|libgcc|libwinpthread", dll, re.I) for dll in deps)
        log("静态链接核查，导入的系统库 " + ", ".join(deps))
        app = code / "exp.exe"
    else:
        app = here / "exp"
        build(code, app, ["main.cpp", "console.cpp", "top.cpp", "campus.cpp", "tour.cpp"])
        log("正式程序严格编译通过。")
    ui = tmp / "device.cpp"
    ui.write_text(
        '#include "console.h"\n#include <iostream>\nint main(){ std::cin.setstate(std::ios::badbit); return choice() == -1 ? 1 : 0; }\n',
        "utf8",
    )
    build(code, tmp / "device.exe", [str(ui), "console.cpp", "top.cpp"])
    _, err = run([tmp / "device.exe"], code, expect=1)
    assert "读取输入失败" in err
    log("输入流 badbit 测试返回 -1，驱动退出码 1，检测到读取失败提示。")
    for i, buf in enumerate(
        [
            b"",
            b"   5  ",
            b"\n1x\n1 2\n-1\n6\n7\n99999999999999999\n+2.5\n \t5 \t\n0\n",
            b"0\n2\n",
        ]
    ):
        out, _ = run([app], code, buf)
        assert out.count("算法与数据结构设计") == 1 and out.count("已退出") == 1
        assert out.count("输入无效") == (8 if i == 2 else 0)
        assert out.count("度数和") == (1 if i in (1, 2) else 0)
        assert "计算耗时" not in out
        if i == 2:
            save("非法输入与恢复.txt", out)
    log(
        "空输入 EOF、末行无换行、空行、1x、1 2、-1、6、7、超长整数、+2.5、带空白的 5 及 0 退出通过。"
    )
    other = (
        (code / "campus.cpp")
        .read_text("utf8")
        .replace("    return graph;", "    return Graph{};")
    )
    assert "return Graph{};" in other
    (tmp / "disconnected.cpp").write_text(other, "utf8")
    build(
        code,
        tmp / "none.exe",
        [
            "main.cpp",
            "top.cpp",
            "console.cpp",
            "tour.cpp",
            str(tmp / "disconnected.cpp"),
        ],
    )
    out, _ = run([tmp / "none.exe"], code, b"3\n4\n0\n")
    assert out.count("无可行") == 2
    log("仅在测试副本使用空边图，菜单 3 和 4 均给出无解提示。")
    out, _ = run([app], code, (evidence / "标准输入.txt").read_bytes())
    save("新版完整输出.txt", out)
    assert out.count("降序检查通过") == 2
    assert out.count("算法与数据结构设计") == 1 and "50344" in out
    assert re.findall(r"堆顶替换 (\d+) 次", out) == ["67", "13791"]
    a, _, _ = parse(evidence / "旧版完整输出.txt", True)
    b, s, p = parse(ev / "新版完整输出.txt")
    check_reference(b, a)
    log(
        "正态名单与独立排序一致 10/10。新旧对照通过，十亿取千首尾 6/6 含重复项、规范化后单次路线 45/45、两次方案 10/10、邻接表 13/13。"
    )
    log(
        "单次示例序号 "
        + str(s.index((0, 4, 5, 6, 7, 9, 10, 8, 11, 12, 1)) + 1)
        + "，两次示例序号 "
        + str(p.index(((0, 4, 6, 5, 9, 2), (1, 12, 11, 8, 10, 7, 3))) + 1)
        + "。"
    )
    save("集成验证.txt", "\n".join(logs) + "\n")
