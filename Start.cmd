@echo off
pwsh.exe -NoProfile -File "%~dp0bootstrap.ps1"
if errorlevel 1 (
  echo Check PowerShell 7, Git and Python 3.11+ on PATH. See docs\BUILD.md.
  pause
  exit /b 1
)
