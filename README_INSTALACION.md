# 🚀 Guía de Instalación y Uso - Widex Search Engine

## Instalación Automatizada

### Opción 1: Instalación Completa (Recomendada)

```bash
# Dar permisos de ejecución
chmod +x install.sh
chmod +x start_server.sh

# Ejecutar instalación
./install.sh
```

El script de instalación:
- ✅ Verifica Python 3.8+
- ✅ Crea entorno virtual
- ✅ Instala todas las dependencias
- ✅ Descarga recursos de NLTK
- ✅ Crea directorios necesarios
- ✅ Inicializa base de datos
- ✅ Configura permisos

### Opción 2: Instalación Manual

```bash
# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Descargar recursos NLTK
python3 -c "import nltk; nltk.download('stopwords'); nltk.download('punkt')"
```

## Iniciar el Servidor

### Servidor Flask (Recomendado para producción)

```bash
# Método 1: Script automatizado
./start_server.sh

# Método 2: Manual
source venv/bin/activate
python3 widex_server.py
```

El servidor estará disponible en: **http://localhost:5000**

### Servidor FastAPI (Para desarrollo/API)

```bash
source venv/bin/activate
python3 api/main.py
```

El servidor estará disponible en: **http://localhost:8000**

## Uso Completo del Sistema

### 1. Importar URLs (Opcional)

```bash
# Opción A: Importar desde Common Crawl (pequeño)
python3 quick_import_cc.py

# Opción B: Importar millones de URLs (masivo)
python3 mass_url_importer.py
```

### 2. Rastrear Páginas

```bash
python3 run_crawler.py
```

Esto rastreará las URLs y guardará las páginas en la base de datos.

### 3. Indexar Contenido

```bash
python3 run_indexer.py
```

Esto creará el índice invertido con TF-IDF.

### 4. Iniciar Servidor Web

```bash
./start_server.sh
```

## Acceso al Sitio Web

Una vez iniciado el servidor:

- **Interfaz Web**: http://localhost:5000
- **API REST**: http://localhost:5000/api/search?q=consulta
- **Estadísticas**: http://localhost:5000/api/stats
- **Health Check**: http://localhost:5000/api/health

## Configuración

Edita `config.yaml` para personalizar:

```yaml
crawler:
  delay_seconds: 1.0
  max_depth: 3
  max_pages_per_domain: 100

search:
  max_results: 10

api:
  host: "0.0.0.0"
  port: 5000  # Para Flask
```

## Solución de Problemas

### Error: "No module named 'flask'"

```bash
source venv/bin/activate
pip install flask flask-cors
```

### Error: "Permission denied"

```bash
chmod +x install.sh
chmod +x start_server.sh
chmod +x widex_server.py
```

### Error: "Base de datos no encontrada"

La base de datos se crea automáticamente. Si persiste:

```bash
mkdir -p database
python3 run_crawler.py  # Esto creará la BD
```

### El servidor no inicia

1. Verifica que el puerto 5000 esté libre:
   ```bash
   lsof -i :5000
   ```

2. Cambia el puerto en `widex_server.py`:
   ```python
   port = 8080  # Cambiar aquí
   ```

## Estructura de Archivos

```
search_engine/
├── install.sh              # Script de instalación
├── start_server.sh         # Script de inicio
├── widex_server.py         # Servidor Flask
├── api/main.py             # Servidor FastAPI (alternativo)
├── run_crawler.py          # Crawler
├── run_indexer.py          # Indexador
├── quick_import_cc.py      # Importador pequeño
├── mass_url_importer.py    # Importador masivo
├── web/                    # Frontend
│   ├── index.html
│   └── static/
├── database/               # Base de datos SQLite
└── config.yaml             # Configuración
```

## Comandos Rápidos

```bash
# Instalación completa
./install.sh

# Iniciar servidor
./start_server.sh

# Importar URLs masivas
python3 mass_url_importer.py

# Rastrear e indexar
python3 run_crawler.py
python3 run_indexer.py
```

## Notas

- El servidor Flask escucha en `0.0.0.0:5000` por defecto
- Para acceso externo, asegúrate de abrir el puerto en el firewall
- El entorno virtual se activa automáticamente con `start_server.sh`
- Los logs se muestran en la consola

## Próximos Pasos

1. ✅ Instalar: `./install.sh`
2. ✅ Importar URLs: `python3 mass_url_importer.py`
3. ✅ Rastrear: `python3 run_crawler.py`
4. ✅ Indexar: `python3 run_indexer.py`
5. ✅ Iniciar: `./start_server.sh`
6. ✅ Usar: Abre http://localhost:5000

---

**¡Listo para usar Widex Search Engine!** 🚀
