@echo off
REM Instalador del Print Agent para SIGL Encomiendas - Windows
REM ============================================================

echo ================================================
echo   SIGL Print Agent - Instalador Windows
echo ================================================
echo.

REM Verificar si Python esta instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado.
    echo Por favor instale Python 3.8 o superior desde:
    echo https://www.python.org/downloads/
    echo.
    echo Asegurese de marcar "Add Python to PATH" durante la instalacion.
    pause
    exit /b 1
)

echo [1/4] Python encontrado:
python --version
echo.

REM Crear entorno virtual
echo [2/4] Creando entorno virtual...
if exist venv (
    echo     Entorno virtual ya existe, saltando...
) else (
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)
echo.

REM Activar entorno virtual e instalar dependencias
echo [3/4] Instalando dependencias...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Fallo la instalacion de dependencias.
    pause
    exit /b 1
)
echo.

REM Verificar configuracion
echo [4/4] Verificando configuracion...
if not exist config\config.yaml (
    echo.
    echo ATENCION: No existe config\config.yaml
    echo Por favor copie config.yaml.example y configure:
    echo   - URL del servidor
    echo   - ID del punto de servicio
    echo   - Configuracion de la impresora
)
echo.

echo ================================================
echo   Instalacion completada!
echo ================================================
echo.
echo Para ejecutar el Print Agent:
echo   1. Edite config\config.yaml con su configuracion
echo   2. Ejecute: run.bat
echo.
echo Para obtener el Vendor ID y Product ID de su impresora USB:
echo   - Abra PowerShell como Administrador
echo   - Ejecute: Get-PnpDevice -Class Printer ^| Format-List
echo   - O use Device Manager ^> Propiedades ^> Details ^> Hardware IDs
echo.
pause
