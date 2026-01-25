#!/bin/bash
# Desinstalador de autostart para SIGL Print Agent - Linux/Mac
# =============================================================

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SERVICE_NAME="sigl-print-agent"
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}  SIGL Print Agent - Desinstalar Autostart${NC}"
echo -e "${BLUE}============================================${NC}"
echo ""

REMOVED=0

# Linux - systemd
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Servicio de usuario
    SYSTEMD_USER="$HOME/.config/systemd/user"
    if [ -f "$SYSTEMD_USER/${SERVICE_NAME}.service" ]; then
        echo "Eliminando servicio de usuario..."
        systemctl --user stop ${SERVICE_NAME} 2>/dev/null || true
        systemctl --user disable ${SERVICE_NAME} 2>/dev/null || true
        rm -f "$SYSTEMD_USER/${SERVICE_NAME}.service"
        systemctl --user daemon-reload 2>/dev/null || true
        echo -e "${GREEN}Servicio de usuario eliminado.${NC}"
        REMOVED=1
    fi

    # Servicio de sistema
    if [ -f "/etc/systemd/system/${SERVICE_NAME}.service" ]; then
        echo "Eliminando servicio de sistema (requiere sudo)..."
        sudo systemctl stop ${SERVICE_NAME} 2>/dev/null || true
        sudo systemctl disable ${SERVICE_NAME} 2>/dev/null || true
        sudo rm -f "/etc/systemd/system/${SERVICE_NAME}.service"
        sudo systemctl daemon-reload 2>/dev/null || true
        echo -e "${GREEN}Servicio de sistema eliminado.${NC}"
        REMOVED=1
    fi

    # Crontab
    if crontab -l 2>/dev/null | grep -q "$INSTALL_DIR"; then
        echo "Eliminando entrada de crontab..."
        crontab -l 2>/dev/null | grep -v "$INSTALL_DIR" | crontab -
        echo -e "${GREEN}Entrada de crontab eliminada.${NC}"
        REMOVED=1
    fi

    # Desktop autostart
    if [ -f "$HOME/.config/autostart/${SERVICE_NAME}.desktop" ]; then
        rm -f "$HOME/.config/autostart/${SERVICE_NAME}.desktop"
        echo -e "${GREEN}Archivo .desktop eliminado.${NC}"
        REMOVED=1
    fi
fi

# macOS - launchd
if [[ "$OSTYPE" == "darwin"* ]]; then
    PLIST_NAME="com.sigl.print-agent.plist"

    # Usuario
    if [ -f "$HOME/Library/LaunchAgents/$PLIST_NAME" ]; then
        echo "Eliminando LaunchAgent..."
        launchctl unload "$HOME/Library/LaunchAgents/$PLIST_NAME" 2>/dev/null || true
        rm -f "$HOME/Library/LaunchAgents/$PLIST_NAME"
        echo -e "${GREEN}LaunchAgent eliminado.${NC}"
        REMOVED=1
    fi

    # Sistema
    if [ -f "/Library/LaunchDaemons/$PLIST_NAME" ]; then
        echo "Eliminando LaunchDaemon (requiere sudo)..."
        sudo launchctl unload "/Library/LaunchDaemons/$PLIST_NAME" 2>/dev/null || true
        sudo rm -f "/Library/LaunchDaemons/$PLIST_NAME"
        echo -e "${GREEN}LaunchDaemon eliminado.${NC}"
        REMOVED=1
    fi
fi

echo ""
if [ $REMOVED -eq 1 ]; then
    echo -e "${GREEN}Autostart desinstalado correctamente!${NC}"
    echo "El Print Agent ya no iniciara automaticamente."
else
    echo -e "${YELLOW}No se encontro autostart instalado.${NC}"
fi
echo ""
