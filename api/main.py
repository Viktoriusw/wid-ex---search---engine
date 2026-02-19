"""
API REST para el motor de búsqueda
Implementado con FastAPI
"""

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import yaml
import sqlite3
import logging
import sys
import os

# Agregar el directorio padre al path para imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indexer import Tokenizer, Indexer
from search import SearchEngine, Ranker
from crawler import WebCrawler

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Obtener directorio base del proyecto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(BASE_DIR, 'web')

# Cargar configuración
config_path = os.path.join(BASE_DIR, 'config.yaml')
if not os.path.exists(config_path):
    raise FileNotFoundError(f"Archivo de configuración no encontrado: {config_path}")

with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Inicializar base de datos
db_path = os.path.join(BASE_DIR, config['database']['path'])

# Asegurar que el directorio de la base de datos existe
os.makedirs(os.path.dirname(db_path), exist_ok=True)

# Crear tablas si no existen
schema_path = os.path.join(BASE_DIR, 'database', 'schema.sql')
if not os.path.exists(schema_path):
    raise FileNotFoundError(f"Archivo de esquema no encontrado: {schema_path}")

with open(schema_path, 'r') as f:
    schema = f.read()
    conn = sqlite3.connect(db_path)
    conn.executescript(schema)
    conn.close()

# Inicializar componentes
tokenizer = Tokenizer(
    language=config['indexer']['language'],
    min_token_length=config['indexer']['min_token_length']
)

ranker = Ranker(weights=config['search']['weights'])

search_engine = SearchEngine(
    db_path=db_path,
    tokenizer=tokenizer,
    ranker=ranker,
    max_results=config['search']['max_results'],
    snippet_length=config['indexer']['snippet_length']
)

indexer = Indexer(db_path=db_path, tokenizer=tokenizer)

crawler = WebCrawler(config=config['crawler'], db_path=db_path)

# Crear aplicación FastAPI
app = FastAPI(
    title="Search Engine API",
    description="API REST para motor de búsqueda web experimental",
    version="1.0.0",
    docs_url="/docs" if config['api']['docs_enabled'] else None,
    redoc_url="/redoc" if config['api']['docs_enabled'] else None
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servir archivos estáticos
static_dir = os.path.join(WEB_DIR, 'static')
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


# Modelos Pydantic
class SearchResult(BaseModel):
    """Modelo de respuesta para un resultado de búsqueda"""
    url: str = Field(..., description="URL del resultado")
    title: str = Field(..., description="Título de la página")
    snippet: str = Field(..., description="Fragmento relevante del contenido")
    score: float = Field(..., description="Score de relevancia")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/page",
                "title": "Ejemplo de Página",
                "snippet": "Este es un fragmento de ejemplo...",
                "score": 0.85
            }
        }


class SearchResponse(BaseModel):
    """Modelo de respuesta para búsqueda"""
    query: str = Field(..., description="Consulta realizada")
    total_results: int = Field(..., description="Número total de resultados")
    results: List[SearchResult] = Field(..., description="Lista de resultados")


class CrawlRequest(BaseModel):
    """Modelo de petición para iniciar crawling"""
    seed_urls: List[str] = Field(..., description="URLs semilla para iniciar el rastreo")
    
    class Config:
        json_schema_extra = {
            "example": {
                "seed_urls": ["https://example.com", "https://test.com"]
            }
        }


class StatsResponse(BaseModel):
    """Modelo de respuesta para estadísticas"""
    total_pages: int
    total_terms: int
    total_domains: int
    last_update: Optional[str]


# Endpoints

@app.get("/", response_class=HTMLResponse, tags=["General"])
async def root():
    """Endpoint raíz - Sirve el sitio web Widex"""
    index_path = os.path.join(WEB_DIR, 'index.html')
    if os.path.exists(index_path):
        with open(index_path, 'r', encoding='utf-8') as f:
            content = f.read()
            return HTMLResponse(content=content)
    else:
        return HTMLResponse(content="""
        <html>
            <head><title>Widex API</title></head>
            <body>
                <h1>Search Engine API</h1>
                <p>Versión 1.0.0</p>
                <p><a href="/docs">Documentación API</a></p>
            </body>
        </html>
        """)

@app.get("/api", tags=["General"])
async def api_info():
    """Endpoint con información de la API"""
    return {
        "name": "Search Engine API",
        "version": "1.0.0",
        "endpoints": {
            "search": "/search?q=query",
            "suggestions": "/suggest?prefix=pre",
            "stats": "/stats",
            "crawl": "/crawl (POST)",
            "index": "/index (POST)",
            "docs": "/docs"
        }
    }


