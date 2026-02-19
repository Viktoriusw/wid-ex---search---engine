// Configuración de la API
// Detecta automáticamente si está en Flask (puerto 5000) o FastAPI (puerto 8000)
const API_BASE_URL = window.location.origin.includes(':5000') 
    ? window.location.origin 
    : 'http://localhost:8000';
let searchTimeout = null;
let currentQuery = '';

// Elementos del DOM
const searchForm = document.getElementById('search-form');
const searchInput = document.getElementById('search-input');
const clearBtn = document.getElementById('clear-btn');
const suggestionsContainer = document.getElementById('suggestions-container');
const resultsContainer = document.getElementById('results-container');
const resultsList = document.getElementById('results-list');
const resultsInfo = document.getElementById('results-info');
const noResults = document.getElementById('no-results');
const loading = document.getElementById('loading');
const statsModal = document.getElementById('stats-modal');
const aboutModal = document.getElementById('about-modal');
const statsLink = document.getElementById('stats-link');
const aboutLink = document.getElementById('about-link');
const closeStats = document.getElementById('close-stats');
const closeAbout = document.getElementById('close-about');
const luckyBtn = document.getElementById('lucky-btn');

// Inicialización
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    // Limpiar resultados al cargar
    hideResults();
});

// Configurar event listeners
function setupEventListeners() {
    // Formulario de búsqueda
    searchForm.addEventListener('submit', handleSearch);
    
    // Input de búsqueda
    searchInput.addEventListener('input', handleInputChange);
    searchInput.addEventListener('keydown', handleKeyDown);
    searchInput.addEventListener('focus', showSuggestions);
    
    // Botón limpiar
    clearBtn.addEventListener('click', clearSearch);
    
    // Botón "Me siento con suerte"
    luckyBtn.addEventListener('click', handleLucky);
    
    // Clic fuera para cerrar sugerencias
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.search-container')) {
            hideSuggestions();
        }
    });
    
    // Modales
    statsLink.addEventListener('click', (e) => {
        e.preventDefault();
        showStatsModal();
    });
    
    aboutLink.addEventListener('click', (e) => {
        e.preventDefault();
        showAboutModal();
    });
    
    closeStats.addEventListener('click', hideStatsModal);
    closeAbout.addEventListener('click', hideAboutModal);
    
    // Cerrar modal al hacer clic fuera
    statsModal.addEventListener('click', (e) => {
        if (e.target === statsModal) {
            hideStatsModal();
        }
    });
    
    aboutModal.addEventListener('click', (e) => {
        if (e.target === aboutModal) {
            hideAboutModal();
        }
    });
}

// Manejar búsqueda
async function handleSearch(e) {
    e.preventDefault();
    const query = searchInput.value.trim();
    
    if (!query) {
        return;
    }
    
    currentQuery = query;
    hideSuggestions();
    showLoading();
    hideResults();
    
    try {
        const results = await search(query);
        displayResults(results, query);
    } catch (error) {
        console.error('Error en búsqueda:', error);
        showError('Error al realizar la búsqueda. Por favor, intenta de nuevo.');
    } finally {
        hideLoading();
    }
}

// Realizar búsqueda en la API
async function search(query) {
    // Detectar si es Flask (puerto 5000) o FastAPI (puerto 8000)
    const isFlask = API_BASE_URL.includes(':5000') || window.location.origin.includes(':5000');
    const endpoint = isFlask ? '/api/search' : '/search';
    
    const response = await fetch(`${API_BASE_URL}${endpoint}?q=${encodeURIComponent(query)}`);
    
    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const data = await response.json();
    return data;
}

