#!/usr/bin/env python3
"""
Script de ejemplo para ejecutar el indexador
"""

import sys
import os
import yaml
import logging

# Agregar el directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indexer import Indexer, Tokenizer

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
    
    if not os.path.exists(db_path):
        print("ERROR: Base de datos no encontrada.")
        print("Por favor ejecuta primero el crawler: python run_crawler.py")
        return
    
    print("=" * 60)
    print("SEARCH ENGINE INDEXER")
    print("=" * 60)
    print(f"\nBase de datos: {db_path}")
    print(f"Idioma: {config['indexer']['language']}")
    print(f"Longitud mínima de tokens: {config['indexer']['min_token_length']}")
    print("\nIniciando indexación...\n")
    
    # Crear tokenizer
    tokenizer = Tokenizer(
        language=config['indexer']['language'],
        min_token_length=config['indexer']['min_token_length']
    )
    
    # Crear indexer
    indexer = Indexer(db_path=db_path, tokenizer=tokenizer)
    
    # Ejecutar indexación completa
    indexer.index_all_pages()
    
    # Obtener estadísticas
    stats = indexer.get_index_stats()
    
    print("\n" + "=" * 60)
    print("INDEXACIÓN COMPLETADA")
    print("=" * 60)
    print(f"Total de páginas: {stats['total_pages']}")
    print(f"Términos únicos: {stats['total_terms']}")
    print(f"Entradas en índice: {stats['total_entries']}")
    print(f"Promedio términos/página: {stats['avg_terms_per_page']}")
    print("\nAhora puedes iniciar la API con: python api/main.py")

if __name__ == "__main__":
    main()
