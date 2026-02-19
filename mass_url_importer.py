#!/usr/bin/env python3
"""
IMPORTADOR MASIVO - Descarga MILLONES de URLs
Fuentes: Common Crawl, Tranco, URL datasets públicos
"""

import requests
import gzip
import sqlite3
import logging
import os
import yaml
import zipfile
from typing import List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

class MassURLImporter:
    """Importa millones de URLs de datasets públicos"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def import_tranco_list(self, top_n: int = 1000000) -> int:
        """
        Descarga top N sitios más populares de internet
        Tranco = Lista de 1 MILLÓN de dominios más visitados
        """
        logger.info(f"Descargando top {top_n:,} sitios de Tranco...")
        
        url = "https://tranco-list.eu/top-1m.csv.zip"
        
        try:
            # Descargar
            logger.info("Descargando archivo Tranco...")
            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()
            
            # Guardar temporalmente
            zip_path = '/tmp/tranco.zip'
            with open(zip_path, 'wb') as f:
                total_size = 0
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    total_size += len(chunk)
                    if total_size % (1024 * 1024) == 0:  # Cada MB
                        logger.info(f"Descargados {total_size / (1024*1024):.1f} MB...")
            
            logger.info("Extrayendo dominios...")
            
            # Extraer y leer
            urls_to_save = []
            
            with zipfile.ZipFile(zip_path, 'r') as z:
                csv_file = z.namelist()[0]
                with z.open(csv_file) as f:
                    for i, line in enumerate(f):
                        if i >= top_n:
                            break
                        
                        if (i + 1) % 10000 == 0:
                            logger.info(f"Procesados {i+1:,} dominios...")
                        
                        parts = line.decode('utf-8').strip().split(',')
                        if len(parts) == 2:
                            domain = parts[1].strip()
                            if domain:
                                # Agregar variaciones
                                urls_to_save.append(f"https://{domain}")
                                urls_to_save.append(f"https://www.{domain}")
            
            # Limpiar archivo temporal
            if os.path.exists(zip_path):
                os.remove(zip_path)
            
            logger.info(f"Generadas {len(urls_to_save):,} URLs")
            
            # Guardar en BD
            return self._save_urls_batch(urls_to_save)
            
        except Exception as e:
            logger.error(f"Error: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def import_common_crawl_index(self, limit: int = 100000) -> int:
        """
        Descarga URLs del índice completo de Common Crawl
        Puede descargar cientos de miles de URLs
        """
        logger.info(f"Descargando {limit:,} URLs de Common Crawl...")
        
        # URL del índice WARC completo
        index_url = "https://data.commoncrawl.org/crawl-data/CC-MAIN-2024-10/cc-index.paths.gz"
        
        try:
            logger.info("Descargando lista de índices...")
            response = requests.get(index_url, stream=True, timeout=60)
            response.raise_for_status()
            
            # Leer paths de índices
            content = gzip.decompress(response.content).decode('utf-8')
            index_paths = content.strip().split('\n')
            
            logger.info(f"Encontrados {len(index_paths)} archivos de índice")
            
            urls_collected = []
            
            # Procesar primeros archivos
            max_files = min(10, len(index_paths))
            for i, path in enumerate(index_paths[:max_files]):
                logger.info(f"Procesando archivo {i+1}/{max_files}...")
                
                cdx_url = f"https://data.commoncrawl.org/{path.strip()}"
                
                try:
                    resp = requests.get(cdx_url, stream=True, timeout=30)
                    resp.raise_for_status()
                    
                    line_count = 0
                    for line in resp.iter_lines():
                        if len(urls_collected) >= limit:
                            break
                        
                        line_count += 1
                        if line_count % 10000 == 0:
                            logger.info(f"  Procesadas {line_count:,} líneas, {len(urls_collected):,} URLs...")
                        
                        if line:
                            try:
                                parts = line.decode('utf-8').split()
                                if len(parts) > 2:
                                    url = parts[2]
                                    if url.startswith('http'):
                                        urls_collected.append(url)
                            except:
                                continue
                    
                    if len(urls_collected) >= limit:
                        break
                        
                except Exception as e:
                    logger.warning(f"Error procesando archivo {i+1}: {e}")
                    continue
            
            logger.info(f"Recolectadas {len(urls_collected):,} URLs")
            return self._save_urls_batch(urls_collected)
            
        except Exception as e:
            logger.error(f"Error: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def import_url_dataset(self, dataset_url: str) -> int:
        """
        Importa desde dataset de URLs públicas
        Ejemplo: archivos .txt con millones de URLs
        """
        logger.info(f"Descargando dataset desde {dataset_url}...")
        
        try:
            response = requests.get(dataset_url, stream=True, timeout=60)
            response.raise_for_status()
            
            urls = []
            line_count = 0
            for line in response.iter_lines():
                line_count += 1
                if line_count % 10000 == 0:
                    logger.info(f"Procesadas {line_count:,} líneas...")
                
                if line:
                    url = line.decode('utf-8').strip()
                    if url.startswith('http'):
                        urls.append(url)
            
            logger.info(f"Encontradas {len(urls):,} URLs")
            return self._save_urls_batch(urls)
            
        except Exception as e:
            logger.error(f"Error: {e}")
            import traceback
            traceback.print_exc()
            return 0
    
    def generate_url_variations(self, domains: List[str]) -> List[str]:
        """
        Genera variaciones de URLs para un dominio
        Ejemplos: homepage, /search, /products, etc.
        """
        urls = []
        paths = ['', 'about', 'products', 'services', 'contact', 'blog', 'shop']
        
        for domain in domains:
            for path in paths:
                urls.append(f"https://{domain}/{path}")
                urls.append(f"https://www.{domain}/{path}")
        
        return urls
    
    def _save_urls_batch(self, urls: List[str], batch_size: int = 10000) -> int:
        """Guarda URLs en lotes para ser más rápido"""
        try:
            # Asegurar que existe la base de datos y tablas
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Crear tabla si no existe
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS crawl_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    depth INTEGER DEFAULT 0,
                    priority INTEGER DEFAULT 0,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(url)
                )
            """)
            
            # Crear índice para búsquedas rápidas
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_queue_priority 
                ON crawl_queue(priority DESC, added_at ASC)
            """)
            
            conn.commit()
            
            saved = 0
            batch = []
            
            logger.info(f"Guardando {len(urls):,} URLs en lotes de {batch_size:,}...")
            
            for i, url in enumerate(urls):
                batch.append((url, 0, 5))
                
                if len(batch) >= batch_size:
                    cursor.executemany(
                        "INSERT OR IGNORE INTO crawl_queue (url, depth, priority) VALUES (?, ?, ?)",
                        batch
                    )
                    conn.commit()
                    saved += len(batch)
                    logger.info(f"Guardadas {saved:,}/{len(urls):,} URLs ({saved*100//len(urls)}%)...")
                    batch = []
            
            # Guardar resto
            if batch:
                cursor.executemany(
                    "INSERT OR IGNORE INTO crawl_queue (url, depth, priority) VALUES (?, ?, ?)",
                    batch
                )
                conn.commit()
                saved += len(batch)
            
            conn.close()
            logger.info(f"✅ Total guardadas: {saved:,} URLs")
            return saved
            
        except Exception as e:
            logger.error(f"Error guardando: {e}")
            import traceback
            traceback.print_exc()
            return 0

def main():
    config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
    if not os.path.exists(config_path):
        print(f"ERROR: No se encuentra config.yaml en {config_path}")
        return
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    db_path = os.path.join(os.path.dirname(__file__), config['database']['path'])
    
    # Asegurar que existe el directorio
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    importer = MassURLImporter(db_path)
    
    print("=" * 70)
    print("🚀 IMPORTADOR MASIVO DE URLs")
    print("=" * 70)
    print("\nOpciones:")
    print("1. Top 100,000 sitios (Tranco) - RÁPIDO (~200K URLs)")
    print("2. Top 1,000,000 sitios (Tranco) - COMPLETO (~2M URLs)")
    print("3. Common Crawl (100,000 URLs) - VARIADO")
    print("4. Common Crawl (500,000 URLs) - MASIVO")
    print()
    
    try:
        option = input("Selecciona opción (1/2/3/4): ").strip()
    except KeyboardInterrupt:
        print("\n\nOperación cancelada.")
        return
    
    total = 0
    
    if option == "1":
        print("\n🔥 Descargando top 100,000 sitios de Tranco...")
        print("   Esto generará ~200,000 URLs (con variaciones www)")
        total = importer.import_tranco_list(100000)
        
    elif option == "2":
        print("\n🔥 Descargando top 1,000,000 sitios de Tranco...")
        print("   ⚠️  Esto puede tardar 10-30 minutos y generar ~2,000,000 URLs")
        print("   ⚠️  Requiere ~50MB de descarga y varios GB de base de datos")
        confirm = input("   ¿Continuar? (s/N): ").strip().lower()
        if confirm == 's':
            total = importer.import_tranco_list(1000000)
        else:
            print("Operación cancelada.")
            return
        
    elif option == "3":
        print("\n🔥 Descargando 100,000 URLs de Common Crawl...")
        print("   Esto puede tardar varios minutos")
        total = importer.import_common_crawl_index(100000)
        
    elif option == "4":
        print("\n🔥 Descargando 500,000 URLs de Common Crawl...")
        print("   ⚠️  Esto puede tardar 15-30 minutos")
        confirm = input("   ¿Continuar? (s/N): ").strip().lower()
        if confirm == 's':
            total = importer.import_common_crawl_index(500000)
        else:
            print("Operación cancelada.")
            return
    else:
        print("Opción inválida.")
        return
    
    print(f"\n{'='*70}")
    print(f"✅ COMPLETADO: {total:,} URLs importadas")
    print(f"{'='*70}")
    print("\n📊 Estadísticas:")
    
    # Mostrar estadísticas de la base de datos
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM crawl_queue")
        total_in_db = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT substr(url, 9, instr(substr(url, 9), '/')-1)) FROM crawl_queue WHERE url LIKE 'https://%'")
        domains = cursor.fetchone()[0]
        conn.close()
        
        print(f"   Total URLs en cola: {total_in_db:,}")
        print(f"   Dominios únicos: ~{domains:,}")
    except:
        pass
    
    print("\n🚀 Siguientes pasos:")
    print("   1. python run_crawler.py  (rastrea las URLs)")
    print("   2. python run_indexer.py  (indexa las páginas)")
    print("\n💡 Tip: El crawler procesará las URLs automáticamente desde crawl_queue")

if __name__ == "__main__":
    main()
