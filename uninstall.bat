@echo off
REM Desinstalador completo del Print Agent para SIGL Encomiendas - Windows
REM ======================================================================
setlocal enabledelayedexpansion

echo.
echo ============================================================
echo   SIGL Print Agent - DESINSTALADOR COMPLETO
echo ============================================================
echo.
echo Este script eliminara:
echo   [1] Tarea programada de autostart
echo   [2] Entorno virtual (venv)
echo   [3] Archivos de configuracion
echo   [4] Archivos de log
echo   [5] Archivos temporales y cache
echo.
echo ============================================================
echo.

set INSTALL_DIR=%~dp0

:MENU
echo Seleccione una opcion:
echo.
echo   [1] Desinstalacion COMPLETA (eliminar todo excepto el codigo)
echo   [2] Solo eliminar AUTOSTART (tarea programada)
echo   [3] Solo eliminar VENV (entorno virtual)
echo   [4] Solo eliminar CONFIGURACION y LOGS
echo   [5] Eliminar TODO incluyendo esta carpeta
echo   [6] Cancelar
echo.
set /p OPTION="Opcion (1-6): "

if "%OPTION%"=="1" goto FULL_UNINSTALL
if "%OPTION%"=="2" goto REMOVE_AUTOSTART
if "%OPTION%"=="3" goto REMOVE_VENV
if "%OPTION%"=="4" goto REMOVE_CONFIG
if "%OPTION%"=="5" goto REMOVE_ALL
if "%OPTION%"=="6" goto CANCEL
echo Opcion invalida.
goto MENU

:REMOVE_AUTOSTART
echo.
echo [*] Eliminando tarea programada...
schtasks /delete /tn "SIGL Print Agent" /f >nul 2>&1
if %errorlevel%==0 (
    echo     Tarea "SIGL Print Agent" eliminada.
) else (
    echo     No se encontro tarea programada o ya fue eliminada.
)

REM Verificar si hay acceso directo en Startup
set STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
if exist "%STARTUP_FOLDER%\SIGL Print Agent.lnk" (
    del "%STARTUP_FOLDER%\SIGL Print Agent.lnk" >nul 2>&1
    echo     Acceso directo de inicio eliminado.
)
if exist "%STARTUP_FOLDER%\sigl-print-agent.lnk" (
    del "%STARTUP_FOLDER%\sigl-print-agent.lnk" >nul 2>&1
    echo     Acceso directo de inicio eliminado.
)

echo     Autostart eliminado correctamente.
goto END

:REMOVE_VENV
echo.
echo [*] Eliminando entorno virtual...
if exist "%INSTALL_DIR%venv" (
    rmdir /s /q "%INSTALL_DIR%venv" 2>nul
    if exist "%INSTALL_DIR%venv" (
        echo     Cerrando procesos Python...
        taskkill /f /im python.exe >nul 2>&1
        taskkill /f /im pythonw.exe >nul 2>&1
        timeout /t 2 >nul
        rmdir /s /q "%INSTALL_DIR%venv" 2>nul
    )
    if not exist "%INSTALL_DIR%venv" (
        echo     Entorno virtual eliminado.
    ) else (
        echo     ERROR: No se pudo eliminar venv. Puede estar en uso.
        echo     Cierre todos los procesos Python e intente de nuevo.
    )
) else (
    echo     No se encontro entorno virtual.
)
goto END

:REMOVE_CONFIG
echo.
echo [*] Eliminando archivos de configuracion...
if exist "%INSTALL_DIR%config\config.yaml" (
    del "%INSTALL_DIR%config\config.yaml" >nul 2>&1
    echo     config.yaml eliminado.
)
if exist "%INSTALL_DIR%config\config.yaml.backup" (
    del "%INSTALL_DIR%config\config.yaml.backup" >nul 2>&1
    echo     config.yaml.backup eliminado.
)

echo.
echo [*] Eliminando archivos de log...
if exist "%INSTALL_DIR%print-agent.log" (
    del "%INSTALL_DIR%print-agent.log" >nul 2>&1
    echo     print-agent.log eliminado.
)
if exist "%INSTALL_DIR%*.log" (
    del "%INSTALL_DIR%*.log" >nul 2>&1
    echo     Archivos .log eliminados.
)

echo.
echo [*] Eliminando cache de Python...
if exist "%INSTALL_DIR%src\__pycache__" (
    rmdir /s /q "%INSTALL_DIR%src\__pycache__" >nul 2>&1
    echo     src\__pycache__ eliminado.
)
if exist "%INSTALL_DIR%src\printers\__pycache__" (
    rmdir /s /q "%INSTALL_DIR%src\printers\__pycache__" >nul 2>&1
    echo     src\printers\__pycache__ eliminado.
)
if exist "%INSTALL_DIR%tools\__pycache__" (
    rmdir /s /q "%INSTALL_DIR%tools\__pycache__" >nul 2>&1
    echo     tools\__pycache__ eliminado.
)

