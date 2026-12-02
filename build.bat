@echo off
rem Build a double-clickable app: creates dist\BeadStudio\BeadStudio.exe and release\*-Setup.exe
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0packaging\build.ps1" %*
if errorlevel 1 pause
