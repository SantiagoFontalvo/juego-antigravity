@echo off
setlocal
cd /d "%~dp0"
title Metroidvania 2D Modular

echo ========================================================
echo        INICIANDO METROIDVANIA 2D MODULAR
echo ========================================================
echo Carpeta actual: %CD%

:: Matar cualquier proceso previo colgado silenciosamente
taskkill /F /IM python.exe 2>nul
taskkill /F /IM py.exe 2>nul

echo Lanzando el juego...
if exist "C:\ProgramData\anaconda3\python.exe" (
    "C:\ProgramData\anaconda3\python.exe" main.py
) else (
    python main.py
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ----------------------------------------------------
    echo [ERROR] El juego se detuvo con codigo: %ERRORLEVEL%
    echo ----------------------------------------------------
)

echo.
echo Presiona cualquier tecla para salir...
pause >nul
