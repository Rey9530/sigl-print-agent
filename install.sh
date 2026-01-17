#!/bin/bash
# Instalador del Print Agent para SIGL Encomiendas - Linux/Mac
# =============================================================

echo "================================================"
echo "  SIGL Print Agent - Instalador Linux/Mac"
echo "================================================"
echo

# Verificar si Python esta instalado
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 no esta instalado."
    echo "Instale Python 3.8 o superior:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-venv python3-pip"
    echo "  macOS: brew install python3"
    exit 1
fi

echo "[1/5] Python encontrado:"
python3 --version
echo

# Crear entorno virtual
echo "[2/5] Creando entorno virtual..."
if [ -d "venv" ]; then
    echo "    Entorno virtual ya existe, saltando..."
else
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: No se pudo crear el entorno virtual."
        echo "Instale python3-venv: sudo apt install python3-venv"
        exit 1
    fi
fi
echo

# Activar entorno virtual e instalar dependencias
echo "[3/5] Instalando dependencias..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Fallo la instalacion de dependencias."
    exit 1
fi
echo

# Configurar permisos para impresoras USB (Linux)
echo "[4/5] Configurando permisos..."
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Para impresoras USB en Linux, agregue su usuario a los grupos necesarios:"
    echo "  sudo usermod -a -G lp $USER"
    echo "  sudo usermod -a -G dialout $USER"
    echo "Luego cierre sesion y vuelva a iniciar."
    echo
fi

# Verificar configuracion
echo "[5/5] Verificando configuracion..."
if [ ! -f "config/config.yaml" ]; then
    echo
    echo "ATENCION: No existe config/config.yaml"
    echo "Por favor copie y configure:"
    echo "  cp config/config.yaml.example config/config.yaml"
    echo "  nano config/config.yaml"
fi
echo

echo "================================================"
echo "  Instalacion completada!"
echo "================================================"
echo
echo "Para ejecutar el Print Agent:"
echo "  1. Edite config/config.yaml con su configuracion"
echo "  2. Ejecute: ./run.sh"
echo
echo "Para encontrar el Vendor ID y Product ID de su impresora USB:"
echo "  lsusb"
echo
