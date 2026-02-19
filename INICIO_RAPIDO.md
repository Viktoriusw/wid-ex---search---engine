# 🚀 GUÍA DE INICIO RÁPIDO

## Instalación en 3 pasos

### 1️⃣ Instalar dependencias

```bash
cd search_engine
pip install -r requirements.txt
```

### 2️⃣ Configurar URLs a rastrear

Edita `run_crawler.py` y agrega tus URLs:

```python
seed_urls = [
    'https://example.com',
    'https://tu-sitio-de-prueba.com',
]
```

### 3️⃣ Ejecutar en secuencia

```bash
# Paso 1: Rastrear sitios web
python run_crawler.py

# Paso 2: Construir índice
python run_indexer.py

# Paso 3: Iniciar API
python api/main.py
```

## Probar la búsqueda

### Opción A: Navegador

Abre en tu navegador:
```
http://localhost:8000/docs
```

Usa la interfaz interactiva de Swagger para probar las búsquedas.

### Opción B: curl

```bash
curl "http://localhost:8000/search?q=python"
```

### Opción C: Python

```python
import requests

response = requests.get('http://localhost:8000/search', params={'q': 'python'})
print(response.json())
```

## Endpoints disponibles

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/search?q=query` | GET | Buscar páginas |
| `/suggest?prefix=py` | GET | Autocompletado |
| `/stats` | GET | Estadísticas |
| `/crawl` | POST | Iniciar crawling |
| `/index` | POST | Reconstruir índice |

## Configuración básica

Edita `config.yaml`:

```yaml
crawler:
  delay_seconds: 1.0      # Tiempo entre peticiones
  max_depth: 3            # Profundidad máxima
  
search:
  max_results: 10         # Resultados por búsqueda
```

## Solución de problemas comunes

### Error: "No module named 'nltk'"
```bash
pip install nltk
```

### Error: "No results found"
1. Verifica que ejecutaste el crawler
2. Verifica que ejecutaste el indexador
3. Comprueba que hay datos:
   ```bash
   sqlite3 database/search_engine.db "SELECT COUNT(*) FROM pages;"
   ```

### El crawler no rastrea
- Verifica que las URLs sean accesibles
- Revisa el archivo robots.txt del sitio
- Aumenta `delay_seconds` si recibes errores 429

## Estructura de archivos

```
search_engine/
├── crawler/           # Rastreo web
├── indexer/           # Indexación
├── search/            # Búsqueda
├── api/               # API REST
├── database/          # SQLite
├── config.yaml        # Configuración
├── run_crawler.py     # ⚡ Ejecutar crawler
├── run_indexer.py     # ⚡ Ejecutar indexador
└── README.md          # Documentación completa
```

## Documentación completa

- **README.md**: Documentación completa del proyecto
- **EXPLICACION_TECNICA.md**: Explicación detallada de algoritmos y arquitectura

## Próximos pasos

1. ✅ Rastrear sitios de prueba
2. ✅ Construir el índice
3. ✅ Probar búsquedas
4. 🎯 Experimentar con la configuración
5. 🎯 Agregar más sitios
6. 🎯 Personalizar el ranking

---

**¿Preguntas?** Lee `README.md` y `EXPLICACION_TECNICA.md` para más detalles.

**¡Feliz búsqueda! 🔍**
