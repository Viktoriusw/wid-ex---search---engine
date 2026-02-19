# Widex - Interfaz Web

Interfaz web del motor de búsqueda Widex, inspirada en Google.

## Estructura

```
web/
├── index.html          # Página principal
├── static/
│   ├── css/
│   │   └── style.css  # Estilos
│   └── js/
│       └── app.js      # Lógica de la aplicación
└── README.md          # Este archivo
```

## Características

- **Diseño minimalista**: Inspirado en Google
- **Búsqueda en tiempo real**: Integración con la API REST
- **Autocompletado**: Sugerencias mientras escribes
- **Resultados destacados**: Muestra título, URL, snippet y score de relevancia
- **Estadísticas**: Modal con información del motor de búsqueda
- **Responsive**: Adaptado para móviles y tablets

## Uso

El sitio web se sirve automáticamente desde la API cuando accedes a `http://localhost:8000/`.

### Desarrollo

Para modificar el sitio web:

1. Edita `index.html` para cambiar la estructura
2. Edita `static/css/style.css` para cambiar los estilos
3. Edita `static/js/app.js` para cambiar la funcionalidad

### Configuración de la API

Por defecto, el JavaScript se conecta a `http://localhost:8000`. Si tu API está en otro puerto o dominio, modifica la constante `API_BASE_URL` en `static/js/app.js`.

## Funcionalidades

### Búsqueda
- Escribe tu consulta y presiona Enter o haz clic en "Buscar con Widex"
- Los resultados se muestran con título, URL, snippet y score de relevancia

### Autocompletado
- Mientras escribes, aparecen sugerencias basadas en términos indexados
- Haz clic en una sugerencia para buscar directamente

### "Me siento con suerte"
- Abre directamente el primer resultado de la búsqueda

### Estadísticas
- Haz clic en "Estadísticas" en el header para ver información del motor

## Personalización

### Cambiar colores

Edita las variables CSS en `static/css/style.css`:

```css
:root {
    --primary-color: #4285f4;
    --text-color: #202124;
    /* ... más variables */
}
```

### Cambiar logo

Reemplaza el texto "Widex" en `index.html` o agrega una imagen:

```html
<img src="static/logo.png" alt="Widex" class="logo-img">
```

## Notas

- El sitio requiere que la API esté ejecutándose en `http://localhost:8000`
- Asegúrate de que CORS esté habilitado en la API (ya está configurado por defecto)
- Los archivos estáticos se sirven desde `/static/`
