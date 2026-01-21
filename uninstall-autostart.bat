@echo off
echo ============================================
echo   SIGL Print Agent - Desinstalar Autostart
echo ============================================
echo.

schtasks /delete /tn "SIGL Print Agent" /f

if %errorlevel%==0 (
    echo.
    echo Autostart desinstalado correctamente!
    echo El Print Agent ya no iniciara automaticamente.
) else (
    echo.
    echo No se encontro la tarea o error al eliminar.
    echo Puede que el autostart no estuviera instalado.
)
echo.
pause
