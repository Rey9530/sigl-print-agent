@echo off
REM Ejecutar el Print Agent - Windows
REM ==================================

echo ================================================
echo   SIGL Print Agent
echo ================================================
echo.

REM Verificar entorno virtual
if not exist venv\Scripts\python.exe (
    echo ERROR: Entorno virtual no encontrado.
    echo Ejecute install.bat primero.
    pause
    exit /b 1
)

REM Verificar configuracion
if not exist config\config.yaml (
    echo ERROR: Archivo de configuracion no encontrado.
    echo Copie config\config.yaml.example a config\config.yaml
    echo y configure los valores necesarios.
    pause
    exit /b 1
)

echo Iniciando Print Agent...
echo Presione Ctrl+C para detener.
echo.

venv\Scripts\python.exe src\main.py

pause
