@echo off
REM Dost Agent - Windows par double-click karke chat shuru karo.
REM Asli check Python script mein hai (dost_agent\setup_check.py),
REM ye file sirf patli si launcher hai.
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d %~dp0

REM Python dhoondho: pehle "python", phir Windows "py" launcher.
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY goto :nopython

REM Setup check: 0 = sab theek, 2 = demo suggested, 3 = Python purana.
%PY% -m dost_agent.setup_check
set "CHECK=%ERRORLEVEL%"
if "%CHECK%"=="0" goto :normal
if "%CHECK%"=="3" goto :end

REM Ollama/model nahi mila - demo mode ka option do taaki agent khul jaye.
echo.
echo Bina model ke demo mode mein kholun? Skills, notes, reminders sab chalenge.
set "CHOICE="
set /p "CHOICE=[D]emo mode / [N]ormal chat / [Q]uit (default D): "
if /i "%CHOICE%"=="q" goto :end
if /i "%CHOICE%"=="n" goto :normal
goto :demo

:normal
echo.
%PY% -m dost_agent %*
goto :end

:demo
echo.
%PY% -m dost_agent --demo %*
goto :end

:nopython
echo.
echo Dost, is PC par Python nahi mila. Dost Agent ko Python 3.10 ya naya chahiye.
echo Yahan se free install karo: https://www.python.org/downloads/
echo Install karte time "Add python.exe to PATH" wala tick zaroor lagana.
echo Phir is start.bat ko dobara double-click karna.
goto :end

:end
echo.
pause
endlocal
