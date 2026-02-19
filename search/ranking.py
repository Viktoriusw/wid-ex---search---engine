"""
Módulo de ranking
Calcula scores de relevancia combinando TF-IDF, coincidencias en título y popularidad
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


class Ranker:
    """
    Sistema de ranking que combina múltiples señales de relevancia
    """
    
    def __init__(self, weights: Dict[str, float]):
        """
        Inicializa el ranker con pesos configurables
        
        Args:
            weights: Diccionario con pesos para cada señal
                    - tfidf: peso de TF-IDF
                    - title_match: peso de coincidencia en título
                    - inbound_links: peso de enlaces entrantes
        """
        self.weights = weights
        
        # Normalizar pesos para que sumen 1.0
        total = sum(weights.values())
        if total > 0:
            self.weights = {k: v/total for k, v in weights.items()}
        
        logger.info(f"Ranker initialized with weights: {self.weights}")
    
    def calculate_score(self, result: Dict) -> float:
        """
        Calcula el score de relevancia para un resultado
        
        Args:
            result: Diccionario con información del resultado
                   - tfidf_score: score TF-IDF acumulado
                   - title_matches: número de términos que coinciden en el título
                   - total_query_terms: número total de términos en la consulta
                   - inbound_links: número de enlaces entrantes
                   
        Returns:
            Score de relevancia normalizado [0, 1]
        """
        # Score TF-IDF (ya normalizado)
        tfidf_score = result.get('tfidf_score', 0.0)
        
        # Score de coincidencia en título (normalizado por términos de búsqueda)
        title_matches = result.get('title_matches', 0)
        total_terms = result.get('total_query_terms', 1)
        # Evitar división por cero
        if total_terms > 0:
            title_score = min(title_matches / total_terms, 1.0)  # Cap en 1.0
        else:
            title_score = 0.0
        
        # Score de popularidad (enlaces entrantes)
        # Normalizar usando log para evitar dominancia de páginas muy populares
        inbound_links = result.get('inbound_links', 0)
        import math
        popularity_score = math.log(inbound_links + 1) / 10.0  # Escala logarítmica
        popularity_score = min(popularity_score, 1.0)  # Cap en 1.0
        
        # Combinar scores con pesos
        final_score = (
            self.weights.get('tfidf', 0.5) * tfidf_score +
            self.weights.get('title_match', 0.3) * title_score +
            self.weights.get('inbound_links', 0.2) * popularity_score
        )
        
        return final_score
    
    def rank_results(self, results: List[Dict]) -> List[Dict]:
        """
        Ordena resultados por relevancia
        
        Args:
            results: Lista de resultados con sus métricas
            
        Returns:
            Lista de resultados ordenados por score descendente
        """
        if not results:
            return []
        
        # Calcular score para cada resultado
        for result in results:
            result['final_score'] = self.calculate_score(result)
        
        # Ordenar por score descendente
        ranked_results = sorted(
            results,
            key=lambda x: x['final_score'],
            reverse=True
        )
        
        logger.debug(f"Ranked {len(ranked_results)} results")
        
        return ranked_results
    
    def normalize_tfidf_scores(self, results: List[Dict]) -> List[Dict]:
        """
        Normaliza los scores TF-IDF al rango [0, 1]
        
        Args:
            results: Lista de resultados
            
        Returns:
            Lista de resultados con TF-IDF normalizado
        """
        if not results:
            return []
        
        # Encontrar el score máximo
        max_score = max(r.get('tfidf_score', 0) for r in results)
        
        if max_score == 0:
            return results
        
        # Normalizar cada score
        for result in results:
            if 'tfidf_score' in result:
                result['tfidf_score'] = result['tfidf_score'] / max_score
        
        return results
