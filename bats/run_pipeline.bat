@echo off
chcp 65001 >nul
setlocal EnableExtensions

set "ROOT_DIR=%~dp0.."
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if "%~1"=="" (
    python "%ROOT_DIR%\scripts\runner.py" --list
    exit /b %ERRORLEVEL%
)

python "%ROOT_DIR%\scripts\runner.py" %*
exit /b %ERRORLEVEL%
