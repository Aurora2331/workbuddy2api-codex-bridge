@echo off
rem Autostart launcher. Put a shortcut to this file in shell:startup and set
rem the shortcut window style to Minimized. No browser popup on boot.
cd /d "%~dp0"
title WorkBuddy2API autostart

rem Same proxy clearing as start.bat. See the note there.
set "HTTP_PROXY="
set "HTTPS_PROXY="
set "ALL_PROXY="
set "http_proxy="
set "https_proxy="
set "all_proxy="
set "NO_PROXY=*"

netstat -ano | findstr /C:"127.0.0.1:7863" | findstr /C:"LISTENING" >nul 2>&1
if not errorlevel 1 (
    exit /b 0
)

wb2api.exe
