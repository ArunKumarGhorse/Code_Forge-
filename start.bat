@echo off
setlocal enabledelayedexpansion
title CodeForge Launcher

echo =============================================================
echo             CodeForge One-Click Project Launcher             
echo =============================================================
echo.

cd /d "%~dp0"

:: If inside parent folder and Code_Forge--arun exists, check paths
if exist "Code_Forge--arun\start.py" (
    set "PROJECT_ROOT=%~dp0Code_Forge--arun"
) else (
    set "PROJECT_ROOT=%~dp0"
)

:: Detect Python executable
set "PYTHON_CMD="

:: 1. Check Miniconda / Anaconda first (fastest and most reliable system Python)
if exist "%USERPROFILE%\miniconda3\python.exe" (
    set "PYTHON_CMD=%USERPROFILE%\miniconda3\python.exe"
    goto :FoundPython
)
if exist "%USERPROFILE%\anaconda3\python.exe" (
    set "PYTHON_CMD=%USERPROFILE%\anaconda3\python.exe"
    goto :FoundPython
)

:: 2. Check python in PATH
where python >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON_CMD=python"
    goto :FoundPython
)

:: 3. Check virtual environments
if exist "%PROJECT_ROOT%\codeforge-backend\.venv\Scripts\python.exe" (
    set "PYTHON_CMD=%PROJECT_ROOT%\codeforge-backend\.venv\Scripts\python.exe"
    goto :FoundPython
)
if exist "codeforge-backend\.venv\Scripts\python.exe" (
    set "PYTHON_CMD=%CD%\codeforge-backend\.venv\Scripts\python.exe"
    goto :FoundPython
)

:: 4. Check py launcher
where py >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON_CMD=py"
    goto :FoundPython
)

:: 5. Check local AppData python installs
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do (
    if exist "%%D\python.exe" (
        set "PYTHON_CMD=%%D\python.exe"
        goto :FoundPython
    )
)

:FoundPython
if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python 3 was not found on your system!
    echo Please install Python 3.9+ from https://www.python.org/downloads/
    echo and ensure "Add python.exe to PATH" is checked during installation.
    echo.
    pause
    exit /b 1
)

echo Using Python: %PYTHON_CMD%
echo Starting setup and launching project...
echo.

if exist "%PROJECT_ROOT%\start.py" (
    cd /d "%PROJECT_ROOT%"
    "%PYTHON_CMD%" start.py %*
) else (
    "%PYTHON_CMD%" start.py %*
)

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Launcher stopped with exit code %errorlevel%.
    pause
)
