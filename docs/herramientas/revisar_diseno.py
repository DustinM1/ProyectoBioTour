"""Revisión automática del diseño con Playwright (docs/DESIGN.md, sección 6).

Toma capturas de cada página en computador y celular, en tema claro y oscuro,
y avisa de problemas que se ven a simple vista:
  - la página es más ancha que la pantalla (aparece barra horizontal),
  - texto en MAYÚSCULAS por estilo (señal de "hecho con IA"),
  - contraste de texto bajo 4,5 (bajo 3 en textos grandes),
  - botones o enlaces sueltos de menos de 44 px de alto,
  - imágenes que no cargan y errores de JavaScript.

Uso (con el servidor corriendo y los datos de cargar_datos_ejemplo y cargar_demo):
    pip install playwright
    playwright install chromium
    python docs/herramientas/revisar_diseno.py            # todo
    python docs/herramientas/revisar_diseno.py --rapido   # solo computador y tema claro

Las capturas quedan en la carpeta capturas_diseno/ (no se sube a GitHub).
"""
import argparse
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
SALIDA = pathlib.Path("capturas_diseno")

# (cuenta, clave, páginas). Cuenta None = sin sesión.
RECORRIDO = [
    (None, None, ["/", "/buscar/", "/buscar/?que=zzz", "/lugar/1/", "/postula-tu-pyme/", "/cuentas/ingresar/",
                  "/cuentas/registro/", "/terminos/viajeros/"]),
    ("camila@correo.cl", "BioTour.Demo2026", ["/reservas/mis-reservas/", "/lugar/1/", "/reservas/nueva/unidad/1/"]),
    ("pilar@nativo.cl", "BioTour.Demo2026", ["/emprendedor/", "/mi-plan/"]),
    ("administradora@ejemplo.cl", "Ejemplo.2026", ["/panel/", "/panel/postulaciones/", "/panel/postulaciones/1/",
                                                   "/panel/cuentas/", "/panel/suscripciones/", "/panel/suscripciones/videos/",
                                                   "/panel/contenido/banners/", "/panel/terminos/", "/panel/historial/"]),
]

REVISION_JS = r"""
() => {
  const problemas = [];
  const ancho = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > ancho + 1) problemas.push(`más ancha que la pantalla: ${document.documentElement.scrollWidth}px de ${ancho}px`);

  function rgb(c) { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : null; }
  function lum([r, g, b]) { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); }
  function fondo(el) {
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none' && !s.backgroundImage.startsWith('linear-gradient')) return null;  // sobre foto: no se puede medir
      const c = rgb(s.backgroundColor);
      if (c && (c.length < 4 || c[3] > 0.9)) return c;
    }
    return [255, 255, 255];
  }
  const vistos = new Set();
  for (const el of document.querySelectorAll('body *')) {
    const s = getComputedStyle(el);
    if (s.visibility === 'hidden' || s.display === 'none' || el.closest('[hidden]')) continue;
    const texto = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
    if (!texto || texto.length < 2) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const corto = texto.slice(0, 40);
    if (s.textTransform === 'uppercase') problemas.push(`mayúsculas por estilo: "${corto}"`);
    const tam = parseFloat(s.fontSize);
    if (tam < 15.5 && !el.closest('code')) problemas.push(`letra de ${tam}px: "${corto}"`);
    const bg = fondo(el); const fg = rgb(s.color);
    if (bg && fg) {
      const a = lum(fg), b = lum(bg); const c = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const grande = tam >= 24 || (tam >= 18.6 && parseInt(s.fontWeight) >= 700);
      const clave = s.color + s.backgroundColor + el.tagName;
      if (c < (grande ? 3 : 4.5) && !vistos.has(clave)) { vistos.add(clave); problemas.push(`contraste ${c.toFixed(2)}: "${corto}"`); }
    }
  }
  for (const el of document.querySelectorAll('button, .btn, input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, nav a, .menu a')) {
    const r = el.getBoundingClientRect();
    if (r.width && r.height && r.height < 43.5 && !el.closest('[hidden]')) problemas.push(`zona para tocar de ${Math.round(r.height)}px: "${(el.textContent || el.name || '').trim().slice(0, 30)}"`);
  }
  for (const img of document.images) if (img.complete && img.naturalWidth === 0) problemas.push(`imagen que no carga: ${img.src}`);
  return problemas;
}
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rapido", action="store_true")
    parser.add_argument("--base", default=BASE)
    args = parser.parse_args()
    SALIDA.mkdir(exist_ok=True)
    pantallas = [("computador", 1366, 900)] + ([] if args.rapido else [("celular", 390, 844)])
    temas = ["light"] + ([] if args.rapido else ["dark"])
    total = 0
    resumen = {}
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        for cuenta, clave, paginas in RECORRIDO:
            for nombre_pantalla, ancho, alto in pantallas:
                for tema in temas:
                    contexto = navegador.new_context(viewport={"width": ancho, "height": alto})
                    contexto.add_init_script(f"try{{localStorage.setItem('biotour_tema','{tema}')}}catch(e){{}}")
                    pagina = contexto.new_page()
                    errores_js = []
                    pagina.on("pageerror", lambda e: errores_js.append(str(e)))
                    if cuenta:
                        pagina.goto(args.base + "/cuentas/ingresar/")
                        pagina.fill("input[name=username]", cuenta)
                        pagina.fill("input[name=password]", clave)
                        pagina.click("form.box button[type=submit]")
                        pagina.wait_for_load_state()
                    for ruta in paginas:
                        pagina.goto(args.base + ruta)
                        pagina.wait_for_timeout(350)
                        problemas = pagina.evaluate(REVISION_JS) + [f"error de JavaScript: {e}" for e in errores_js]
                        errores_js.clear()
                        nombre = re.sub(r"[^a-z0-9]+", "_", f"{cuenta or 'anonimo'}{ruta}").strip("_")
                        archivo = SALIDA / f"{nombre}__{nombre_pantalla}_{tema}.png"
                        pagina.screenshot(path=str(archivo), full_page=True)
                        clave_res = f"{ruta} ({cuenta or 'sin sesión'}, {nombre_pantalla}, {tema})"
                        resumen[clave_res] = sorted(set(problemas))
                        total += len(set(problemas))
                    contexto.close()
        navegador.close()
    for pagina_y_modo, problemas in resumen.items():
        estado = "bien" if not problemas else f"{len(problemas)} aviso(s)"
        print(f"{estado:12s} {pagina_y_modo}")
        for problema in problemas:
            print("             -", problema)
    (SALIDA / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nCapturas en {SALIDA}/. Avisos en total: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
