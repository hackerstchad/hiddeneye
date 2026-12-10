@echo off
setlocal
cd /d "%~dp0"
title CyberEye - installation

echo ============================================
echo   CyberEye - installation des dependances
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python est introuvable dans le PATH.
    echo.
    echo Installez Python 3.10 ou plus recent depuis :
    echo   https://www.python.org/downloads/windows/
    echo en cochant "Add python.exe to PATH", puis relancez ce fichier.
    echo.
    pause
    exit /b 1
)

python -c "import sys; print('Python', sys.version.split()[0], 'detecte.')"
echo.

echo Mise a jour de pip...
python -m pip install --upgrade pip
echo.
echo Installation de pygame-ce et numpy...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERREUR] L'installation a echoue. Lisez les messages ci-dessus.
    echo.
    echo Astuce : si pygame classique est deja installe, desinstallez-le :
    echo   python -m pip uninstall -y pygame
    echo   python -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

python -c "import pygame, numpy; print('OK - pygame', pygame.version.ver, '/ numpy', numpy.__version__)"
echo.
echo Installation terminee.
echo Double-cliquez maintenant sur START.bat pour afficher l'oeil.
echo.
pause
