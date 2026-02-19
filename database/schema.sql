-- Schema para el motor de búsqueda

-- Tabla de páginas rastreadas
CREATE TABLE IF NOT EXISTS pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    domain TEXT NOT NULL,
    title TEXT,
    meta_description TEXT,
    content TEXT,
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_code INTEGER,
    depth INTEGER DEFAULT 0,
    inbound_links INTEGER DEFAULT 0,
    UNIQUE(url)
);

-- Índice para búsquedas rápidas por dominio
CREATE INDEX IF NOT EXISTS idx_pages_domain ON pages(domain);

-- Índice para búsquedas por fecha
CREATE INDEX IF NOT EXISTS idx_pages_crawled_at ON pages(crawled_at);

-- Tabla de términos (vocabulario del índice invertido)
CREATE TABLE IF NOT EXISTS terms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    term TEXT UNIQUE NOT NULL,
    document_frequency INTEGER DEFAULT 0,
    UNIQUE(term)
);

-- Índice para búsquedas rápidas de términos
CREATE INDEX IF NOT EXISTS idx_terms_term ON terms(term);

-- Tabla del índice invertido (relación término-documento)
CREATE TABLE IF NOT EXISTS inverted_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    term_id INTEGER NOT NULL,
    page_id INTEGER NOT NULL,
    term_frequency INTEGER DEFAULT 1,
    in_title BOOLEAN DEFAULT 0,
    tfidf REAL DEFAULT 0.0,
    FOREIGN KEY (term_id) REFERENCES terms(id) ON DELETE CASCADE,
    FOREIGN KEY (page_id) REFERENCES pages(id) ON DELETE CASCADE,
    UNIQUE(term_id, page_id)
);

-- Índices para optimizar búsquedas
CREATE INDEX IF NOT EXISTS idx_inverted_term_id ON inverted_index(term_id);
CREATE INDEX IF NOT EXISTS idx_inverted_page_id ON inverted_index(page_id);
CREATE INDEX IF NOT EXISTS idx_inverted_tfidf ON inverted_index(tfidf DESC);

-- Tabla de enlaces (para calcular popularidad)
CREATE TABLE IF NOT EXISTS links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_page_id INTEGER NOT NULL,
    target_url TEXT NOT NULL,
    anchor_text TEXT,
    is_external BOOLEAN DEFAULT 0,
    FOREIGN KEY (source_page_id) REFERENCES pages(id) ON DELETE CASCADE
);

-- Índice para contar enlaces entrantes
CREATE INDEX IF NOT EXISTS idx_links_target_url ON links(target_url);
CREATE INDEX IF NOT EXISTS idx_links_source_page_id ON links(source_page_id);

-- Tabla de cola de URLs a rastrear
CREATE TABLE IF NOT EXISTS crawl_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    depth INTEGER DEFAULT 0,
    priority INTEGER DEFAULT 0,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(url)
);

CREATE INDEX IF NOT EXISTS idx_queue_priority ON crawl_queue(priority DESC, added_at ASC);

-- Vista para estadísticas
CREATE VIEW IF NOT EXISTS crawl_stats AS
SELECT 
    COUNT(*) as total_pages,
    COUNT(DISTINCT domain) as total_domains,
    AVG(inbound_links) as avg_inbound_links,
    MAX(crawled_at) as last_crawl
FROM pages;
