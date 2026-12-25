@echo off
setlocal
cd /d "%~dp0"
echo Building Doppler Lobe Kerr-Blackhole (C++17)...
g++ -O3 -std=c++17 -Wall -Wextra -pedantic src\main.cpp -o doppler_kerr.exe
if errorlevel 1 (
  echo.
  echo Build failed. Check that MinGW-w64 is installed and g++ is on PATH.
  pause
  exit /b 1
)
echo.
echo Build successful: doppler_kerr.exe
pause
