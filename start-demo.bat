@echo off
rem Double-click: put the laptop's Ethernet on the TwinProof lab (192.168.50.5) and start the live demo
rem on the UNO Q (same as start-twinproof.bat option 2). Afterwards, fix-internet.bat gives the
rem Ethernet back to normal internet. Wi-Fi is not touched, so the phone link keeps working.
setlocal EnableExtensions
title TwinProof demo
cd /d "%~dp0"

echo.
echo  Step 1 of 3: laptop Ethernet on the lab network
set "HAVELAB="
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue).Where({ $_.IPAddress -eq '192.168.50.5' }).IPAddress"`) do set "HAVELAB=%%i"
if defined HAVELAB (
  echo   already set: 192.168.50.5
) else (
  echo   Setting 192.168.50.5. Windows asks for admin permission: click Yes.
  powershell -NoProfile -Command "Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','%~dps0deploy\laptop\ethernet.ps1','-Mode','lab'"
  for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue).Where({ $_.IPAddress -eq '192.168.50.5' }).IPAddress"`) do set "HAVELAB=%%i"
)
if not defined HAVELAB (
  echo   The lab address was not set. Did you click Yes? Is the Ethernet cable in the lab switch?
  echo   Run this file again.
  pause
  exit /b 1
)

echo.
echo  Step 2 of 3: stop the practice (simulated) TwinProof on this laptop, if it is running
call "%~dp0start-twinproof.bat" stop

echo.
echo  Step 3 of 3: start TwinProof on the UNO Q with live Wi-Fi
call "%~dp0start-twinproof.bat" board
