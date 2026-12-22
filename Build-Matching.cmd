@echo off
setlocal
pushd "%~dp0" || exit /b 1
python tools\build_matching.py %*
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Matching build stopped. Please share the last lines in this window.
popd
if "%~1"=="" pause
exit /b %rc%
