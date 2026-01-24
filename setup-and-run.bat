@echo off
setlocal
cd /d "%~dp0"

echo ====================================
echo    SIGL Print Agent - Setup
echo ====================================
echo.

REM ========== 1. VERIFICAR/INSTALAR ENTORNO ==========
if not exist "venv\Scripts\python.exe" (
    echo [1/4] Instalando entorno virtual...
    call install.bat
    if errorlevel 1 (
        echo ERROR: Fallo la instalacion del entorno.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Entorno virtual OK
)

REM ========== 2. CONFIGURACION ==========
if not exist "config\config.yaml" (
    echo [2/4] No hay configuracion. Abriendo configurador web...
    echo       Guarde la configuracion y cierre la ventana del navegador para continuar.
    echo.
    call venv\Scripts\activate.bat
    python tools\web_config.py
    call deactivate

    REM Verificar si se creo la configuracion
    if not exist "config\config.yaml" (
        echo.
        echo ADVERTENCIA: No se creo configuracion. El agente puede no funcionar.
        echo Ejecute este script nuevamente despues de configurar.
    )
) else (
    echo [2/4] Configuracion OK
)

REM ========== 3. REGISTRAR AUTOSTART ==========
schtasks /query /tn "SIGL Print Agent" >nul 2>&1
if errorlevel 1 (
    echo [3/4] Registrando inicio automatico...

    REM Crear tarea programada directamente (sin llamar al script que hace pause)
    schtasks /create /tn "SIGL Print Agent" ^
        /tr "wscript.exe \"%~dp0run-hidden.vbs\"" ^
        /sc onlogon ^
        /rl highest ^
        /f >nul 2>&1

    if errorlevel 1 (
        echo       NOTA: No se pudo registrar autostart. Puede requerir permisos de Administrador.
    ) else (
        echo       Autostart registrado correctamente.
    )
) else (
    echo [3/4] Autostart ya registrado
)

REM ========== 4. REINICIAR AGENTE ==========
echo [4/4] Iniciando Print Agent...

REM Matar proceso existente si hay (buscar python ejecutando main.py)
for /f "tokens=2 delims=," %%a in ('tasklist /fi "imagename eq python.exe" /fo csv /nh 2^>nul') do (
    wmic process where "processid=%%~a" get commandline 2>nul | find "main.py" >nul && (
        taskkill /f /pid %%~a >nul 2>&1
        echo       Proceso anterior terminado.
    )
)

REM Tambien buscar pythonw.exe (modo oculto)
for /f "tokens=2 delims=," %%a in ('tasklist /fi "imagename eq pythonw.exe" /fo csv /nh 2^>nul') do (
    wmic process where "processid=%%~a" get commandline 2>nul | find "main.py" >nul && (
        taskkill /f /pid %%~a >nul 2>&1
        echo       Proceso anterior (oculto) terminado.
    )
)

REM Pequeña pausa para asegurar que el proceso termino
timeout /t 1 /nobreak >nul

REM Iniciar en background usando el VBS existente
start "" wscript.exe "%~dp0run-hidden.vbs"

echo.
echo ====================================
echo   Print Agent iniciado correctamente
echo ====================================
echo.
echo - El agente esta corriendo en segundo plano
echo - Se ejecutara automaticamente al iniciar Windows
echo - Para reconfigurar, elimine config\config.yaml y ejecute este script
echo.
pause
