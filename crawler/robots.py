"""
Módulo para el manejo de robots.txt
Verifica si una URL puede ser rastreada según las reglas del archivo robots.txt
"""

import urllib.robotparser
from urllib.parse import urlparse, urljoin
from typing import Dict, Optional
import requests
import logging

logger = logging.getLogger(__name__)


class RobotsHandler:
    """
    Maneja la lectura y verificación de archivos robots.txt
    Cachea los parsers para evitar múltiples descargas del mismo dominio
    """
    
    def __init__(self, user_agent: str):
        """
        Inicializa el manejador de robots.txt
        
        Args:
            user_agent: User-Agent que usará el crawler
        """
        self.user_agent = user_agent
        # Cache de parsers por dominio
        self.parsers: Dict[str, urllib.robotparser.RobotFileParser] = {}
        
    def _get_robots_url(self, url: str) -> str:
        """
        Obtiene la URL del archivo robots.txt para un sitio dado
        
        Args:
            url: URL del sitio
            
        Returns:
            URL completa del archivo robots.txt
        """
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        return robots_url
    
    def _get_domain(self, url: str) -> str:
        """
        Extrae el dominio de una URL
        
        Args:
            url: URL completa
            
        Returns:
            Dominio en formato scheme://netloc
        """
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"
    
    def can_fetch(self, url: str) -> bool:
        """
        Verifica si una URL puede ser rastreada según robots.txt
        
        Args:
            url: URL a verificar
            
        Returns:
            True si se puede rastrear, False en caso contrario
        """
        try:
            domain = self._get_domain(url)
            
            # Si no tenemos el parser cacheado, lo obtenemos
            if domain not in self.parsers:
                try:
                    self._load_robots_txt(domain)
                except Exception as e:
                    logger.debug(f"Could not load robots.txt for {domain}: {e}")
                    # En caso de error, permitimos el rastreo
                    self.parsers[domain] = None
                    return True
            
            # Verificamos si podemos hacer fetch
            parser = self.parsers.get(domain)
            if parser is None:
                # Si no hay robots.txt o hubo error, asumimos que se puede rastrear
                return True
            
            try:
                can_fetch = parser.can_fetch(self.user_agent, url)
                logger.debug(f"robots.txt check for {url}: {can_fetch}")
                return can_fetch
            except Exception as e:
                logger.debug(f"Error checking robots.txt permission for {url}: {e}")
                # En caso de error al verificar, permitimos el rastreo
                return True
            
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {e}")
            # En caso de error, permitimos el rastreo por defecto
            return True
    
    def _load_robots_txt(self, domain: str) -> None:
        """
        Carga y parsea el archivo robots.txt de un dominio
        
        Args:
            domain: Dominio a cargar
        """
        try:
            robots_url = self._get_robots_url(domain)
            logger.debug(f"Loading robots.txt from {robots_url}")
            
            # Usar requests con timeout para evitar bloqueos
            try:
                response = requests.get(
                    robots_url,
                    timeout=5,  # Timeout corto para robots.txt
                    headers={'User-Agent': self.user_agent},
                    allow_redirects=True
                )
                
                if response.status_code == 200:
                    # Crear parser y cargar contenido directamente
                    parser = urllib.robotparser.RobotFileParser()
                    parser.set_url(robots_url)
                    
                    # Usar feed() con el contenido descargado en lugar de read()
                    # para evitar otra petición HTTP
                    try:
                        parser.feed(response.text)
                        self.parsers[domain] = parser
                        logger.debug(f"Successfully loaded robots.txt for {domain}")
                    except Exception as parse_error:
                        logger.warning(f"Error parsing robots.txt for {domain}: {parse_error}")
                        self.parsers[domain] = None
                else:
                    # Si no existe robots.txt (404), permitimos todo
                    logger.debug(f"robots.txt not found for {domain} (status {response.status_code})")
                    self.parsers[domain] = None
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout loading robots.txt for {domain} - allowing crawl")
                self.parsers[domain] = None
            except requests.exceptions.RequestException as e:
                logger.warning(f"Error loading robots.txt for {domain}: {e} - allowing crawl")
                self.parsers[domain] = None
            except Exception as e:
                logger.warning(f"Could not parse robots.txt for {domain}: {e} - allowing crawl")
                self.parsers[domain] = None
                
        except Exception as e:
            logger.warning(f"Error loading robots.txt for {domain}: {e} - allowing crawl")
            self.parsers[domain] = None
    
    def get_crawl_delay(self, url: str) -> Optional[float]:
        """
        Obtiene el Crawl-delay especificado en robots.txt
        
        Args:
            url: URL del sitio
            
        Returns:
            Crawl delay en segundos, o None si no está especificado
        """
        try:
            domain = self._get_domain(url)
            
            if domain not in self.parsers:
                self._load_robots_txt(domain)
            
            parser = self.parsers.get(domain)
            if parser is None:
                return None
            
            # Intentamos obtener el crawl-delay
            delay = parser.crawl_delay(self.user_agent)
            return float(delay) if delay else None
            
        except Exception as e:
            logger.warning(f"Error getting crawl-delay for {url}: {e}")
            return None
