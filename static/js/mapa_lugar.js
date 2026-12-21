/* Mapa del lugar (paso 1 de la ficha) · equipo B.
   Tocar el mapa, arrastrar la marca, buscar un sector o usar la ubicación del celular llena los campos
   de latitud y longitud. Mapas de OpenStreetMap con Leaflet (gratis). Sin Leaflet, quedan los campos a mano. */
(function () {
    'use strict';
    document.addEventListener('DOMContentLoaded', function () {
        var caja = document.querySelector('[data-mapa-lugar]');
        if (!caja || !window.L) { return; }
        caja.querySelector('[data-mapa-interactivo]').hidden = false;
        iniciarMapaDelLugar(caja);
    });

    function iniciarMapaDelLugar(caja) {
        var campoLatitud = document.getElementById('id_latitud_lugar');
        var campoLongitud = document.getElementById('id_longitud_lugar');
        var campoComuna = document.getElementById('id_comuna');
        var estado = caja.querySelector('[data-mapa-estado]');
        var botonQuitar = caja.querySelector('[data-mapa-quitar]');
        var cajaResultados = caja.querySelector('[data-mapa-resultados]');
        var textoBusqueda = document.getElementById('mapa-buscar');
        var marca = null;

        // OpenStreetMap bloquea (error 403) los pedidos que no dicen desde qué sitio vienen, y Django por
        // seguridad no lo envía a otros sitios. Para el mapa y la búsqueda se envía solo el dominio, sin la página.
        var REFERER = 'strict-origin-when-cross-origin';

        // Al abrir, se ve la Provincia del Biobío completa.
        var mapa = L.map(caja.querySelector('[data-mapa]'), { scrollWheelZoom: false }).setView([-37.45, -72.1], 9);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            referrerPolicy: REFERER,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        }).addTo(mapa);

        function marcar(latitud, longitud, acercar) {
            latitud = Number(latitud);
            longitud = Number(longitud);
            if (!marca) {
                marca = L.marker([latitud, longitud], { draggable: true, title: 'Tu lugar' }).addTo(mapa);
                marca.on('dragend', function () {
                    var punto = marca.getLatLng();
                    marcar(punto.lat, punto.lng, false);
                });
            } else {
                marca.setLatLng([latitud, longitud]);
            }
            campoLatitud.value = latitud.toFixed(6);
            campoLongitud.value = longitud.toFixed(6);
            if (acercar) { mapa.setView([latitud, longitud], Math.max(mapa.getZoom(), 15)); }
            estado.textContent = '✔ Tu lugar quedó marcado. Si no es el punto exacto, arrastra la marca. No olvides guardar.';
            estado.className = 'mapa-estado marcado';
            botonQuitar.hidden = false;
        }

        function quitarMarca() {
            if (marca) { mapa.removeLayer(marca); marca = null; }
            campoLatitud.value = '';
            campoLongitud.value = '';
            estado.textContent = 'Todavía no marcas tu lugar en el mapa.';
            estado.className = 'mapa-estado';
            botonQuitar.hidden = true;
        }

        // Busca en OpenStreetMap, solo dentro de la Provincia del Biobío.
        function buscarEnElMapa(texto, alTerminar) {
            var direccion = 'https://nominatim.openstreetmap.org/search?format=jsonv2&countrycodes=cl&accept-language=es'
                + '&limit=5&bounded=1&viewbox=-73.3,-36.5,-70.8,-38.6&q=' + encodeURIComponent(texto);
            fetch(direccion, { referrerPolicy: REFERER }).then(function (r) { return r.json(); })
                .then(alTerminar)
                .catch(function () { alTerminar(null); });
        }

        function mostrarResultados(resultados) {
            cajaResultados.innerHTML = '';
            if (!resultados || !resultados.length) {
                cajaResultados.innerHTML = '<p class="msg">No encontramos ese lugar. Prueba con el nombre del sector o del pueblo, o búscalo moviendo el mapa.</p>';
                return;
            }
            var lista = document.createElement('ul');
            lista.className = 'mapa-resultados';
            resultados.forEach(function (r) {
                var boton = document.createElement('button');
                boton.type = 'button';
                boton.className = 'btn b-line b-pill';
                boton.textContent = r.display_name;
                boton.addEventListener('click', function () {
                    cajaResultados.innerHTML = '';
                    mapa.setView([r.lat, r.lon], 15);
                    estado.textContent = 'Ahora toca el mapa justo donde está tu lugar.';
                    estado.className = 'mapa-estado';
                });
                var item = document.createElement('li');
                item.appendChild(boton);
                lista.appendChild(item);
            });
            var titulo = document.createElement('p');
            titulo.style.margin = '0';
            titulo.textContent = 'Elige el que corresponde:';
            cajaResultados.appendChild(titulo);
            cajaResultados.appendChild(lista);
        }

        function buscar() {
            var texto = textoBusqueda.value.trim();
            if (!texto) { textoBusqueda.focus(); return; }
            cajaResultados.innerHTML = '<p class="ayuda">Buscando…</p>';
            buscarEnElMapa(texto, mostrarResultados);
        }

        // Si todavía no hay marca, el mapa se acerca a la comuna elegida.
        function acercarALaComuna() {
            if (marca || !campoComuna || !campoComuna.value) { return; }
            var nombre = campoComuna.options[campoComuna.selectedIndex].text;
            buscarEnElMapa(nombre + ', Biobío', function (r) {
                if (r && r.length && !marca) { mapa.setView([r[0].lat, r[0].lon], 12); }
            });
        }

        mapa.on('click', function (e) { marcar(e.latlng.lat, e.latlng.lng, false); });
        botonQuitar.addEventListener('click', quitarMarca);
        caja.querySelector('[data-mapa-buscar]').addEventListener('click', buscar);
        textoBusqueda.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') { e.preventDefault(); buscar(); }  // Enter busca, no envía el formulario
        });
        if (campoComuna) { campoComuna.addEventListener('change', acercarALaComuna); }

        // Si escribe las coordenadas a mano, la marca se mueve.
        [campoLatitud, campoLongitud].forEach(function (campo) {
            campo.addEventListener('change', function () {
                var latitud = parseFloat(campoLatitud.value.replace(',', '.'));
                var longitud = parseFloat(campoLongitud.value.replace(',', '.'));
                if (!isNaN(latitud) && !isNaN(longitud)) { marcar(latitud, longitud, true); }
            });
        });

        // Usar la ubicación del celular (sirve cuando la persona está en su lugar).
        var botonUbicacion = caja.querySelector('[data-mapa-mi-ubicacion]');
        if (!navigator.geolocation) {
            botonUbicacion.hidden = true;
        } else {
            botonUbicacion.addEventListener('click', function () {
                estado.textContent = 'Buscando tu ubicación… Si el navegador pregunta, aprieta "Permitir".';
                estado.className = 'mapa-estado';
                navigator.geolocation.getCurrentPosition(
                    function (posicion) { marcar(posicion.coords.latitude, posicion.coords.longitude, true); },
                    function () {
                        estado.textContent = 'No pudimos saber tu ubicación. Revisa que el navegador tenga permiso, o toca tu lugar en el mapa.';
                        estado.className = 'mapa-estado';
                    },
                    { enableHighAccuracy: true, timeout: 15000 }
                );
            });
        }

        // Al abrir: si el lugar ya tenía coordenadas, se muestra la marca; si no, se acerca a la comuna.
        var latitudGuardada = parseFloat((campoLatitud.value || '').replace(',', '.'));
        var longitudGuardada = parseFloat((campoLongitud.value || '').replace(',', '.'));
        if (!isNaN(latitudGuardada) && !isNaN(longitudGuardada)) {
            marcar(latitudGuardada, longitudGuardada, true);
            estado.textContent = '✔ Tu lugar está marcado en el mapa. Para cambiarlo, toca otro punto o arrastra la marca.';
        } else {
            quitarMarca();
            acercarALaComuna();
        }
    }
})();
