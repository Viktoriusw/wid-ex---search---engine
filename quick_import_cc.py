#!/usr/bin/env python3
"""
Common Crawl - Importador Simplificado
Usa la CDX API para obtener URLs de dominios específicos
"""

import requests
import json
from typing import List
import sqlite3
import logging
import os
import yaml

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SimpleCrawlImporter:
    """Importador que usa CDX API de Common Crawl"""
    
    CDX_API = "https://index.commoncrawl.org/CC-MAIN-2024-10-index"
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def search_urls(self, url_pattern: str, limit: int = 1000) -> List[str]:
        """Busca URLs en Common Crawl"""
        try:
            logger.info(f"Buscando: {url_pattern}")
            
            params = {
                'url': url_pattern,
                'output': 'json',
                'limit': limit,
                'filter': 'statuscode:200'
            }
            
            response = requests.get(self.CDX_API, params=params, timeout=30)
            
            if response.status_code != 200:
                return []
            
            urls = []
            for line in response.text.strip().split('\n'):
                if line:
                    try:
                        record = json.loads(line)
                        url = record.get('url', '')
                        if url and url not in urls:
                            urls.append(url)
                    except:
                        continue
            
            logger.info(f"Encontradas {len(urls)} URLs")
            return urls
            
        except Exception as e:
            logger.error(f"Error: {e}")
            return []
    
    def save_urls(self, urls: List[str]) -> int:
        """Guarda URLs en crawl_queue"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            saved = 0
            for url in urls:
                try:
                    cursor.execute("""
                        INSERT OR IGNORE INTO crawl_queue (url, depth, priority)
                        VALUES (?, ?, ?)
                    """, (url, 0, 10))
                    
                    if cursor.rowcount > 0:
                        saved += 1
                except:
                    continue
            
            conn.commit()
            conn.close()
            
            logger.info(f"Guardadas {saved} URLs")
            return saved
            
        except Exception as e:
            logger.error(f"Error: {e}")
            return 0

def main():
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    db_path = os.path.join(os.path.dirname(__file__), config['database']['path'])
    importer = SimpleCrawlImporter(db_path)
    
    # Dominios deportivos/zapatillas
    domains = {
        'nike.com': 100,
        'adidas.com': 100,
        'puma.com': 50,
        'reebok.com': 50,
        'asics.com': 50,
    }
    
    print("=" * 70)
    print("COMMON CRAWL - IMPORTADOR")
    print("=" * 70)
    
    total_saved = 0
    
    for domain, limit in domains.items():
        print(f"\n📦 {domain}...")
        pattern = f"*.{domain}/*"
        urls = importer.search_urls(pattern, limit=limit)
        saved = importer.save_urls(urls)
        total_saved += saved
        print(f"   ✓ {saved} URLs guardadas")
    
    print(f"\n✅ Total: {total_saved} URLs")
    print("\nEjecutar ahora:")
    print("1. python run_crawler.py")
    print("2. python run_indexer.py")

if __name__ == "__main__":
    main()
