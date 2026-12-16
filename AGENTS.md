# codex_work 协作规则（适用于整个仓库）

本仓库由手机端 Codex 云环境与 Windows 电脑共用，根目录下每个子文件夹是一个独立项目。

## 开始任务前

- 先执行 `git pull --ff-only` 同步 `main`；若本地有未提交改动或分支分叉，先说明情况，不要强行覆盖。
- 从任务描述中确认要修改的项目目录（如 `A/`、`B/`）；任务未指明目录时先询问。
- 读取目标项目目录下的 `AGENTS.md` 与 `README.md`（如有），并遵守其中的更具体约定。

## 改动范围

- 只修改本次任务明确范围内的文件，不触碰其他项目目录。
- 不改动无关代码，不顺手重构无关文件。

## 跨平台（Windows 与 Linux 云端）约定

- Git 只同步源码、配置、依赖清单与测试；依赖目录、虚拟环境、构建产物、可执行文件、数据库数据不提交（见 `.gitignore`）。
- 在哪个平台改动，就在哪个平台安装依赖、编译并运行测试；无法在另一端验证时，在说明里写明「未在 X 上验证」。
- 共享代码用跨平台写法：`pathlib` / 相对路径，不硬编码 `C:\` 或 `/workspace`；操作系统差异用 `sys.platform` 等判断。
- 文件读写显式使用 UTF-8；换行由 `.gitattributes` 统一（文本 LF，`.cmd` / `.bat` CRLF）。
- 依赖清单随项目维护：Python 声明 `requires-python`（云端 3.12、Windows 3.14，共享代码以较低版本为准）；Node 提交 `package-lock.json`，不要提交 `node_modules/`。
- 平台专属脚本分开：Windows 用 `scripts\*.cmd`；Linux / 云端用 `python3 scripts/sync.py`。
- 二进制产物（`.exe`、Linux 可执行文件、Docker 镜像、构建压缩包）不进 Git；需要交付时走 GitHub Releases 或 Actions artifacts。

## 提交与推送

- 提交前查看 `git status` 与 `git diff`。
- 只暂存本次任务涉及的文件（`git add <file>` 或 `git add <dir>`），不要用根目录的 `git add -A`。
- 提交信息以项目名开头，例如：`A: 修复登录跳转`。
- 推送前确认目标分支；通常推送到 `main`。如果当前在任务分支，先合入 `main` 后再让其他设备拉取。
- 用户未明确要求提交/推送时，只改文件，不提交。

## 敏感信息与忽略项

- 绝不要提交 `.env`、`.env.*`（`.env.example` 除外）、密钥、令牌、证书。
- 不要提交 `node_modules/`、虚拟环境、构建产物、日志等（遵循根目录 `.gitignore`）。
- 需要共享配置格式时，新增或更新 `.env.example` 占位。

## 验证

- 改动后运行项目已有的测试或构建命令；无法运行时在回复中说明。
