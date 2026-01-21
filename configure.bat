@echo off
REM SIGL Print Agent - Lanzador del Configurador (Windows)

echo.
echo ================================================
echo   SIGL Print Agent - Configurador
echo ================================================
echo.

REM Cambiar al directorio del script
cd /d "%~dp0"

REM Verificar si existe entorno virtual
if not exist "venv" (
    echo Entorno virtual no encontrado.
    echo Ejecute primero: install.bat
    echo.
    pause
    exit /b 1
)

REM Activar entorno virtual
echo Activando entorno virtual...
call venv\Scripts\activate.bat

REM Verificar dependencias
python -c "import pydantic" 2>nul
if errorlevel 1 (
    echo Instalando dependencia pydantic...
    pip install pydantic>=2.0.0 --quiet
)

REM Ejecutar configurador
echo Iniciando configurador...
echo.

python tools\configure.py %*

REM Desactivar entorno virtual
call venv\Scripts\deactivate.bat 2>nul

echo.
echo Configuracion finalizada.
pause
