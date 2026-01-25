#!/bin/bash
# Instalador de autostart para SIGL Print Agent - Linux/Mac
# ==========================================================

set -e

# Colores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_NAME="sigl-print-agent"

echo ""
echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}  SIGL Print Agent - Instalar Autostart${NC}"
echo -e "${BLUE}============================================${NC}"
echo ""

# Verificar que existe el entorno virtual
if [ ! -d "$INSTALL_DIR/venv" ]; then
    echo -e "${RED}ERROR: No se encontro el entorno virtual.${NC}"
    echo "Ejecute primero: ./install.sh"
    exit 1
fi

# Linux - systemd
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Sistema detectado: Linux"
    echo ""
    echo "Opciones de instalacion:"
    echo "  [1] Servicio de usuario (inicia con tu sesion)"
    echo "  [2] Servicio de sistema (inicia con el sistema - requiere sudo)"
    echo "  [3] Cancelar"
    echo ""
    read -p "Opcion (1-3): " OPTION

    case $OPTION in
        1)
            # Servicio de usuario
            SYSTEMD_DIR="$HOME/.config/systemd/user"
            mkdir -p "$SYSTEMD_DIR"

            cat > "$SYSTEMD_DIR/${SERVICE_NAME}.service" << EOF
[Unit]
Description=SIGL Print Agent - Sistema de Impresion Automatica
After=network.target

[Service]
Type=simple
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/venv/bin/python $INSTALL_DIR/src/main.py
Restart=on-failure
RestartSec=10
StandardOutput=append:$INSTALL_DIR/print-agent.log
StandardError=append:$INSTALL_DIR/print-agent.log

[Install]
WantedBy=default.target
EOF

            systemctl --user daemon-reload
            systemctl --user enable ${SERVICE_NAME}
            systemctl --user start ${SERVICE_NAME}

            echo ""
            echo -e "${GREEN}Autostart instalado correctamente!${NC}"
            echo ""
            echo "Comandos utiles:"
            echo "  Ver estado:    systemctl --user status ${SERVICE_NAME}"
            echo "  Ver logs:      journalctl --user -u ${SERVICE_NAME} -f"
            echo "  Reiniciar:     systemctl --user restart ${SERVICE_NAME}"
            echo "  Detener:       systemctl --user stop ${SERVICE_NAME}"
            echo "  Desinstalar:   ./uninstall-autostart.sh"
            ;;

        2)
            # Servicio de sistema
            if [ "$EUID" -ne 0 ]; then
                echo -e "${YELLOW}Ejecutando con sudo...${NC}"
                sudo "$0" --system
                exit $?
            fi

            cat > "/etc/systemd/system/${SERVICE_NAME}.service" << EOF
[Unit]
Description=SIGL Print Agent - Sistema de Impresion Automatica
After=network.target

[Service]
Type=simple
User=$(logname)
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/venv/bin/python $INSTALL_DIR/src/main.py
Restart=on-failure
RestartSec=10
StandardOutput=append:$INSTALL_DIR/print-agent.log
StandardError=append:$INSTALL_DIR/print-agent.log

[Install]
WantedBy=multi-user.target
EOF

            systemctl daemon-reload
            systemctl enable ${SERVICE_NAME}
            systemctl start ${SERVICE_NAME}

            echo ""
            echo -e "${GREEN}Autostart de sistema instalado correctamente!${NC}"
            echo ""
            echo "Comandos utiles:"
            echo "  Ver estado:    sudo systemctl status ${SERVICE_NAME}"
            echo "  Ver logs:      sudo journalctl -u ${SERVICE_NAME} -f"
            echo "  Reiniciar:     sudo systemctl restart ${SERVICE_NAME}"
            echo "  Detener:       sudo systemctl stop ${SERVICE_NAME}"
            ;;

        3)
            echo "Instalacion cancelada."
            exit 0
            ;;

        *)
            echo "Opcion invalida."
            exit 1
            ;;
    esac
fi

# macOS - launchd
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Sistema detectado: macOS"
    echo ""

    LAUNCHD_DIR="$HOME/Library/LaunchAgents"
    PLIST_NAME="com.sigl.print-agent.plist"

    mkdir -p "$LAUNCHD_DIR"

    cat > "$LAUNCHD_DIR/$PLIST_NAME" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.sigl.print-agent</string>
    <key>ProgramArguments</key>
    <array>
        <string>$INSTALL_DIR/venv/bin/python</string>
        <string>$INSTALL_DIR/src/main.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$INSTALL_DIR</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    <key>StandardOutPath</key>
    <string>$INSTALL_DIR/print-agent.log</string>
    <key>StandardErrorPath</key>
    <string>$INSTALL_DIR/print-agent.log</string>
</dict>
</plist>
EOF

    launchctl load "$LAUNCHD_DIR/$PLIST_NAME"

    echo ""
    echo -e "${GREEN}Autostart instalado correctamente!${NC}"
    echo ""
    echo "Comandos utiles:"
    echo "  Ver estado:    launchctl list | grep sigl"
    echo "  Detener:       launchctl unload $LAUNCHD_DIR/$PLIST_NAME"
    echo "  Reiniciar:     launchctl unload $LAUNCHD_DIR/$PLIST_NAME && launchctl load $LAUNCHD_DIR/$PLIST_NAME"
    echo "  Desinstalar:   ./uninstall-autostart.sh"
fi

echo ""
