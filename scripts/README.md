# 同步脚本（Windows）

在 `codex_work` 仓库根目录或任意位置调用，脚本会自动切到仓库根目录。

## 开工前同步

双击 `work_start.cmd`，或在终端运行：

```powershell
scripts\work_start.cmd
```

执行 `git pull --ff-only`；失败时报告并不动本地改动。

## 阶段收尾：只提交指定范围

```powershell
scripts\work_done.cmd A "A: 完成登录页"
```

- 第一个参数是项目目录或文件路径（相对仓库根），如 `A`、`A/README.md`；只暂存该范围。
- 第二个参数是提交信息（加引号），按约定以项目名开头。
- 若暂存区已有内容、该范围没有改动、或提交失败，脚本会停止，不会推送。
- 推送失败时提交仅保留在本地，排障后可手动 `git push`。

推送前先用 `work_start.cmd` 同步 `main`，避免 non-fast-forward。
