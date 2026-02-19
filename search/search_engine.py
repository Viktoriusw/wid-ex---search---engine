"""
Módulo del motor de búsqueda
Procesa consultas y retorna resultados rankeados
"""

import sqlite3
from typing import List, Dict, Optional
import logging
from indexer.tokenizer import Tokenizer
from .ranking import Ranker

logger = logging.getLogger(__name__)


class SearchEngine:
    """
    Motor de búsqueda que procesa consultas y retorna resultados rankeados
    """
    
    def __init__(self, db_path: str, tokenizer: Tokenizer, ranker: Ranker,
                 max_results: int = 10, snippet_length: int = 200):
        """
        Inicializa el motor de búsqueda
        
        Args:
            db_path: Ruta a la base de datos
            tokenizer: Instancia del tokenizador
            ranker: Instancia del ranker
            max_results: Número máximo de resultados a retornar
            snippet_length: Longitud máxima del snippet
        """
        self.db_path = db_path
        self.tokenizer = tokenizer
        self.ranker = ranker
        self.max_results = max_results
        self.snippet_length = snippet_length
    
    def search(self, query: str) -> List[Dict]:
        """
        Ejecuta una búsqueda
        
        Args:
            query: Consulta del usuario
            
        Returns:
            Lista de resultados ordenados por relevancia
        """
        if not query or not query.strip():
            logger.warning("Empty query received")
            return []
        
        logger.info(f"Searching for: {query}")
        
        # Tokenizar la consulta
        query_tokens = self.tokenizer.tokenize_query(query)
        
        if not query_tokens:
            logger.warning(f"No tokens found in query: {query}")
            return []
        
        logger.debug(f"Query tokens: {query_tokens}")
        
        # Buscar documentos que contengan los términos
        results = self._retrieve_documents(query_tokens)
        
        if not results:
            logger.info(f"No results found for: {query}")
            return []
        
        # Normalizar scores TF-IDF
        results = self.ranker.normalize_tfidf_scores(results)
        
        # Agregar información adicional para ranking
        for result in results:
            result['total_query_terms'] = len(query_tokens)
        
        # Rankear resultados
        ranked_results = self.ranker.rank_results(results)
        
        # Limitar número de resultados
        ranked_results = ranked_results[:self.max_results]
        
        # Generar snippets
        for result in ranked_results:
            result['snippet'] = self.tokenizer.extract_snippet(
                result.get('content', ''),
                query_tokens,
                self.snippet_length
            )
        
        logger.info(f"Returning {len(ranked_results)} results")
        
        return ranked_results
    
    def _retrieve_documents(self, query_tokens: List[str]) -> List[Dict]:
        """
        Recupera documentos del índice invertido
        
        Args:
            query_tokens: Lista de tokens de la consulta
            
        Returns:
            Lista de documentos con sus scores
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Crear placeholders para la consulta SQL
            placeholders = ','.join('?' * len(query_tokens))
            
            # Buscar documentos que contengan al menos uno de los términos
            query_sql = f"""
                SELECT 
                    p.id,
                    p.url,
                    p.title,
                    p.meta_description,
                    p.content,
                    p.inbound_links,
                    SUM(ii.tfidf) as tfidf_score,
                    SUM(CASE WHEN ii.in_title = 1 THEN 1 ELSE 0 END) as title_matches,
                    COUNT(DISTINCT t.term) as matched_terms
                FROM pages p
                JOIN inverted_index ii ON p.id = ii.page_id
                JOIN terms t ON ii.term_id = t.id
                WHERE t.term IN ({placeholders})
                GROUP BY p.id
                ORDER BY tfidf_score DESC
            """
            
            cursor.execute(query_sql, query_tokens)
            rows = cursor.fetchall()
            
            # Convertir a diccionarios
            results = []
            for row in rows:
                results.append({
                    'page_id': row[0],
                    'url': row[1],
                    'title': row[2] or '',
                    'meta_description': row[3] or '',
                    'content': row[4] or '',
                    'inbound_links': row[5] or 0,
                    'tfidf_score': row[6] or 0.0,
                    'title_matches': row[7] or 0,
                    'matched_terms': row[8] or 0
                })
            
            conn.close()
            
            logger.debug(f"Retrieved {len(results)} candidate documents")
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []
    
    def suggest(self, prefix: str, limit: int = 5) -> List[str]:
        """
        Sugiere términos de búsqueda basados en un prefijo
        
        Args:
            prefix: Prefijo a buscar
            limit: Número máximo de sugerencias
            
        Returns:
            Lista de términos sugeridos
        """
        if not prefix or len(prefix) < 2:
            return []
        
        try:
            # Normalizar prefijo
            normalized_prefix = self.tokenizer.normalize(prefix)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Buscar términos que comiencen con el prefijo
            cursor.execute("""
                SELECT term, document_frequency
                FROM terms
                WHERE term LIKE ?
                ORDER BY document_frequency DESC
                LIMIT ?
            """, (normalized_prefix + '%', limit))
            
            suggestions = [row[0] for row in cursor.fetchall()]
            
            conn.close()
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Error getting suggestions: {e}")
            return []
    
    def get_stats(self) -> Dict:
        """
        Obtiene estadísticas del motor de búsqueda
        
        Returns:
            Diccionario con estadísticas
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total de páginas indexadas
            cursor.execute("SELECT COUNT(*) FROM pages")
            total_pages = cursor.fetchone()[0]
            
            # Total de términos únicos
            cursor.execute("SELECT COUNT(*) FROM terms")
            total_terms = cursor.fetchone()[0]
            
            # Dominios únicos
            cursor.execute("SELECT COUNT(DISTINCT domain) FROM pages")
            total_domains = cursor.fetchone()[0]
            
            # Última actualización
            cursor.execute("SELECT MAX(last_updated) FROM pages")
            last_update = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_pages': total_pages,
                'total_terms': total_terms,
                'total_domains': total_domains,
                'last_update': last_update
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}
