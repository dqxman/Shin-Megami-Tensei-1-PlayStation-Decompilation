@echo off
setlocal
pushd "%~dp0.." || exit /b 1
python tools\test_compendium.py
set "result=%errorlevel%"
popd
if not "%result%"=="0" echo Check failed. See details above.
if /i not "%~1"=="--no-pause" pause
exit /b %result%
