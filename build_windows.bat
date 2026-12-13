@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==^> Verificando Python...
where python >nul 2>nul
if errorlevel 1 (
    echo Error: No se encontro Python en el PATH. Instala Python 3 desde python.org.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo ==^> Creando entorno virtual .venv...
    python -m venv .venv
)

set "PYTHON=.venv\Scripts\python.exe"

echo ==^> Instalando dependencias y PyInstaller...
"%PYTHON%" -m pip install --upgrade pip
"%PYTHON%" -m pip install -r requirements.txt pyinstaller

echo ==^> Generando icono...
"%PYTHON%" packaging\make_icon.py

echo ==^> Compilando PuntosSuspensivos.exe...
if exist dist rmdir /s /q dist
"%PYTHON%" -m PyInstaller --noconfirm --clean PuntosSuspensivos.spec

if not exist "dist\PuntosSuspensivos.exe" (
    echo Error: No se genero dist\PuntosSuspensivos.exe
    pause
    exit /b 1
)

if not exist release mkdir release
copy /y "dist\PuntosSuspensivos.exe" "release\PuntosSuspensivos.exe" >nul
powershell -NoProfile -Command "Compress-Archive -Path 'dist\PuntosSuspensivos.exe' -DestinationPath 'release\PuntosSuspensivos-Windows.zip' -Force"

echo.
echo Listo! Ejecutable generado en:
echo   release\PuntosSuspensivos.exe
echo   release\PuntosSuspensivos-Windows.zip
pause
