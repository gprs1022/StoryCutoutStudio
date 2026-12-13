@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ========================================================
echo   StoryCutoutStudio - Preflight & Studio Launcher
echo ========================================================

set "PY_EXE="
if exist "%USERPROFILE%\.storycutout\venv\Scripts\python.exe" (
  set "PY_EXE=%USERPROFILE%\.storycutout\venv\Scripts\python.exe"
) else (
  for /f "delims=" %%I in ('where python 2^>nul') do (
    if "!PY_EXE!"=="" set "PY_EXE=%%I"
  )
)

if "!PY_EXE!"=="" (
  echo [ERROR] Python 3.10+ not found. Run install.ps1 or: python install storycutout
  pause
  exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Node.js 18+ not found on PATH. Install Node.js LTS and retry.
  pause
  exit /b 1
)

echo [1/3] Checking hardware profile (CPU / RTX GPU / FFmpeg)...
"!PY_EXE!" scripts\studio.py hardware --write
if errorlevel 1 (
  echo [WARNING] Hardware probe returned warnings; continuing with safe defaults.
)

set "PROJ=examples\jungle-story.json"
if exist "project.json" set "PROJ=project.json"

echo [2/3] Launching StoryCutout Studio Editor for %PROJ%...
echo       Open http://127.0.0.1:4321 in your browser.
start "" http://127.0.0.1:4321
"!PY_EXE!" scripts\studio.py edit "%PROJ%" --out renders
if errorlevel 1 (
  echo.
  echo [ERROR] StoryCutout Studio exited with an error.
  echo Recovery: Run "python install storycutout" or check renderer\dist-editor exists.
  pause
  exit /b 1
)
