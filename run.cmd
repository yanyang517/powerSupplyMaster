@echo off
setlocal

REM One-click launcher for this worktree.
REM Reuses the virtual environment of the main workspace by default.
REM Override: set PSM_PYTHON=C:\path\to\python.exe

set "PYTHON_EXE=D:\git\powerSupplyMaster\.venv\Scripts\python.exe"
if defined PSM_PYTHON set "PYTHON_EXE=%PSM_PYTHON%"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not found: %PYTHON_EXE%
    echo Set PSM_PYTHON to the main workspace venv python.exe and retry.
    pause
    exit /b 1
)

pushd "%~dp0" || (
    echo [ERROR] Cannot enter launcher directory: %~dp0
    pause
    exit /b 1
)

echo Starting powerSupplyMaster from %CD%
echo Python: %PYTHON_EXE%
"%PYTHON_EXE%" src/app.py %*
set "EXIT_CODE=%ERRORLEVEL%"
popd

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] Application exited with code %EXIT_CODE%.
    pause
)

endlocal & exit /b %EXIT_CODE%
