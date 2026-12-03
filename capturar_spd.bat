@echo off
cd /d "%~dp0"
python -u tools\spd_screen_watcher.py --loop
pause
