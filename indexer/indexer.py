"""
Módulo de indexación
Construye el índice invertido y calcula TF-IDF
"""

import sqlite3
import math
from typing import Dict, List, Tuple
import logging
from .tokenizer import Tokenizer

logger = logging.getLogger(__name__)


class Indexer:
    """
    Indexador que construye índice invertido con TF-IDF
    """
    
    def __init__(self, db_path: str, tokenizer: Tokenizer):
        """
        Inicializa el indexador
        
        Args:
            db_path: Ruta a la base de datos SQLite
            tokenizer: Instancia del tokenizador
        """
        self.db_path = db_path
        self.tokenizer = tokenizer
    
    def _get_total_documents(self) -> int:
        """
        Obtiene el número total de documentos indexados
        
        Returns:
            Número de documentos
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM pages")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception as e:
            logger.error(f"Error getting document count: {e}")
            return 0
    
    def index_page(self, page_id: int, title: str, content: str) -> bool:
        """
        Indexa una página individual
        
        Args:
            page_id: ID de la página
            title: Título de la página
            content: Contenido de la página
            
        Returns:
            True si se indexó correctamente
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Tokenizar título y contenido
            title_tokens = self.tokenizer.tokenize(title) if title else []
            content_tokens = self.tokenizer.tokenize(content) if content else []
            
            # Combinar tokens (el título tendrá peso en el ranking)
            all_tokens = title_tokens + content_tokens
            
            if not all_tokens:
                logger.warning(f"No tokens found for page {page_id}")
                conn.close()
                return False
            
            # Calcular frecuencia de términos
            term_freq = self.tokenizer.get_term_frequency(all_tokens)
            
            # Insertar términos en la tabla de términos
            for term in term_freq.keys():
                cursor.execute("""
                    INSERT OR IGNORE INTO terms (term, document_frequency)
                    VALUES (?, 0)
                """, (term,))
            
            # Obtener IDs de términos
            term_ids = {}
            for term in term_freq.keys():
                cursor.execute("SELECT id FROM terms WHERE term = ?", (term,))
                result = cursor.fetchone()
                if result:
                    term_ids[term] = result[0]
            
            # Insertar en índice invertido
            for term, freq in term_freq.items():
                term_id = term_ids.get(term)
                if term_id:
                    # Verificar si el término está en el título
                    in_title = term in title_tokens
                    
                    cursor.execute("""
                        INSERT OR REPLACE INTO inverted_index 
                        (term_id, page_id, term_frequency, in_title)
                        VALUES (?, ?, ?, ?)
                    """, (term_id, page_id, freq, in_title))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Indexed page {page_id} with {len(term_freq)} unique terms")
            return True
            
        except Exception as e:
            logger.error(f"Error indexing page {page_id}: {e}")
            return False
    
    def calculate_document_frequency(self) -> None:
        """
        Calcula la frecuencia de documento (DF) para cada término
        DF = número de documentos que contienen el término
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            logger.info("Calculating document frequencies...")
            
            # Calcular DF para cada término
            cursor.execute("""
                UPDATE terms
                SET document_frequency = (
                    SELECT COUNT(DISTINCT page_id)
                    FROM inverted_index
                    WHERE inverted_index.term_id = terms.id
                )
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("Document frequencies calculated")
            
        except Exception as e:
            logger.error(f"Error calculating document frequencies: {e}")
    
    def calculate_tfidf(self) -> None:
        """
        Calcula TF-IDF para todos los términos en el índice
        TF-IDF = TF * IDF
        TF = term_frequency / max_term_frequency_in_document
        IDF = log(total_documents / document_frequency)
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            logger.info("Calculating TF-IDF scores...")
            
            # Obtener número total de documentos
            total_docs = self._get_total_documents()
            
            if total_docs == 0:
                logger.warning("No documents to calculate TF-IDF")
                conn.close()
                return
            
            # Obtener todas las entradas del índice
            cursor.execute("""
                SELECT 
                    ii.id,
                    ii.term_frequency,
                    ii.page_id,
                    t.document_frequency
                FROM inverted_index ii
                JOIN terms t ON ii.term_id = t.id
            """)
            
            entries = cursor.fetchall()
            
            # Calcular TF-IDF para cada entrada
            updates = []
            for entry_id, tf, page_id, df in entries:
                # Obtener frecuencia máxima del documento
                cursor.execute("""
                    SELECT MAX(term_frequency)
                    FROM inverted_index
                    WHERE page_id = ?
                """, (page_id,))
                max_tf = cursor.fetchone()[0]
                
                if max_tf == 0 or df == 0:
                    continue
                
                # Calcular TF normalizado
                normalized_tf = tf / max_tf
                
                # Calcular IDF
                idf = math.log(total_docs / df)
                
                # Calcular TF-IDF
                tfidf = normalized_tf * idf
                
                updates.append((tfidf, entry_id))
            
            # Actualizar en lote
            cursor.executemany("""
                UPDATE inverted_index
                SET tfidf = ?
                WHERE id = ?
            """, updates)
            
            conn.commit()
            conn.close()
            
            logger.info(f"TF-IDF calculated for {len(updates)} entries")
            
        except Exception as e:
            logger.error(f"Error calculating TF-IDF: {e}")
    
    def update_inbound_links(self) -> None:
        """
        Actualiza el contador de enlaces entrantes para cada página
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            logger.info("Updating inbound link counts...")
            
            # Contar enlaces entrantes para cada URL
            cursor.execute("""
                UPDATE pages
                SET inbound_links = (
                    SELECT COUNT(*)
                    FROM links
                    WHERE links.target_url = pages.url
                )
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("Inbound link counts updated")
            
        except Exception as e:
            logger.error(f"Error updating inbound links: {e}")
    
    def index_all_pages(self) -> None:
        """
        Indexa todas las páginas en la base de datos
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            logger.info("Starting full indexation...")
            
            # Limpiar índice existente
            cursor.execute("DELETE FROM inverted_index")
            cursor.execute("DELETE FROM terms")
            conn.commit()
            
            # Obtener todas las páginas
            cursor.execute("""
                SELECT id, title, content
                FROM pages
                WHERE content IS NOT NULL AND content != ''
            """)
            
            pages = cursor.fetchall()
            conn.close()
            
            logger.info(f"Indexing {len(pages)} pages...")
            
            # Indexar cada página
            indexed = 0
            for page_id, title, content in pages:
                if self.index_page(page_id, title, content):
                    indexed += 1
                
                if indexed % 100 == 0:
                    logger.info(f"Indexed {indexed}/{len(pages)} pages")
            
            # Calcular métricas
            logger.info("Calculating document frequencies...")
            self.calculate_document_frequency()
            
            logger.info("Calculating TF-IDF scores...")
            self.calculate_tfidf()
            
            logger.info("Updating inbound link counts...")
            self.update_inbound_links()
            
            logger.info(f"Indexation complete. Total pages indexed: {indexed}")
            
        except Exception as e:
            logger.error(f"Error during full indexation: {e}")
    
    def get_index_stats(self) -> Dict:
        """
        Obtiene estadísticas del índice
        
        Returns:
            Diccionario con estadísticas
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total de términos
            cursor.execute("SELECT COUNT(*) FROM terms")
            total_terms = cursor.fetchone()[0]
            
            # Total de entradas en índice invertido
            cursor.execute("SELECT COUNT(*) FROM inverted_index")
            total_entries = cursor.fetchone()[0]
            
            # Total de páginas
            cursor.execute("SELECT COUNT(*) FROM pages")
            total_pages = cursor.fetchone()[0]
            
            # Promedio de términos por página
            avg_terms = total_entries / total_pages if total_pages > 0 else 0
            
            conn.close()
            
            return {
                'total_terms': total_terms,
                'total_entries': total_entries,
                'total_pages': total_pages,
                'avg_terms_per_page': round(avg_terms, 2)
            }
            
        except Exception as e:
            logger.error(f"Error getting index stats: {e}")
            return {}
