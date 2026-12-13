@echo off
REM Started by Windows Task Scheduler every morning.
REM %~dp0 = the folder of this .bat, so it works no matter where it is started from.
cd /d "%~dp0"
".venv\Scripts\python.exe" main.py --email
