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
    echo Python no esta instalado. Instalando automaticamente...
    echo.

    REM Descargar instalador de Python
    echo Descargando Python 3.11.9...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '%TEMP%\python-installer.exe'"
    if errorlevel 1 (
        echo ERROR: No se pudo descargar Python.
        pause
        exit /b 1
    )

    REM Instalar Python silenciosamente
    echo Instalando Python (esto puede tardar unos minutos^)...
    %TEMP%\python-installer.exe /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
    if errorlevel 1 (
        echo ERROR: Fallo la instalacion de Python.
        pause
        exit /b 1
    )

    REM Actualizar PATH en la sesion actual
    for /f "tokens=2*" %%a in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USER_PATH=%%b"
    set "PATH=%USER_PATH%;%PATH%"

    REM Limpiar instalador
    del "%TEMP%\python-installer.exe" >nul 2>&1

    REM Verificar instalacion
    python --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python se instalo pero no se encuentra en PATH.
        echo Por favor reinicie la terminal e intente de nuevo.
        pause
        exit /b 1
    )
    echo Python instalado correctamente!
    echo.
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
