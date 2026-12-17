@echo off
setlocal
pushd "%~dp0" || exit /b 1
where /q g++.exe
if errorlevel 1 (
    echo MinGW-w64 g++.exe was not found. Add its bin directory to PATH. 1>&2
    popd
    exit /b 1
)
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -finput-charset=UTF-8 -fexec-charset=UTF-8 -static main.cpp console.cpp top.cpp campus.cpp tour.cpp -o exp.exe
set result=%errorlevel%
popd
exit /b %result%
