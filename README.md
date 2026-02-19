# Motor de Búsqueda Web en Python

Motor de búsqueda experimental desarrollado en Python 3, inspirado en Google, que implementa crawling web, indexación con TF-IDF y una API REST para realizar búsquedas.

## 🎯 Características

- **Crawler Web**: Respeta robots.txt, rate limiting configurable y control de profundidad
- **Indexación avanzada**: Índice invertido con TF-IDF, stemming y eliminación de stopwords
- **Motor de búsqueda**: Ranking multi-factor combinando TF-IDF, coincidencias en título y popularidad
- **API REST**: Implementada con FastAPI, documentación automática con Swagger
- **Arquitectura modular**: Código limpio, extensible y bien documentado

## 📁 Estructura del Proyecto

```
search_engine/
│
├── crawler/                    # Módulo de rastreo web
│   ├── __init__.py
│   ├── crawler.py             # Crawler principal
│   └── robots.py              # Manejo de robots.txt
│
├── indexer/                    # Módulo de indexación
│   ├── __init__.py
│   ├── indexer.py             # Indexador con TF-IDF
│   └── tokenizer.py           # Tokenización y NLP
│
├── search/                     # Módulo de búsqueda
│   ├── __init__.py
│   ├── search_engine.py       # Motor de búsqueda
│   └── ranking.py             # Sistema de ranking
│
├── api/                        # API REST
│   ├── __init__.py
│   └── main.py                # Endpoints FastAPI
│
├── database/                   # Base de datos
│   ├── schema.sql             # Esquema SQL
│   └── search_engine.db       # SQLite DB (generada)
│
├── config.yaml                 # Configuración
├── requirements.txt            # Dependencias
├── run_crawler.py             # Script para crawler
├── run_indexer.py             # Script para indexador
└── README.md                  # Este archivo
```

## 🔧 Instalación

### Requisitos Previos

- Python 3.8 o superior
- pip (gestor de paquetes de Python)

### Pasos de Instalación

1. **Clonar o descargar el proyecto**

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Descargar recursos de NLTK** (se hace automáticamente al ejecutar, pero puedes hacerlo manualmente):
   ```python
   import nltk
   nltk.download('stopwords')
   nltk.download('punkt')
   ```

## 🚀 Uso

### Paso 1: Ejecutar el Crawler

El crawler rastrea sitios web y almacena las páginas en la base de datos.

```bash
python run_crawler.py
```

**Nota**: Edita `run_crawler.py` para especificar tus URLs semilla:

```python
seed_urls = [
    'https://example.com',
    'https://tu-sitio.com',
]
```

**Configuración del Crawler** (en `config.yaml`):
- `user_agent`: Identifica tu crawler
- `delay_seconds`: Tiempo entre peticiones (respeta el sitio)
- `max_depth`: Profundidad máxima de rastreo
- `max_pages_per_domain`: Límite de páginas por dominio
- `respect_robots_txt`: Respetar robots.txt (siempre true)

### Paso 2: Ejecutar el Indexador

El indexador procesa las páginas y construye el índice invertido con TF-IDF.

```bash
python run_indexer.py
```

Esto:
- Tokeniza todo el contenido
- Construye el índice invertido
- Calcula TF-IDF para cada término
- Cuenta enlaces entrantes

### Paso 3: Iniciar la API

```bash
python api/main.py
```

O usando uvicorn directamente:
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

La API estará disponible en: `http://localhost:8000`

### Paso 4: Realizar Búsquedas

#### Opción 1: Usar el navegador

Accede a la documentación interactiva:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

#### Opción 2: Usar curl

```bash
# Búsqueda básica
curl "http://localhost:8000/search?q=python"

# Sugerencias de autocompletado
curl "http://localhost:8000/suggest?prefix=prog"

# Estadísticas
curl "http://localhost:8000/stats"
```

#### Opción 3: Usar Python

```python
import requests

# Realizar búsqueda
response = requests.get('http://localhost:8000/search', params={'q': 'python'})
results = response.json()

for result in results['results']:
    print(f"{result['title']}")
    print(f"URL: {result['url']}")
    print(f"Score: {result['score']}")
    print(f"Snippet: {result['snippet']}\n")
```

## 📡 Endpoints de la API

### GET /search
Realiza una búsqueda.

**Parámetros**:
- `q` (string, requerido): Consulta de búsqueda

**Respuesta**:
```json
{
  "query": "python",
  "total_results": 10,
  "results": [
    {
      "url": "https://example.com/page",
      "title": "Título de la página",
      "snippet": "Fragmento relevante del contenido...",
      "score": 0.85
    }
  ]
}
```

### GET /suggest
Obtiene sugerencias de búsqueda.

**Parámetros**:
- `prefix` (string, requerido): Prefijo para autocompletado
- `limit` (int, opcional): Número de sugerencias (default: 5)

### GET /stats
Obtiene estadísticas del motor de búsqueda.

**Respuesta**:
```json
{
  "total_pages": 1234,
  "total_terms": 5678,
  "total_domains": 10,
  "last_update": "2025-01-17 12:00:00"
}
```

### POST /crawl
Inicia el crawling desde URLs semilla.

**Body**:
```json
{
  "seed_urls": ["https://example.com"]
}
```

### POST /index
Reconstruye el índice completo.

## ⚙️ Configuración

Edita `config.yaml` para personalizar el comportamiento:

```yaml
crawler:
  user_agent: "PythonSearchBot/1.0"
  delay_seconds: 1.0
  max_depth: 3
  max_pages_per_domain: 100
  respect_robots_txt: true

indexer:
  language: "spanish"  # o "english"
  min_token_length: 3
  snippet_length: 200

search:
  max_results: 10
  weights:
    tfidf: 0.5
    title_match: 0.3
    inbound_links: 0.2
```