@app.get("/search", response_model=SearchResponse, tags=["Search"])
async def search(
    q: str = Query(..., description="Consulta de búsqueda", min_length=1)
):
    """
    Realiza una búsqueda
    
    - **q**: Consulta de búsqueda (requerido)
    
    Retorna una lista de resultados ordenados por relevancia.
    """
    try:
        logger.info(f"Search request: {q}")
        
        # Ejecutar búsqueda
        results = search_engine.search(q)
        
        # Formatear resultados
        formatted_results = [
            SearchResult(
                url=r['url'],
                title=r['title'] or 'Sin título',
                snippet=r['snippet'],
                score=round(r['final_score'], 4)
            )
            for r in results
        ]
        
        return SearchResponse(
            query=q,
            total_results=len(formatted_results),
            results=formatted_results
        )
        
    except Exception as e:
        logger.error(f"Error in search: {e}")
        raise HTTPException(status_code=500, detail=f"Error en búsqueda: {str(e)}")


@app.get("/suggest", tags=["Search"])
async def suggest(
    prefix: str = Query(..., description="Prefijo para autocompletado", min_length=2),
    limit: int = Query(5, description="Número máximo de sugerencias", ge=1, le=10)
):
    """
    Obtiene sugerencias de búsqueda basadas en un prefijo
    
    - **prefix**: Prefijo de la palabra (mínimo 2 caracteres)
    - **limit**: Número máximo de sugerencias (default: 5)
    """
    try:
        suggestions = search_engine.suggest(prefix, limit)
        return {
            "prefix": prefix,
            "suggestions": suggestions
        }
    except Exception as e:
        logger.error(f"Error in suggest: {e}")
        raise HTTPException(status_code=500, detail=f"Error en sugerencias: {str(e)}")


@app.get("/stats", response_model=StatsResponse, tags=["Statistics"])
async def stats():
    """
    Obtiene estadísticas del motor de búsqueda
    
    Retorna información sobre el número de páginas indexadas,
    términos únicos, dominios y última actualización.
    """
    try:
        stats = search_engine.get_stats()
        return StatsResponse(**stats)
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo estadísticas: {str(e)}")


@app.post("/crawl", tags=["Management"])
async def start_crawl(request: CrawlRequest):
    """
    Inicia el proceso de crawling desde URLs semilla
    
    **ADVERTENCIA**: Este proceso puede tomar mucho tiempo y recursos.
    Se recomienda ejecutar en modo asíncrono o background task en producción.
    """
    try:
        logger.info(f"Starting crawl with seeds: {request.seed_urls}")
        
        # Validar URLs
        if not request.seed_urls:
            raise HTTPException(status_code=400, detail="Se requiere al menos una URL semilla")
        
        # Validar que las URLs sean válidas
        from urllib.parse import urlparse
        valid_urls = []
        for url in request.seed_urls:
            try:
                parsed = urlparse(url)
                if not parsed.scheme or not parsed.netloc:
                    logger.warning(f"URL inválida ignorada: {url}")
                    continue
                if parsed.scheme not in ['http', 'https']:
                    logger.warning(f"Esquema no soportado ignorado: {url}")
                    continue
                valid_urls.append(url)
            except Exception as e:
                logger.warning(f"Error validando URL {url}: {e}")
                continue
        
        if not valid_urls:
            raise HTTPException(status_code=400, detail="No se proporcionaron URLs válidas")
        
        # Nota: En producción, esto debería ser una tarea en background
        crawler.crawl(valid_urls)
        
        return {
            "status": "completed",
            "message": f"Crawling completado. Páginas rastreadas: {len(crawler.visited_urls)}",
            "pages_crawled": len(crawler.visited_urls)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in crawl: {e}")
        raise HTTPException(status_code=500, detail=f"Error en crawling: {str(e)}")


@app.post("/index", tags=["Management"])
async def rebuild_index():
    """
    Reconstruye el índice completo
    
    Indexa todas las páginas en la base de datos y recalcula TF-IDF.
    
    **ADVERTENCIA**: Este proceso puede tomar tiempo según el número de páginas.
    """
    try:
        logger.info("Starting index rebuild")
        
        indexer.index_all_pages()
        
        stats = indexer.get_index_stats()
        
        return {
            "status": "completed",
            "message": "Índice reconstruido exitosamente",
            "stats": stats
        }
        
    except Exception as e:
        logger.error(f"Error rebuilding index: {e}")
        raise HTTPException(status_code=500, detail=f"Error reconstruyendo índice: {str(e)}")


@app.get("/health", tags=["General"])
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}


# Manejo de errores
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Endpoint no encontrado"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor"}
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host=config['api']['host'],
        port=config['api']['port'],
        log_level="info"
    )
