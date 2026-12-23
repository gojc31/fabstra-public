@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem jevgo - one narrow read-only browser goal via the shared direct-venv launcher
rem caller folder from FOR, not %CD% (a real CD variable would shadow it)
if not defined BH_PROJECT_DIR for %%I in (.) do set "BH_PROJECT_DIR=%%~fI"
pushd "%USERPROFILE%\Desktop\jev-ultrafast" || (echo jevgo: cannot enter jev-ultrafast 1>&2 & exit /b 1)
.venv\Scripts\python.exe jc\jev_launch.py %*
set RC=%ERRORLEVEL%
popd
endlocal & exit /b %RC%
