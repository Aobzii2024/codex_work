@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0.."

set "SCOPE=%~1"
set "MSG=%~2"

if "%SCOPE%"=="" goto usage
if "%MSG%"=="" goto usage

echo [work_done] scope:   %SCOPE%
echo [work_done] message: %MSG%

git diff --cached --quiet
if errorlevel 1 (
  echo [work_done] FAILED: staging area is not empty. Commit or unstage first.
  exit /b 1
)

git add -- "%SCOPE%"
if errorlevel 1 (
  echo [work_done] FAILED: could not stage "%SCOPE%".
  exit /b 1
)

git diff --cached --quiet
if not errorlevel 1 (
  echo [work_done] nothing to commit for scope "%SCOPE%".
  exit /b 1
)

git diff --cached --stat
git commit -m "%MSG%"
if errorlevel 1 (
  echo [work_done] FAILED: commit failed; nothing pushed.
  exit /b 1
)

git push
if errorlevel 1 (
  echo [work_done] FAILED: push failed; commit is local only.
  exit /b 1
)

git log --oneline -1
git status --short --branch
echo [work_done] done.
exit /b 0

:usage
echo Usage: %~nx0 ^<scope^> ^<commit message^>
echo   scope:   project folder or file path relative to repo root, e.g. A or A/README.md
echo   message: quoted commit message, e.g. "A: finish login page"
exit /b 1
