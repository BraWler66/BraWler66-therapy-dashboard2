@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-lumora.ps1"
if errorlevel 1 pause