## 🧩 Módulos Principales

### 1. Crawler (`crawler/`)

**crawler.py**: Implementa el rastreo web
- Respeta robots.txt
- Rate limiting por dominio
- Control de profundidad
- Extracción de contenido y enlaces
- Normalización de URLs
- Manejo de errores HTTP

**robots.py**: Maneja archivos robots.txt
- Cachea parsers por dominio
- Verifica permisos de crawling
- Lee crawl-delay

### 2. Indexer (`indexer/`)

**tokenizer.py**: Procesamiento de texto
- Normalización (minúsculas, sin acentos)
- Tokenización con regex
- Eliminación de stopwords (NLTK)
- Stemming con SnowballStemmer
- Extracción de snippets

**indexer.py**: Construcción del índice
- Índice invertido (término → documentos)
- Cálculo de TF (Term Frequency)
- Cálculo de DF (Document Frequency)
- Cálculo de TF-IDF
- Actualización de enlaces entrantes

### 3. Search (`search/`)

**search_engine.py**: Motor de búsqueda
- Procesamiento de consultas
- Recuperación de documentos
- Generación de snippets
- Sugerencias de autocompletado

**ranking.py**: Sistema de ranking
- Combina múltiples señales:
  - TF-IDF: Relevancia del término
  - Title Match: Coincidencias en título
  - Inbound Links: Popularidad
- Pesos configurables
- Normalización de scores

### 4. API (`api/`)

**main.py**: API REST con FastAPI
- Endpoints RESTful
- Documentación automática
- Validación con Pydantic
- Manejo de errores
- CORS habilitado

## 📊 Base de Datos

**Tablas principales**:

- `pages`: Páginas rastreadas
- `terms`: Vocabulario del índice
- `inverted_index`: Relación término-documento con TF-IDF
- `links`: Enlaces entre páginas
- `crawl_queue`: Cola de URLs pendientes

## 🎓 Algoritmos Implementados

### TF-IDF (Term Frequency - Inverse Document Frequency)

```
TF-IDF = TF × IDF

TF = frecuencia_término / max_frecuencia_documento
IDF = log(total_documentos / documentos_con_término)
```

### Ranking Multi-Factor

```
Score = w1 × TF-IDF + w2 × Title_Match + w3 × Popularity

donde:
- Title_Match = términos_en_título / términos_consulta
- Popularity = log(enlaces_entrantes + 1) / 10
```

## ⚠️ Consideraciones Éticas y Legales

1. **Respeta robots.txt**: El crawler siempre verifica robots.txt
2. **Rate limiting**: No sobrecargues servidores ajenos
3. **Uso personal/educativo**: Este es un proyecto experimental
4. **No rastrear datos sensibles**: Respeta la privacidad
5. **Terms of Service**: Verifica los TOS de sitios antes de rastrear

## 🔍 Ejemplos de Uso

### Ejemplo 1: Búsqueda Básica

```python
import requests

response = requests.get(
    'http://localhost:8000/search',
    params={'q': 'inteligencia artificial'}
)

data = response.json()
print(f"Encontrados {data['total_results']} resultados")

for i, result in enumerate(data['results'], 1):
    print(f"\n{i}. {result['title']}")
    print(f"   URL: {result['url']}")
    print(f"   Score: {result['score']:.3f}")
    print(f"   {result['snippet'][:100]}...")
```

### Ejemplo 2: Crawler Programático

```python
from crawler import WebCrawler
import yaml

with open('config.yaml') as f:
    config = yaml.safe_load(f)

crawler = WebCrawler(
    config=config['crawler'],
    db_path='database/search_engine.db'
)

crawler.crawl(['https://example.com'])
```

### Ejemplo 3: Búsqueda Programática

```python
from search import SearchEngine, Ranker
from indexer import Tokenizer

tokenizer = Tokenizer(language='spanish')
ranker = Ranker(weights={'tfidf': 0.5, 'title_match': 0.3, 'inbound_links': 0.2})

engine = SearchEngine(
    db_path='database/search_engine.db',
    tokenizer=tokenizer,
    ranker=ranker
)

results = engine.search('python programming')

for result in results:
    print(f"{result['title']}: {result['final_score']:.3f}")
```

## 🐛 Troubleshooting

### Error: "ModuleNotFoundError: No module named 'nltk'"
```bash
pip install nltk
```

### Error: "No such file or directory: 'database/search_engine.db'"
Ejecuta primero el crawler para crear la base de datos.

### El crawler no rastrea páginas
- Verifica que las URLs sean accesibles
- Revisa robots.txt del sitio objetivo
- Aumenta el delay_seconds si recibes errores 429

### La búsqueda no retorna resultados
- Asegúrate de haber ejecutado el indexador
- Verifica que hay contenido en la base de datos:
  ```bash
  sqlite3 database/search_engine.db "SELECT COUNT(*) FROM pages;"
  ```

## 🚀 Mejoras Futuras

- [ ] Búsqueda distribuida
- [ ] Caché de resultados
- [ ] Búsqueda por frases exactas
- [ ] Filtros por fecha/dominio
- [ ] Interfaz web
- [ ] Soporte para imágenes
- [ ] PageRank completo
- [ ] Búsqueda semántica con embeddings

## 📝 Licencia

Este proyecto es de código abierto con fines educativos.

## 👨‍💻 Autor

Desarrollado como proyecto educativo de ingeniería de software.

## 🙏 Agradecimientos

- **NLTK**: Natural Language Toolkit
- **Beautiful Soup**: Web scraping
- **FastAPI**: Framework web moderno
- **SQLite**: Base de datos embebida

---

**¡Feliz búsqueda! 🔍**
