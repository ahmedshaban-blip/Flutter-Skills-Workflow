@echo off
rem fp - flutter-pilot wrapper for Windows
setlocal
set "HERE=%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%HERE%scripts\flutter_pilot.py" %*
) else (
  python "%HERE%scripts\flutter_pilot.py" %*
)
exit /b %errorlevel%
