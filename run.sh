#!/bin/bash
# Ejecutar el Print Agent - Linux/Mac
# ====================================

echo "================================================"
echo "  SIGL Print Agent"
echo "================================================"
echo

# Verificar entorno virtual
if [ ! -f "venv/bin/python" ]; then
    echo "ERROR: Entorno virtual no encontrado."
    echo "Ejecute ./install.sh primero."
    exit 1
fi

# Verificar configuracion
if [ ! -f "config/config.yaml" ]; then
    echo "ERROR: Archivo de configuracion no encontrado."
    echo "Copie config/config.yaml y configure los valores necesarios."
    exit 1
fi

echo "Iniciando Print Agent..."
echo "Presione Ctrl+C para detener."
echo

venv/bin/python src/main.py
