@echo off
setlocal
pushd "%~dp0.."
python tools\compiler_id.py --compare
set "rc=%ERRORLEVEL%"
if "%rc%"=="0" echo See build\compiler-results.csv and build\compiler-id.json
popd
if /i not "%~1"=="--no-pause" pause
exit /b %rc%
