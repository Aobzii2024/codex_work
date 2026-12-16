@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0.."

echo [work_start] repository: %CD%
git pull --ff-only
if errorlevel 1 (
  echo [work_start] FAILED: cannot fast-forward. Resolve divergence or local changes first.
  exit /b 1
)

git log --oneline -1
git status --short --branch
echo [work_start] ready.
endlocal
