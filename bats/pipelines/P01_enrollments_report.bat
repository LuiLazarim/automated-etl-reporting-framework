@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\run_pipeline.bat" "P01" %*
exit /b %ERRORLEVEL%
