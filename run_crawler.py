#!/usr/bin/env python3
"""
Script de ejemplo para ejecutar el crawler
"""

import sys
import os
import yaml
import sqlite3
import logging

# Agregar el directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler import WebCrawler

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    # Cargar configuración
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Ruta a la base de datos
    db_path = os.path.join(
        os.path.dirname(__file__), 
        config['database']['path']
    )
    
    # Asegurar que existe el directorio
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Crear tablas si no existen
    schema_path = os.path.join(os.path.dirname(__file__), 'database', 'schema.sql')
    with open(schema_path, 'r') as f:
        schema = f.read()
        conn = sqlite3.connect(db_path)
        conn.executescript(schema)
        conn.close()
    
    # Opción 1: URLs manuales
    manual_seeds = [
        'https://es.wikipedia.org/wiki/Calzado',
    ]
    
    # Opción 2: Cargar desde cola de Common Crawl / Tranco
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Contar total de URLs en cola
    cursor.execute("SELECT COUNT(*) FROM crawl_queue")
    total_in_queue = cursor.fetchone()[0]
    
    # Cargar URLs (ajustar límite según necesidad)
    # Para millones de URLs, procesar en lotes es mejor
    batch_size = min(10000, total_in_queue) if total_in_queue > 0 else 0
    
    if batch_size > 0:
        cursor.execute("""
            SELECT url FROM crawl_queue 
            ORDER BY priority DESC, added_at ASC 
            LIMIT ?
        """, (batch_size,))
        queue_urls = [row[0] for row in cursor.fetchall()]
    else:
        queue_urls = []
    
    conn.close()
    
    # Usar cola si existe, si no usar manual
    seed_urls = queue_urls if queue_urls else manual_seeds
    
    print("=" * 60)
    print("SEARCH ENGINE CRAWLER")
    print("=" * 60)
    print(f"\nBase de datos: {db_path}")
    
    if queue_urls:
        print(f"🔥 Usando {len(queue_urls):,} URLs de la cola (de {total_in_queue:,} total)")
        print(f"   💡 Procesando en lotes. Ejecuta múltiples veces para procesar todas.")
    else:
        print(f"📝 Usando {len(seed_urls)} URLs manuales")
        if total_in_queue > 0:
            print(f"   ⚠️  Hay {total_in_queue:,} URLs en cola pero no se cargaron")
    
    print(f"URLs a rastrear: {len(seed_urls):,}")
    print(f"Profundidad máxima: {config['crawler']['max_depth']}")
    print(f"Delay: {config['crawler']['delay_seconds']}s")
    print("\nIniciando crawling...\n")
    
    # Crear crawler
    crawler = WebCrawler(config=config['crawler'], db_path=db_path)
    
    # Ejecutar crawling
    crawler.crawl(seed_urls)
    
    print("\n" + "=" * 60)
    print("CRAWLING COMPLETADO")
    print("=" * 60)
    print(f"Páginas rastreadas: {len(crawler.visited_urls)}")
    print(f"Dominios visitados: {len(crawler.domain_counts)}")
    print("\nAhora puedes ejecutar el indexador con: python run_indexer.py")

if __name__ == "__main__":
    main()
