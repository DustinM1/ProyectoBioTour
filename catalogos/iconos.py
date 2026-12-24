"""Símbolos que la administradora puede elegir para cada categoría.

Los trazos son los mismos que dibuja static/js/biotour.js (atributo data-i).
"""

ICONOS = {
    'hike': ('Aventura y caminatas', '<circle cx="13" cy="4.5" r="1.8"/><path d="m10 21 2-6 3 3v3M9 12l2-4 4 2 2 3M8 9l-2 6"/>'),
    'leaf': ('Naturaleza', '<path d="M5 19c0-9 6-14 15-14 0 9-5 15-14 15zM5 19l8-8"/>'),
    'tree': ('Bosque', '<path d="M12 3 6 11h3l-4 6h14l-4-6h3zM12 17v4"/>'),
    'mount': ('Montaña', '<path d="m3 19 6-10 4 6 2-3 6 7z"/>'),
    'wave': ('Río, lago o piscina', '<path d="M3 9c3-2 6 2 9 0s6-2 9 0M3 15c3-2 6 2 9 0s6-2 9 0"/>'),
    'hot': ('Termas y tinajas', '<path d="M8 4c-2 3 2 4 0 7M12 4c-2 3 2 4 0 7M16 4c-2 3 2 4 0 7M4 16c3 0 3 3 8 3s5-3 8-3"/>'),
    'snow': ('Nieve', '<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/>'),
    'users': ('Familia y descanso', '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c1-3.5 3.3-5 6-5s5 1.5 6 5"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.5c2.5 0 4.2 1.4 5 4"/>'),
    'tent': ('Camping', '<path d="m3 20 9-15 9 15zM12 5v15M9 20l3-5 3 5"/>'),
    'fish': ('Pesca', '<path d="M3 12c3-5 10-6 14-1l4-3v8l-4-3c-4 5-11 4-14-1z"/><circle cx="14" cy="11" r=".7"/>'),
    'bike': ('Bicicleta', '<circle cx="6" cy="16" r="3.5"/><circle cx="18" cy="16" r="3.5"/><path d="M6 16l4-7h5l3 7M10 9 8 6H6M12 16l3-7"/>'),
    'horse': ('Cabalgatas', '<path d="M5 20v-6c0-3 2-6 6-7l2-3 1 3 4 2-1 3-3-1-1 3v6M9 20v-4"/>'),
    'boat': ('Navegación', '<path d="M3 16h18l-3 4H6zM12 3v13M12 4l6 9h-6"/>'),
    'bird': ('Aves y fauna', '<path d="M3 13c4 0 6-2 8-5 1-2 3-3 5-3l2 2h3l-3 2c0 6-4 10-10 10l2-3c-3 0-5-1-7-3z"/>'),
    'fire': ('Fogón', '<path d="M12 21c-4 0-6-3-6-6 0-4 4-6 4-10 3 2 4 4 4 6 1-1 2-2 2-4 2 2 2 5 2 8 0 3-2 6-6 6z"/>'),
    'cup': ('Gastronomía', '<path d="M5 8h12v5a6 6 0 0 1-12 0zM17 9h2a2 2 0 0 1 0 4h-2M8 3v2M12 3v2"/>'),
    'camera': ('Fotografía', '<rect x="3" y="7" width="18" height="13" rx="2"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l2-3h4l2 3"/>'),
    'sun': ('Verano', '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'),
    'star': ('Destacados', '<path d="m12 3 2.7 5.8 6.3.7-4.7 4.3 1.3 6.2L12 17l-5.6 3 1.3-6.2L3 9.5l6.3-.7z"/>'),
    'home': ('Alojamiento', '<path d="m4 11 8-7 8 7v9h-5v-6H9v6H4z"/>'),
}

OPCIONES_ICONO = [(clave, etiqueta) for clave, (etiqueta, _) in ICONOS.items()]