echo     Configuracion y logs eliminados.
goto END

:FULL_UNINSTALL
echo.
echo ============================================
echo   DESINSTALACION COMPLETA EN PROGRESO...
echo ============================================
echo.

REM Eliminar autostart
echo [1/4] Eliminando autostart...
schtasks /delete /tn "SIGL Print Agent" /f >nul 2>&1
if %errorlevel%==0 (
    echo       Tarea programada eliminada.
) else (
    echo       No habia tarea programada.
)

set STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
if exist "%STARTUP_FOLDER%\SIGL Print Agent.lnk" del "%STARTUP_FOLDER%\SIGL Print Agent.lnk" >nul 2>&1
if exist "%STARTUP_FOLDER%\sigl-print-agent.lnk" del "%STARTUP_FOLDER%\sigl-print-agent.lnk" >nul 2>&1

REM Detener procesos
echo.
echo [2/4] Deteniendo procesos del Print Agent...
taskkill /f /im python.exe /fi "WINDOWTITLE eq SIGL*" >nul 2>&1
wmic process where "commandline like '%%main.py%%'" delete >nul 2>&1
timeout /t 1 >nul

REM Eliminar venv
echo.
echo [3/4] Eliminando entorno virtual...
if exist "%INSTALL_DIR%venv" (
    rmdir /s /q "%INSTALL_DIR%venv" 2>nul
    if not exist "%INSTALL_DIR%venv" (
        echo       Entorno virtual eliminado.
    ) else (
        echo       Advertencia: No se pudo eliminar venv completamente.
    )
) else (
    echo       No habia entorno virtual.
)

REM Eliminar config y logs
echo.
echo [4/4] Eliminando configuracion, logs y cache...
if exist "%INSTALL_DIR%config\config.yaml" del "%INSTALL_DIR%config\config.yaml" >nul 2>&1
if exist "%INSTALL_DIR%config\config.yaml.backup" del "%INSTALL_DIR%config\config.yaml.backup" >nul 2>&1
if exist "%INSTALL_DIR%print-agent.log" del "%INSTALL_DIR%print-agent.log" >nul 2>&1
del "%INSTALL_DIR%*.log" >nul 2>&1

REM Eliminar cache
for /d /r "%INSTALL_DIR%" %%d in (__pycache__) do (
    if exist "%%d" rmdir /s /q "%%d" >nul 2>&1
)

echo       Configuracion y logs eliminados.

echo.
echo ============================================
echo   DESINSTALACION COMPLETADA
echo ============================================
echo.
echo Se ha eliminado:
echo   - Tarea programada de autostart
echo   - Entorno virtual (venv)
echo   - Archivos de configuracion
echo   - Archivos de log
echo   - Cache de Python
echo.
echo El codigo fuente se ha conservado.
echo Para reinstalar, ejecute: install.bat
echo.
goto END

:REMOVE_ALL
echo.
echo ============================================
echo   ADVERTENCIA: ELIMINACION TOTAL
echo ============================================
echo.
echo Esta opcion eliminara TODO incluyendo:
echo   - Todo lo de la desinstalacion completa
echo   - Codigo fuente
echo   - Esta carpeta completa
echo.
echo Esta accion NO se puede deshacer!
echo.
set /p CONFIRM="Escriba 'ELIMINAR' para confirmar: "
if not "%CONFIRM%"=="ELIMINAR" (
    echo Operacion cancelada.
    goto END
)

echo.
echo Eliminando autostart...
schtasks /delete /tn "SIGL Print Agent" /f >nul 2>&1
set STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
if exist "%STARTUP_FOLDER%\SIGL Print Agent.lnk" del "%STARTUP_FOLDER%\SIGL Print Agent.lnk" >nul 2>&1

echo Deteniendo procesos...
taskkill /f /im python.exe /fi "WINDOWTITLE eq SIGL*" >nul 2>&1
wmic process where "commandline like '%%main.py%%'" delete >nul 2>&1
timeout /t 2 >nul

echo Eliminando carpeta de instalacion...
cd /d "%TEMP%"
rmdir /s /q "%INSTALL_DIR%" 2>nul

if exist "%INSTALL_DIR%" (
    echo.
    echo ERROR: No se pudo eliminar la carpeta completamente.
    echo Algunos archivos pueden estar en uso.
    echo Cierre todas las aplicaciones e intente manualmente.
) else (
    echo.
    echo ============================================
    echo   ELIMINACION TOTAL COMPLETADA
    echo ============================================
    echo.
    echo La carpeta sigl-print-agent ha sido eliminada.
)
goto EOF

:CANCEL
echo.
echo Operacion cancelada.
goto END

:END
echo.
pause

:EOF
