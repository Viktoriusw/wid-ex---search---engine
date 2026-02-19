"""
Módulo de tokenización y procesamiento de texto
Implementa normalización, eliminación de stopwords y stemming
"""

import re
from typing import List, Set
import logging

logger = logging.getLogger(__name__)

# Intentar importar NLTK
try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.stem import SnowballStemmer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logger.warning("NLTK not available. Using basic tokenization.")


class Tokenizer:
    """
    Tokenizador de texto con normalización, stopwords y stemming
    """
    
    def __init__(self, language: str = 'spanish', min_token_length: int = 3):
        """
        Inicializa el tokenizador
        
        Args:
            language: Idioma para stopwords y stemming
            min_token_length: Longitud mínima de tokens
        """
        self.language = language
        self.min_token_length = min_token_length
        
        # Inicializar componentes NLTK si está disponible
        if NLTK_AVAILABLE:
            self._init_nltk()
        else:
            self.stopwords = self._get_basic_stopwords()
            self.stemmer = None
    
    def _init_nltk(self) -> None:
        """Inicializa componentes de NLTK"""
        try:
            # Descargar recursos necesarios
            nltk.download('stopwords', quiet=True)
            nltk.download('punkt', quiet=True)
            
            # Cargar stopwords
            self.stopwords = set(stopwords.words(self.language))
            
            # Inicializar stemmer
            self.stemmer = SnowballStemmer(self.language)
            
            logger.info(f"NLTK initialized with {len(self.stopwords)} stopwords")
            
        except Exception as e:
            logger.error(f"Error initializing NLTK: {e}")
            self.stopwords = self._get_basic_stopwords()
            self.stemmer = None
    
    def _get_basic_stopwords(self) -> Set[str]:
        """
        Retorna un conjunto básico de stopwords en español
        Usado como fallback si NLTK no está disponible
        """
        return {
            'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'ser', 'se', 'no',
            'haber', 'por', 'con', 'su', 'para', 'como', 'estar', 'tener',
            'le', 'lo', 'todo', 'pero', 'más', 'hacer', 'o', 'poder', 'decir',
            'este', 'ir', 'otro', 'ese', 'la', 'si', 'me', 'ya', 'ver', 'porque',
            'dar', 'cuando', 'él', 'muy', 'sin', 'vez', 'mucho', 'saber', 'qué',
            'sobre', 'mi', 'alguno', 'mismo', 'yo', 'también', 'hasta', 'año',
            'dos', 'querer', 'entre', 'así', 'primero', 'desde', 'grande', 'eso',
            'ni', 'nos', 'llegar', 'pasar', 'tiempo', 'ella', 'sí', 'día', 'uno',
            'bien', 'poco', 'deber', 'entonces', 'poner', 'cosa', 'tanto', 'hombre',
            'parecer', 'nuestro', 'tan', 'donde', 'ahora', 'parte', 'después', 'vida',
            'quedar', 'siempre', 'creer', 'hablar', 'llevar', 'dejar', 'nada', 'cada',
            'seguir', 'menos', 'nuevo', 'encontrar', 'algo', 'solo', 'decir', 'aún'
        }
    
    def normalize(self, text: str) -> str:
        """
        Normaliza texto: minúsculas, sin acentos, etc.
        
        Args:
            text: Texto a normalizar
            
        Returns:
            Texto normalizado
        """
        if not text:
            return ""
        
        # Convertir a minúsculas
        text = text.lower()
        
        # Reemplazar acentos (español)
        replacements = {
            'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
            'ü': 'u', 'ñ': 'n'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    def tokenize(self, text: str, remove_stopwords: bool = True, 
                 apply_stemming: bool = True) -> List[str]:
        """
        Tokeniza texto en palabras individuales
        
        Args:
            text: Texto a tokenizar
            remove_stopwords: Si se deben eliminar stopwords
            apply_stemming: Si se debe aplicar stemming
            
        Returns:
            Lista de tokens procesados
        """
        if not text:
            return []
        
        # Normalizar
        text = self.normalize(text)
        
        # Extraer palabras (solo letras y números)
        tokens = re.findall(r'\b[a-z0-9]+\b', text)
        
        # Filtrar por longitud mínima
        tokens = [t for t in tokens if len(t) >= self.min_token_length]
        
        # Eliminar stopwords
        if remove_stopwords:
            tokens = [t for t in tokens if t not in self.stopwords]
        
        # Aplicar stemming
        if apply_stemming and self.stemmer:
            tokens = [self.stemmer.stem(t) for t in tokens]
        
        return tokens
    
    def tokenize_query(self, query: str) -> List[str]:
        """
        Tokeniza una consulta de búsqueda
        Aplica el mismo procesamiento que a los documentos
        
        Args:
            query: Consulta a tokenizar
            
        Returns:
            Lista de tokens procesados
        """
        return self.tokenize(query, remove_stopwords=True, apply_stemming=True)
    
    def get_term_frequency(self, tokens: List[str]) -> dict:
        """
        Calcula la frecuencia de términos en una lista de tokens
        
        Args:
            tokens: Lista de tokens
            
        Returns:
            Diccionario {término: frecuencia}
        """
        term_freq = {}
        for token in tokens:
            term_freq[token] = term_freq.get(token, 0) + 1
        return term_freq
    
    def extract_snippet(self, text: str, query_terms: List[str], 
                       max_length: int = 200) -> str:
        """
        Extrae un snippet relevante del texto basado en términos de búsqueda
        
        Args:
            text: Texto completo
            query_terms: Términos de la búsqueda
            max_length: Longitud máxima del snippet
            
        Returns:
            Snippet de texto
        """
        if not text or not query_terms:
            return text[:max_length] if text else ""
        
        # Normalizar texto y términos
        normalized_text = self.normalize(text)
        normalized_terms = [self.normalize(term) for term in query_terms]
        
        # Buscar la primera ocurrencia de algún término
        best_position = -1
        for term in normalized_terms:
            pos = normalized_text.find(term)
            if pos != -1 and (best_position == -1 or pos < best_position):
                best_position = pos
        
        # Si no se encuentra ningún término, retornar inicio del texto
        if best_position == -1:
            snippet = text[:max_length]
        else:
            # Extraer contexto alrededor del término encontrado
            start = max(0, best_position - max_length // 2)
            end = min(len(text), start + max_length)
            snippet = text[start:end]
            
            # Ajustar inicio y fin para no cortar palabras
            if start > 0:
                first_space = snippet.find(' ')
                if first_space != -1:
                    snippet = '...' + snippet[first_space + 1:]
            
            if end < len(text):
                last_space = snippet.rfind(' ')
                if last_space != -1:
                    snippet = snippet[:last_space] + '...'
        
        return snippet.strip()
