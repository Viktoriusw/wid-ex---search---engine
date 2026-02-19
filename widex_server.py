#!/usr/bin/env python3
"""
Servidor Flask para Widex Search Engine
Proporciona interfaz web y API REST
"""

import os
import sys
import sqlite3
import yaml
import logging
from flask import Flask, render_template_string, jsonify, request, send_from_directory
from flask_cors import CORS

# Agregar directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importar módulos del motor de búsqueda
try:
    from indexer import Tokenizer, Indexer
    from search import SearchEngine, Ranker
except ImportError as e:
    print(f"Error importando módulos: {e}")
    print("Asegúrate de haber ejecutado: ./install.sh")
    sys.exit(1)

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Cargar configuración
config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
if not os.path.exists(config_path):
    print(f"ERROR: No se encuentra config.yaml en {config_path}")
    sys.exit(1)

with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Inicializar base de datos
db_path = os.path.join(os.path.dirname(__file__), config['database']['path'])
os.makedirs(os.path.dirname(db_path), exist_ok=True)

# Crear tablas si no existen
schema_path = os.path.join(os.path.dirname(__file__), 'database', 'schema.sql')
if os.path.exists(schema_path):
    with open(schema_path, 'r') as f:
        schema = f.read()
        conn = sqlite3.connect(db_path)
        conn.executescript(schema)
        conn.close()

# Inicializar componentes del motor de búsqueda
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

# Crear aplicación Flask
app = Flask(__name__, 
            static_folder=os.path.join(os.path.dirname(__file__), 'web', 'static'),
            template_folder=os.path.join(os.path.dirname(__file__), 'web'))
CORS(app)

# Cargar HTML del index
def load_index_html():
    """Carga el HTML del index"""
    index_path = os.path.join(os.path.dirname(__file__), 'web', 'index.html')
    if os.path.exists(index_path):
        with open(index_path, 'r', encoding='utf-8') as f:
            return f.read()
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Widex - Error</title></head>
    <body>
        <h1>Error: index.html no encontrado</h1>
        <p>Por favor ejecuta: ./install.sh</p>
    </body>
    </html>
    """

# Rutas
@app.route('/')
def index():
    """Página principal"""
    html_content = load_index_html()
    return render_template_string(html_content)

@app.route('/api/search')
def search():
    """Endpoint de búsqueda"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify({
            'error': 'Parámetro "q" requerido'
        }), 400
    
    try:
        results = search_engine.search(query)
        
        formatted_results = [
            {
                'url': r['url'],
                'title': r['title'] or 'Sin título',
                'snippet': r['snippet'],
                'score': round(r['final_score'], 4)
            }
            for r in results
        ]
        
        return jsonify({
            'query': query,
            'total_results': len(formatted_results),
            'results': formatted_results
        })
    except Exception as e:
        logger.error(f"Error en búsqueda: {e}")
        return jsonify({
            'error': f'Error en búsqueda: {str(e)}'
        }), 500

@app.route('/api/suggest')
def suggest():
    """Endpoint de sugerencias"""
    prefix = request.args.get('prefix', '').strip()
    limit = int(request.args.get('limit', 5))
    
    if len(prefix) < 2:
        return jsonify({
            'prefix': prefix,
            'suggestions': []
        })
    
    try:
        suggestions = search_engine.suggest(prefix, limit)
        return jsonify({
            'prefix': prefix,
            'suggestions': suggestions
        })
    except Exception as e:
        logger.error(f"Error en sugerencias: {e}")
        return jsonify({
            'prefix': prefix,
            'suggestions': []
        })

@app.route('/api/stats')
def stats():
    """Endpoint de estadísticas"""
    try:
        stats_data = search_engine.get_stats()
        return jsonify(stats_data)
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {e}")
        return jsonify({
            'error': f'Error obteniendo estadísticas: {str(e)}'
        }), 500

@app.route('/api/health')
def health():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'service': 'Widex Search Engine'
    })

# Servir archivos estáticos
@app.route('/static/<path:filename>')
def static_files(filename):
    """Sirve archivos estáticos"""
    return send_from_directory(app.static_folder, filename)

# Manejo de errores
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint no encontrado'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Error interno del servidor'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '0.0.0.0')
    
    print("=" * 60)
    print("🚀 WIDEX SEARCH ENGINE - SERVIDOR FLASK")
    print("=" * 60)
    print(f"\n🌐 Servidor iniciado en: http://{host}:{port}")
    print(f"📊 Base de datos: {db_path}")
    print(f"\n💡 Presiona CTRL+C para detener el servidor\n")
    
    try:
        app.run(
            host=host,
            port=port,
            debug=False,
            threaded=True
        )
    except KeyboardInterrupt:
        print("\n\n🛑 Servidor detenido")
        sys.exit(0)
