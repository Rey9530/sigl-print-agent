#!/bin/bash
# Desinstalador completo del Print Agent para SIGL Encomiendas - Linux/Mac
# =========================================================================

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Directorio de instalacion
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_NAME="sigl-print-agent"

echo ""
echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  SIGL Print Agent - DESINSTALADOR COMPLETO${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""
echo "Este script eliminara:"
echo "  [1] Servicio systemd / launchd de autostart"
echo "  [2] Entorno virtual (venv)"
echo "  [3] Archivos de configuracion"
echo "  [4] Archivos de log"
echo "  [5] Archivos temporales y cache"
echo ""
echo -e "${BLUE}============================================================${NC}"
echo ""

# Funcion para eliminar autostart
remove_autostart() {
    echo -e "${YELLOW}[*] Eliminando autostart...${NC}"

    # Linux - systemd
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        SYSTEMD_USER="$HOME/.config/systemd/user"
        SYSTEMD_SYSTEM="/etc/systemd/system"

        # Servicio de usuario
        if [ -f "$SYSTEMD_USER/${SERVICE_NAME}.service" ]; then
            systemctl --user stop ${SERVICE_NAME} 2>/dev/null || true
            systemctl --user disable ${SERVICE_NAME} 2>/dev/null || true
            rm -f "$SYSTEMD_USER/${SERVICE_NAME}.service"
            systemctl --user daemon-reload 2>/dev/null || true
            echo "    Servicio de usuario systemd eliminado."
        fi

        # Servicio de sistema (requiere sudo)
        if [ -f "$SYSTEMD_SYSTEM/${SERVICE_NAME}.service" ]; then
            echo "    Se encontro servicio de sistema. Requiere permisos de administrador."
            if [ "$EUID" -eq 0 ]; then
                systemctl stop ${SERVICE_NAME} 2>/dev/null || true
                systemctl disable ${SERVICE_NAME} 2>/dev/null || true
                rm -f "$SYSTEMD_SYSTEM/${SERVICE_NAME}.service"
                systemctl daemon-reload 2>/dev/null || true
                echo "    Servicio de sistema systemd eliminado."
            else
                echo -e "${YELLOW}    Ejecute: sudo systemctl disable ${SERVICE_NAME} && sudo rm /etc/systemd/system/${SERVICE_NAME}.service${NC}"
            fi
        fi

        # Crontab
        if crontab -l 2>/dev/null | grep -q "$INSTALL_DIR"; then
            crontab -l 2>/dev/null | grep -v "$INSTALL_DIR" | crontab -
            echo "    Entrada de crontab eliminada."
        fi

        # Autostart de escritorio
        AUTOSTART_DIR="$HOME/.config/autostart"
        if [ -f "$AUTOSTART_DIR/${SERVICE_NAME}.desktop" ]; then
            rm -f "$AUTOSTART_DIR/${SERVICE_NAME}.desktop"
            echo "    Archivo .desktop de autostart eliminado."
        fi
    fi

    # macOS - launchd
    if [[ "$OSTYPE" == "darwin"* ]]; then
        LAUNCHD_USER="$HOME/Library/LaunchAgents"
        LAUNCHD_SYSTEM="/Library/LaunchDaemons"
        PLIST_NAME="com.sigl.print-agent.plist"

        # Agente de usuario
        if [ -f "$LAUNCHD_USER/$PLIST_NAME" ]; then
            launchctl unload "$LAUNCHD_USER/$PLIST_NAME" 2>/dev/null || true
            rm -f "$LAUNCHD_USER/$PLIST_NAME"
            echo "    LaunchAgent de usuario eliminado."
        fi

        # Daemon de sistema
        if [ -f "$LAUNCHD_SYSTEM/$PLIST_NAME" ]; then
            if [ "$EUID" -eq 0 ]; then
                launchctl unload "$LAUNCHD_SYSTEM/$PLIST_NAME" 2>/dev/null || true
                rm -f "$LAUNCHD_SYSTEM/$PLIST_NAME"
                echo "    LaunchDaemon de sistema eliminado."
            else
                echo -e "${YELLOW}    Ejecute: sudo launchctl unload $LAUNCHD_SYSTEM/$PLIST_NAME${NC}"
            fi
        fi
    fi

    echo -e "${GREEN}    Autostart eliminado.${NC}"
}

# Funcion para eliminar venv
remove_venv() {
    echo -e "${YELLOW}[*] Eliminando entorno virtual...${NC}"

    if [ -d "$INSTALL_DIR/venv" ]; then
        # Desactivar venv si esta activo
        deactivate 2>/dev/null || true

        # Matar procesos Python que puedan estar usandolo
        pkill -f "$INSTALL_DIR/venv" 2>/dev/null || true
        sleep 1

        rm -rf "$INSTALL_DIR/venv"
        if [ ! -d "$INSTALL_DIR/venv" ]; then
            echo -e "${GREEN}    Entorno virtual eliminado.${NC}"
        else
            echo -e "${RED}    ERROR: No se pudo eliminar venv completamente.${NC}"
        fi
    else
        echo "    No se encontro entorno virtual."
    fi
}

# Funcion para eliminar config y logs
remove_config() {
    echo -e "${YELLOW}[*] Eliminando configuracion y logs...${NC}"

    # Config
    if [ -f "$INSTALL_DIR/config/config.yaml" ]; then
        rm -f "$INSTALL_DIR/config/config.yaml"
        echo "    config.yaml eliminado."
    fi
    if [ -f "$INSTALL_DIR/config/config.yaml.backup" ]; then
        rm -f "$INSTALL_DIR/config/config.yaml.backup"
        echo "    config.yaml.backup eliminado."
    fi

    # Logs
    rm -f "$INSTALL_DIR"/*.log 2>/dev/null
    rm -f "$INSTALL_DIR/print-agent.log" 2>/dev/null
    echo "    Archivos de log eliminados."

    # Cache de Python
    find "$INSTALL_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find "$INSTALL_DIR" -type f -name "*.pyc" -delete 2>/dev/null || true
    echo "    Cache de Python eliminado."

    echo -e "${GREEN}    Configuracion y logs eliminados.${NC}"
}

# Funcion para detener procesos
stop_processes() {
    echo -e "${YELLOW}[*] Deteniendo procesos del Print Agent...${NC}"

    # Buscar y matar procesos
    pkill -f "main.py" 2>/dev/null || true
    pkill -f "sigl-print-agent" 2>/dev/null || true

    # Esperar un momento
    sleep 1

    echo "    Procesos detenidos."
}

# Funcion de desinstalacion completa
full_uninstall() {
    echo ""
    echo -e "${BLUE}============================================${NC}"
    echo -e "${BLUE}  DESINSTALACION COMPLETA EN PROGRESO...${NC}"
    echo -e "${BLUE}============================================${NC}"
    echo ""

    stop_processes
    echo ""
    remove_autostart
    echo ""
    remove_venv
    echo ""
    remove_config

    echo ""
    echo -e "${GREEN}============================================${NC}"
    echo -e "${GREEN}  DESINSTALACION COMPLETADA${NC}"
    echo -e "${GREEN}============================================${NC}"
    echo ""
    echo "Se ha eliminado:"
    echo "  - Servicios de autostart"
    echo "  - Entorno virtual (venv)"
    echo "  - Archivos de configuracion"
    echo "  - Archivos de log"
    echo "  - Cache de Python"
    echo ""
    echo "El codigo fuente se ha conservado."
    echo "Para reinstalar, ejecute: ./install.sh"
    echo ""
}

# Funcion para eliminar todo
remove_all() {
    echo ""
    echo -e "${RED}============================================${NC}"
    echo -e "${RED}  ADVERTENCIA: ELIMINACION TOTAL${NC}"
    echo -e "${RED}============================================${NC}"
    echo ""
    echo "Esta opcion eliminara TODO incluyendo:"
    echo "  - Todo lo de la desinstalacion completa"
    echo "  - Codigo fuente"
    echo "  - Esta carpeta completa"
    echo ""
    echo -e "${RED}Esta accion NO se puede deshacer!${NC}"
    echo ""
    read -p "Escriba 'ELIMINAR' para confirmar: " CONFIRM

    if [ "$CONFIRM" != "ELIMINAR" ]; then
        echo "Operacion cancelada."
        exit 0
    fi

    stop_processes
    remove_autostart

    echo -e "${YELLOW}[*] Eliminando carpeta de instalacion...${NC}"
    cd /tmp
    rm -rf "$INSTALL_DIR"

    if [ ! -d "$INSTALL_DIR" ]; then
        echo ""
        echo -e "${GREEN}============================================${NC}"
        echo -e "${GREEN}  ELIMINACION TOTAL COMPLETADA${NC}"
        echo -e "${GREEN}============================================${NC}"
        echo ""
        echo "La carpeta sigl-print-agent ha sido eliminada."
    else
        echo -e "${RED}ERROR: No se pudo eliminar la carpeta completamente.${NC}"
    fi
}

# Menu principal
show_menu() {
    echo "Seleccione una opcion:"
    echo ""
    echo "  [1] Desinstalacion COMPLETA (eliminar todo excepto el codigo)"
    echo "  [2] Solo eliminar AUTOSTART (servicios systemd/launchd)"
    echo "  [3] Solo eliminar VENV (entorno virtual)"
    echo "  [4] Solo eliminar CONFIGURACION y LOGS"
    echo "  [5] Eliminar TODO incluyendo esta carpeta"
    echo "  [6] Cancelar"
    echo ""
    read -p "Opcion (1-6): " OPTION

    case $OPTION in
        1)
            full_uninstall
            ;;
        2)
            remove_autostart
            ;;
        3)
            remove_venv
            ;;
        4)
            remove_config
            ;;
        5)
            remove_all
            ;;
        6)
            echo "Operacion cancelada."
            exit 0
            ;;
        *)
            echo "Opcion invalida."
            show_menu
            ;;
    esac
}

# Ejecutar menu
show_menu