// Mostrar resultados
function displayResults(data, query) {
    resultsContainer.style.display = 'block';
    
    if (!data.results || data.results.length === 0) {
        noResults.style.display = 'block';
        resultsList.style.display = 'none';
        resultsInfo.textContent = `No se encontraron resultados para "${query}"`;
        return;
    }
    
    noResults.style.display = 'none';
    resultsList.style.display = 'block';
    
    // Información de resultados
    resultsInfo.textContent = `Aproximadamente ${data.total_results} resultados (${data.results.length} mostrados)`;
    
    // Limpiar resultados anteriores
    resultsList.innerHTML = '';
    
    // Mostrar cada resultado
    data.results.forEach((result, index) => {
        const resultItem = createResultItem(result, index);
        resultsList.appendChild(resultItem);
    });
    
    // Scroll suave al inicio de resultados
    resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Crear elemento de resultado
function createResultItem(result, index) {
    const item = document.createElement('div');
    item.className = 'result-item';
    
    const url = new URL(result.url);
    const domain = url.hostname;
    
    item.innerHTML = `
        <div class="result-url">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="2" y1="12" x2="22" y2="12"></line>
                <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>
            </svg>
            ${domain}
        </div>
        <a href="${result.url}" target="_blank" class="result-title">${escapeHtml(result.title || 'Sin título')}</a>
        <div class="result-snippet">${escapeHtml(result.snippet)}</div>
        <div class="result-score">Relevancia: ${(result.score * 100).toFixed(1)}%</div>
    `;
    
    return item;
}

// Manejar cambios en el input
function handleInputChange() {
    const query = searchInput.value.trim();
    
    // Mostrar/ocultar botón limpiar
    if (query.length > 0) {
        clearBtn.style.display = 'block';
    } else {
        clearBtn.style.display = 'none';
        hideSuggestions();
    }
    
    // Autocompletado con debounce
    if (searchTimeout) {
        clearTimeout(searchTimeout);
    }
    
    if (query.length >= 2) {
        searchTimeout = setTimeout(() => {
            fetchSuggestions(query);
        }, 300);
    } else {
        hideSuggestions();
    }
}

// Obtener sugerencias
async function fetchSuggestions(prefix) {
    try {
        const isFlask = API_BASE_URL.includes(':5000') || window.location.origin.includes(':5000');
        const endpoint = isFlask ? '/api/suggest' : '/suggest';
        const response = await fetch(`${API_BASE_URL}${endpoint}?prefix=${encodeURIComponent(prefix)}&limit=5`);
        
        if (!response.ok) {
            return;
        }
        
        const data = await response.json();
        displaySuggestions(data.suggestions || []);
    } catch (error) {
        console.error('Error obteniendo sugerencias:', error);
        // Silenciar errores de sugerencias
    }
}

// Mostrar sugerencias
function displaySuggestions(suggestions) {
    if (suggestions.length === 0) {
        hideSuggestions();
        return;
    }
    
    suggestionsContainer.innerHTML = '';
    suggestionsContainer.style.display = 'block';
    
    suggestions.forEach(suggestion => {
        const item = document.createElement('div');
        item.className = 'suggestion-item';
        item.innerHTML = `
            <svg class="suggestion-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="11" cy="11" r="8"></circle>
                <path d="m21 21-4.35-4.35"></path>
            </svg>
            ${escapeHtml(suggestion)}
        `;
        
        item.addEventListener('click', () => {
            searchInput.value = suggestion;
            searchForm.dispatchEvent(new Event('submit'));
        });
        
        suggestionsContainer.appendChild(item);
    });
}

// Ocultar sugerencias
function hideSuggestions() {
    suggestionsContainer.style.display = 'none';
}

// Mostrar sugerencias
function showSuggestions() {
    if (searchInput.value.trim().length >= 2) {
        fetchSuggestions(searchInput.value.trim());
    }
}

// Manejar teclas
function handleKeyDown(e) {
    if (e.key === 'Escape') {
        hideSuggestions();
        searchInput.blur();
    } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        const firstSuggestion = suggestionsContainer.querySelector('.suggestion-item');
        if (firstSuggestion) {
            firstSuggestion.focus();
        }
    }
}

// Limpiar búsqueda
function clearSearch() {
    searchInput.value = '';
    searchInput.focus();
    clearBtn.style.display = 'none';
    hideSuggestions();
    hideResults();
}

// Ocultar resultados
function hideResults() {
    resultsContainer.style.display = 'none';
    noResults.style.display = 'none';
    resultsList.innerHTML = '';
}

// Mostrar carga
function showLoading() {
    loading.style.display = 'block';
}

// Ocultar carga
function hideLoading() {
    loading.style.display = 'none';
}

// Mostrar error
function showError(message) {
    resultsContainer.style.display = 'block';
    noResults.style.display = 'block';
    noResults.innerHTML = `
        <p>${escapeHtml(message)}</p>
    `;
}

// Manejar "Me siento con suerte"
async function handleLucky() {
    const query = searchInput.value.trim();
    
    if (!query) {
        return;
    }
    
    try {
        const data = await search(query);
        if (data.results && data.results.length > 0) {
            // Ir al primer resultado
            window.open(data.results[0].url, '_blank');
        } else {
            alert('No se encontraron resultados para tu búsqueda.');
        }
    } catch (error) {
        console.error('Error en búsqueda:', error);
        alert('Error al realizar la búsqueda. Por favor, intenta de nuevo.');
    }
}

// Mostrar modal de estadísticas
async function showStatsModal() {
    statsModal.style.display = 'flex';
    const statsContent = document.getElementById('stats-content');
    statsContent.innerHTML = '<div class="stats-loading">Cargando estadísticas...</div>';
    
    try {
        const isFlask = API_BASE_URL.includes(':5000') || window.location.origin.includes(':5000');
        const endpoint = isFlask ? '/api/stats' : '/stats';
        const response = await fetch(`${API_BASE_URL}${endpoint}`);
        if (!response.ok) {
            throw new Error('Error al cargar estadísticas');
        }
        
        const stats = await response.json();
        displayStats(stats);
    } catch (error) {
        console.error('Error cargando estadísticas:', error);
        statsContent.innerHTML = '<p>Error al cargar las estadísticas.</p>';
    }
}

// Mostrar estadísticas
function displayStats(stats) {
    const statsContent = document.getElementById('stats-content');
    
    statsContent.innerHTML = `
        <div class="stat-item">
            <div class="stat-label">Páginas Indexadas</div>
            <div class="stat-value">${stats.total_pages || 0}</div>
        </div>
        <div class="stat-item">
            <div class="stat-label">Términos Únicos</div>
            <div class="stat-value">${stats.total_terms || 0}</div>
        </div>
        <div class="stat-item">
            <div class="stat-label">Dominios</div>
            <div class="stat-value">${stats.total_domains || 0}</div>
        </div>
        <div class="stat-item">
            <div class="stat-label">Última Actualización</div>
            <div class="stat-value" style="font-size: 14px;">${stats.last_update || 'N/A'}</div>
        </div>
    `;
}

// Ocultar modal de estadísticas
function hideStatsModal() {
    statsModal.style.display = 'none';
}

// Mostrar modal de acerca de
function showAboutModal() {
    aboutModal.style.display = 'flex';
}

// Ocultar modal de acerca de
function hideAboutModal() {
    aboutModal.style.display = 'none';
}

// Escapar HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
