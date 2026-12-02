@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\run_pipeline.bat" "P03" %*
exit /b %ERRORLEVEL%
