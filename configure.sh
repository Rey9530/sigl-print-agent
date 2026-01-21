#!/bin/bash
# SIGL Print Agent - Lanzador del Configurador (Linux/Mac)

set -e

# Obtener directorio del script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo "================================================"
echo "  SIGL Print Agent - Configurador"
echo "================================================"
echo ""

# Verificar si existe entorno virtual
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Entorno virtual no encontrado.${NC}"
    echo "Ejecute primero: ./install.sh"
    echo ""
    exit 1
fi

# Activar entorno virtual
echo "Activando entorno virtual..."
source venv/bin/activate

# Verificar dependencias
if ! python -c "import pydantic" 2>/dev/null; then
    echo -e "${YELLOW}Instalando dependencia pydantic...${NC}"
    pip install pydantic>=2.0.0 --quiet
fi

# Ejecutar configurador
echo "Iniciando configurador..."
echo ""

python tools/configure.py "$@"

# Desactivar entorno virtual
deactivate

echo ""
echo -e "${GREEN}Configuracion finalizada.${NC}"
