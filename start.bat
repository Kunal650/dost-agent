@echo off
REM Dost Agent — Windows par double-click karke chat shuru karo
cd /d %~dp0
python -m dost_agent %*
pause
