@echo off
setlocal
pushd "%~dp0"
g++ -std=c++17 -O2 -flto -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -finput-charset=UTF-8 -fexec-charset=UTF-8 -static main.cpp console.cpp top.cpp campus.cpp tour.cpp -o exp.exe
set result=%errorlevel%
popd
exit /b %result%
