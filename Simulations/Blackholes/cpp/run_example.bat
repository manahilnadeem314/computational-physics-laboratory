@echo off
setlocal
cd /d "%~dp0"
if not exist doppler_kerr.exe (
  echo Run build_windows.bat first.
  pause
  exit /b 1
)
doppler_kerr.exe --width 480 --height 270 --frames 48 --fps 24 --spin 0.92 --jet 0.0 --output frames
pause
