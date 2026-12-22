@echo off
setlocal
pushd "%~dp0.." || exit /b 1
python tools\combat_map.py
set "result=%errorlevel%"
if "%result%"=="0" if /i not "%~1"=="--no-pause" start "" "%~dp0..\build\SMT1-Combat-Lab.html"
popd
if not "%result%"=="0" echo Check failed. See details above.
if /i not "%~1"=="--no-pause" pause
exit /b %result%
