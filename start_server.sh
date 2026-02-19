#!/bin/bash
#
# Script para iniciar el servidor Widex
# Verifica instalación y levanta el servidor Flask
#

set -e

# Colores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}🚀 WIDEX SEARCH ENGINE${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Verificar si existe entorno virtual
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚠ Entorno virtual no encontrado${NC}"
    echo "Ejecutando instalación..."
    ./install.sh
fi

# Activar entorno virtual
echo -e "${YELLOW}Activando entorno virtual...${NC}"
source venv/bin/activate

# Verificar Flask
if ! python3 -c "import flask" 2>/dev/null; then
    echo -e "${YELLOW}Instalando Flask...${NC}"
    pip install flask flask-cors --quiet
fi

# Verificar base de datos
if [ ! -f "database/search_engine.db" ]; then
    echo -e "${YELLOW}⚠ Base de datos no encontrada${NC}"
    echo "La base de datos se creará automáticamente al iniciar"
fi

# Verificar si hay páginas indexadas
if [ -f "database/search_engine.db" ]; then
    PAGES=$(python3 << EOF
import sqlite3
try:
    conn = sqlite3.connect('database/search_engine.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM pages")
    count = cursor.fetchone()[0]
    conn.close()
    print(count)
except:
    print(0)
EOF
)
    
    if [ "$PAGES" -eq "0" ]; then
        echo -e "${YELLOW}⚠ No hay páginas indexadas${NC}"
        echo ""
        echo "Para indexar páginas:"
        echo "  1. python quick_import_cc.py  (importar URLs)"
        echo "  2. python run_crawler.py     (rastrear páginas)"
        echo "  3. python run_indexer.py     (indexar contenido)"
        echo ""
    else
        echo -e "${GREEN}✓ ${PAGES} páginas en la base de datos${NC}"
    fi
fi

echo ""
echo -e "${GREEN}Iniciando servidor...${NC}"
echo ""

# Iniciar servidor
python3 widex_server.py
