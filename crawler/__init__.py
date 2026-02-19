"""
Módulo Crawler
Componentes para rastrear sitios web respetando robots.txt y rate limiting
"""

from .crawler import WebCrawler
from .robots import RobotsHandler

__all__ = ['WebCrawler', 'RobotsHandler']
