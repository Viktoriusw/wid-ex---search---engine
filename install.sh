#!/bin/bash
#
# Script de instalación automatizada para Widex Search Engine
# Instala dependencias y configura el entorno
#

set -e  # Salir si hay error

echo "=========================================="
echo "🚀 WIDEX SEARCH ENGINE - INSTALADOR"
echo "=========================================="
echo ""

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Función para imprimir mensajes
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${YELLOW}ℹ${NC} $1"
}

# Verificar Python
print_info "Verificando Python..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 no está instalado"
    echo "Por favor instala Python 3.8 o superior"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
print_success "Python $PYTHON_VERSION encontrado"

# Verificar pip
print_info "Verificando pip..."
if ! command -v pip3 &> /dev/null; then
    print_error "pip3 no está instalado"
    echo "Instalando pip..."
    python3 -m ensurepip --upgrade
fi
print_success "pip encontrado"

# Crear entorno virtual si no existe
if [ ! -d "venv" ]; then
    print_info "Creando entorno virtual..."
    python3 -m venv venv
    print_success "Entorno virtual creado"
else
    print_info "Entorno virtual ya existe"
fi

# Activar entorno virtual
print_info "Activando entorno virtual..."
source venv/bin/activate
print_success "Entorno virtual activado"

# Actualizar pip
print_info "Actualizando pip..."
pip install --upgrade pip --quiet
print_success "pip actualizado"

# Instalar dependencias
print_info "Instalando dependencias de Python..."
pip install -r requirements.txt --quiet
print_success "Dependencias instaladas"

# Instalar Flask si no está en requirements
print_info "Verificando Flask..."
if ! python3 -c "import flask" 2>/dev/null; then
    print_info "Instalando Flask..."
    pip install flask --quiet
    print_success "Flask instalado"
else
    print_success "Flask ya está instalado"
fi

# Descargar recursos de NLTK
print_info "Descargando recursos de NLTK..."
python3 << EOF
import nltk
import ssl

try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

try:
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt', quiet=True)
    print("Recursos de NLTK descargados")
except Exception as e:
    print(f"Error descargando NLTK: {e}")
EOF
print_success "Recursos de NLTK listos"

# Crear directorios necesarios
print_info "Creando directorios..."
mkdir -p database
mkdir -p web/static/css
mkdir -p web/static/js
print_success "Directorios creados"

# Crear base de datos si no existe
print_info "Inicializando base de datos..."
if [ ! -f "database/search_engine.db" ]; then
    python3 << EOF
import sqlite3
import os

db_path = 'database/search_engine.db'
schema_path = 'database/schema.sql'

if os.path.exists(schema_path):
    with open(schema_path, 'r') as f:
        schema = f.read()
    conn = sqlite3.connect(db_path)
    conn.executescript(schema)
    conn.close()
    print("Base de datos inicializada")
else:
    print("Esquema no encontrado, se creará al ejecutar el crawler")
EOF
    print_success "Base de datos inicializada"
else
    print_info "Base de datos ya existe"
fi

# Hacer scripts ejecutables
print_info "Configurando permisos de ejecución..."
chmod +x run_crawler.py
chmod +x run_indexer.py
chmod +x quick_import_cc.py
chmod +x mass_url_importer.py
chmod +x start_server.sh
chmod +x widex_server.py
print_success "Permisos configurados"

echo ""
echo "=========================================="
print_success "INSTALACIÓN COMPLETADA"
echo "=========================================="
echo ""
echo "Próximos pasos:"
echo "  1. Ejecuta: ./start_server.sh"
echo "  2. Abre tu navegador en: http://localhost:5000"
echo ""
echo "O para usar la API FastAPI:"
echo "  1. Ejecuta: python api/main.py"
echo "  2. Abre: http://localhost:8000"
echo ""
