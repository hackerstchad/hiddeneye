@echo off
setlocal
cd /d "%~dp0"
title CyberEye

rem Verifie rapidement que les dependances sont presentes.
python -c "import pygame, numpy" >nul 2>nul
if errorlevel 1 (
    echo ============================================
    echo   CyberEye - dependances manquantes
    echo ============================================
    echo.
    echo Lancez d'abord INSTALL.bat, ou tapez :
    echo   python -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

rem Lance sans fenetre de console si pythonw est disponible.
where pythonw >nul 2>nul
if errorlevel 1 (
    start "" python "CyberEye.py" --mode wallpaper
) else (
    start "" pythonw "CyberEye.py" --mode wallpaper
)
exit /b 0
