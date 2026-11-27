@echo off
rem Manual launcher. Opens the panel in your browser after the gateway starts.
rem Put a shortcut to this file on the Desktop.
cd /d "%~dp0"
title WorkBuddy2API Panel 127.0.0.1:7863

rem Domestic-realm setup: clear inherited proxy variables so outbound traffic
rem goes direct to www.workbuddy.cn. A stale HTTP(S)_PROXY inherited from the
rem parent shell surfaces as "dial tcp: lookup www.workbuddy.cn: no such host".
rem Re-enable these only if you add global-realm accounts.
set "HTTP_PROXY="
set "HTTPS_PROXY="
set "ALL_PROXY="
set "http_proxy="
set "https_proxy="
set "all_proxy="
set "NO_PROXY=*"

netstat -ano | findstr /C:"127.0.0.1:7863" | findstr /C:"LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo.
    echo   Service is ALREADY RUNNING on 127.0.0.1:7863
    echo   Panel : http://127.0.0.1:7863/panel/
    echo.
    echo   Opening panel in your browser...
    start "" "http://127.0.0.1:7863/panel/"
    ping -n 6 127.0.0.1 >nul
    exit /b 0
)

echo.
echo   WorkBuddy2API starting...
echo   Panel : http://127.0.0.1:7863/panel/
echo   API   : http://127.0.0.1:7863/v1
echo.
echo   Close this window to stop the service.
echo.

start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:7863/panel/'"

wb2api.exe

echo.
echo   Service exited. Press any key to close.
pause >nul
