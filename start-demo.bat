@echo off
REM Dost Agent demo mode - bina Ollama/model ke seedha kholo.
REM Skills, notes, reminders, kharcha sab chalte hain; asli AI jawab
REM ke liye Ollama + model chahiye (start.bat check karke bata dega).
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d %~dp0

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY goto :nopython

%PY% -m dost_agent --demo %*
goto :end

:nopython
echo.
echo Dost, is PC par Python nahi mila. Dost Agent ko Python 3.10 ya naya chahiye.
echo Yahan se free install karo: https://www.python.org/downloads/
echo Install karte time "Add python.exe to PATH" wala tick zaroor lagana.
echo Phir is start-demo.bat ko dobara double-click karna.

:end
echo.
pause
endlocal
