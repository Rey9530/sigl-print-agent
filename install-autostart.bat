@echo off
echo ============================================
echo   SIGL Print Agent - Instalar Autostart
echo ============================================
echo.

:: Obtener ruta actual
set INSTALL_DIR=%~dp0

:: Crear tarea programada
schtasks /create /tn "SIGL Print Agent" ^
    /tr "wscript.exe \"%INSTALL_DIR%run-hidden.vbs\"" ^
    /sc onlogon ^
    /rl highest ^
    /f

if %errorlevel%==0 (
    echo.
    echo Autostart instalado correctamente!
    echo El Print Agent iniciara automaticamente al encender la PC.
    echo.
    echo Para verificar, abra el Programador de tareas (Task Scheduler)
    echo y busque la tarea "SIGL Print Agent".
) else (
    echo.
    echo Error al instalar autostart.
    echo Ejecute este script como Administrador si es necesario.
)
echo.
pause
