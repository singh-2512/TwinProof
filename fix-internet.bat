@echo off
rem Double-click: give the laptop's Ethernet back to normal internet (automatic address and DNS).
rem Undoes the fixed lab address 192.168.50.5 that start-demo.bat sets. Wi-Fi is not touched.
title Fix Ethernet internet
net session >nul 2>&1
if errorlevel 1 (
  echo Asking Windows for admin permission. Click Yes.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0deploy\laptop\ethernet.ps1" -Mode internet
echo.
echo To use the TwinProof lab again later, double-click start-demo.bat.
echo.
pause
