@echo off
setlocal
call "%~dp0build.bat"
if errorlevel 1 exit /b %errorlevel%
"%~dp0exp.exe" %*
exit /b %errorlevel%
