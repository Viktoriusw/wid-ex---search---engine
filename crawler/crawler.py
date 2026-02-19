"""
Módulo principal del Web Crawler
Implementa rastreo web respetando robots.txt, rate limiting y profundidad
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urldefrag
from typing import Set, Dict, List, Optional, Tuple
import time
import logging
from datetime import datetime
import sqlite3
from .robots import RobotsHandler

logger = logging.getLogger(__name__)


class WebCrawler:
    """
    Web Crawler que respeta robots.txt y límites de rastreo
    """
    
    def __init__(self, config: dict, db_path: str):
        """
        Inicializa el crawler
        
        Args:
            config: Diccionario con configuración del crawler
            db_path: Ruta a la base de datos SQLite
        """
        self.config = config
        self.db_path = db_path
        self.user_agent = config.get('user_agent', 'PythonSearchBot/1.0')
        self.delay = config.get('delay_seconds', 1.0)
        self.max_depth = config.get('max_depth', 3)
        self.timeout = config.get('timeout', 10)
        self.max_pages_per_domain = config.get('max_pages_per_domain', 100)
        self.respect_robots = config.get('respect_robots_txt', True)
        
        # Manejador de robots.txt
        self.robots_handler = RobotsHandler(self.user_agent) if self.respect_robots else None
        
        # Control de URLs visitadas y dominio
        self.visited_urls: Set[str] = set()
        self.domain_counts: Dict[str, int] = {}
        self.last_request_time: Dict[str, float] = {}
        
        # Headers para las peticiones
        self.headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
    def _get_domain(self, url: str) -> str:
        """Extrae el dominio de una URL"""
        parsed = urlparse(url)
        return parsed.netloc
    
    def _normalize_url(self, url: str) -> str:
        """
        Normaliza una URL eliminando fragmentos y espacios
        
        Args:
            url: URL a normalizar
            
        Returns:
            URL normalizada
        """
        # Eliminar fragmentos (#section)
        url, _ = urldefrag(url)
        # Eliminar espacios
        url = url.strip()
        return url
    
    def _is_valid_url(self, url: str) -> bool:
        """
        Verifica si una URL es válida para rastrear
        
        Args:
            url: URL a verificar
            
        Returns:
            True si es válida, False en caso contrario
        """
        try:
            parsed = urlparse(url)
            
            # Debe tener scheme y netloc
            if not parsed.scheme or not parsed.netloc:
                return False
            
            # Solo HTTP y HTTPS
            if parsed.scheme not in ['http', 'https']:
                return False
            
            # Evitar archivos binarios comunes
            excluded_extensions = [
                '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.zip', 
                '.tar', '.gz', '.mp3', '.mp4', '.avi', '.exe',
                '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'
            ]
            
            if any(url.lower().endswith(ext) for ext in excluded_extensions):
                return False
            
            return True
            
        except Exception:
            return False
    
    def _respect_rate_limit(self, domain: str) -> None:
        """
        Aplica rate limiting por dominio
        
        Args:
            domain: Dominio al que se va a hacer la petición
        """
        current_time = time.time()
        
        # Verificar si necesitamos esperar
        if domain in self.last_request_time:
            elapsed = current_time - self.last_request_time[domain]
            
            # Verificar crawl-delay de robots.txt
            crawl_delay = self.delay
            if self.robots_handler:
                robots_delay = self.robots_handler.get_crawl_delay(f"http://{domain}")
                if robots_delay:
                    crawl_delay = max(crawl_delay, robots_delay)
            
            if elapsed < crawl_delay:
                sleep_time = crawl_delay - elapsed
                logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s for {domain}")
                time.sleep(sleep_time)
        
        # Actualizar último tiempo de petición
        self.last_request_time[domain] = time.time()
    
    def _can_crawl_domain(self, domain: str) -> bool:
        """
        Verifica si se puede rastrear más páginas de un dominio
        
        Args:
            domain: Dominio a verificar
            
        Returns:
            True si se puede rastrear, False si se alcanzó el límite
        """
        count = self.domain_counts.get(domain, 0)
        return count < self.max_pages_per_domain
    
    def fetch_page(self, url: str) -> Optional[Tuple[str, int]]:
        """
        Descarga el contenido de una página
        
        Args:
            url: URL a descargar
            
        Returns:
            Tupla (contenido_html, status_code) o None si hay error
        """
        try:
            domain = self._get_domain(url)
            
            # Verificar límite de dominio
            if not self._can_crawl_domain(domain):
                logger.warning(f"Domain limit reached for {domain}")
                return None
            
            # Verificar robots.txt
            if self.robots_handler and not self.robots_handler.can_fetch(url):
                logger.info(f"URL blocked by robots.txt: {url}")
                return None
            
            # Aplicar rate limiting
            self._respect_rate_limit(domain)
            
            # Hacer la petición
            logger.info(f"Fetching: {url}")
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            # Actualizar contador de dominio
            self.domain_counts[domain] = self.domain_counts.get(domain, 0) + 1
            
            # Verificar tipo de contenido
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' not in content_type:
                logger.warning(f"Non-HTML content type for {url}: {content_type}")
                return None
            
            return response.text, response.status_code
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}")
            return None
    
    def extract_content(self, html: str, url: str) -> Dict:
        """
        Extrae información relevante de una página HTML
        
        Args:
            html: Contenido HTML
            url: URL de la página
            
        Returns:
            Diccionario con title, meta_description, content, links
        """
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Extraer título
            title = ''
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text().strip()
            
            # Extraer meta description
            meta_description = ''
            meta_tag = soup.find('meta', attrs={'name': 'description'})
            if meta_tag:
                meta_description = meta_tag.get('content', '').strip()
            
            # Eliminar scripts, styles y otros elementos no deseados
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                tag.decompose()
            
            # Extraer texto visible
            content = soup.get_text(separator=' ', strip=True)
            # Limpiar espacios múltiples
            content = ' '.join(content.split())
            
            # Extraer enlaces
            links = []
            for link in soup.find_all('a', href=True):
                href = link.get('href')
                anchor_text = link.get_text().strip()
                
                # Convertir a URL absoluta
                absolute_url = urljoin(url, href)
                absolute_url = self._normalize_url(absolute_url)
                
                if self._is_valid_url(absolute_url):
                    links.append({
                        'url': absolute_url,
                        'anchor_text': anchor_text,
                        'is_external': self._get_domain(absolute_url) != self._get_domain(url)
                    })
            
            return {
                'title': title,
                'meta_description': meta_description,
                'content': content,
                'links': links
            }
            
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return {
                'title': '',
                'meta_description': '',
                'content': '',
                'links': []
            }
    
    def save_page(self, url: str, content_data: Dict, status_code: int, depth: int) -> Optional[int]:
        """
        Guarda una página en la base de datos
        
        Args:
            url: URL de la página
            content_data: Datos extraídos de la página
            status_code: Código HTTP de respuesta
            depth: Profundidad de rastreo
            
        Returns:
            ID de la página guardada o None si hay error
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            domain = self._get_domain(url)
            
            # Insertar o actualizar página
            cursor.execute("""
                INSERT INTO pages (url, domain, title, meta_description, content, status_code, depth)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    title = excluded.title,
                    meta_description = excluded.meta_description,
                    content = excluded.content,
                    status_code = excluded.status_code,
                    depth = excluded.depth,
                    last_updated = CURRENT_TIMESTAMP
            """, (
                url,
                domain,
                content_data['title'],
                content_data['meta_description'],
                content_data['content'],
                status_code,
                depth
            ))
            
            page_id = cursor.lastrowid
            if page_id == 0:
                # Si fue UPDATE, obtener el ID existente
                cursor.execute("SELECT id FROM pages WHERE url = ?", (url,))
                result = cursor.fetchone()
                if result:
                    page_id = result[0]
            
            # Guardar enlaces
            for link in content_data['links']:
                cursor.execute("""
                    INSERT OR IGNORE INTO links (source_page_id, target_url, anchor_text, is_external)
                    VALUES (?, ?, ?, ?)
                """, (
                    page_id,
                    link['url'],
                    link['anchor_text'],
                    link['is_external']
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Saved page: {url} (ID: {page_id})")
            return page_id
            
        except Exception as e:
            logger.error(f"Error saving page {url}: {e}")
            return None
    
    def crawl(self, seed_urls: List[str]) -> None:
        """
        Inicia el rastreo desde una lista de URLs semilla
        
        Args:
            seed_urls: Lista de URLs desde donde iniciar el rastreo
        """
        # Cola de URLs: (url, depth)
        queue = [(url, 0) for url in seed_urls]
        
        logger.info(f"Starting crawl with {len(seed_urls)} seed URLs")
        
        while queue:
            url, depth = queue.pop(0)
            
            # Normalizar URL
            url = self._normalize_url(url)
            
            # Verificar si ya fue visitada
            if url in self.visited_urls:
                continue
            
            # Verificar profundidad
            if depth > self.max_depth:
                continue
            
            # Verificar validez
            if not self._is_valid_url(url):
                continue
            
            # Marcar como visitada
            self.visited_urls.add(url)
            
            # Descargar página con manejo de errores
            try:
                result = self.fetch_page(url)
                if result is None:
                    continue
                
                html, status_code = result
                
                # Extraer contenido
                content_data = self.extract_content(html, url)
                
                # Guardar en base de datos
                page_id = self.save_page(url, content_data, status_code, depth)
                
                if page_id is None:
                    continue
                
                # Agregar enlaces internos a la cola
                for link in content_data['links']:
                    if not link['is_external'] and link['url'] not in self.visited_urls:
                        queue.append((link['url'], depth + 1))
                
                logger.info(f"Crawled: {url} (depth: {depth}, queue size: {len(queue)})")
                
            except KeyboardInterrupt:
                logger.info("Crawling interrupted by user")
                raise
            except Exception as e:
                logger.error(f"Error crawling {url}: {e}")
                # Continuar con la siguiente URL en lugar de detener todo
                continue
        
        logger.info(f"Crawling finished. Total pages: {len(self.visited_urls)}")
