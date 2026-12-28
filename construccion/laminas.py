# TCEOS Sans: genera las láminas del README (imagenes/*.png) en claro y oscuro.
# Uso: python3 construccion/laminas.py
# Necesita fonttools, scipy y brotli (como fuente.py) y Chrome o Chromium en modo sin cabeza.
# El navegador se busca en la variable CHROME, luego en ~/.cache/ms-playwright y en el PATH.
# Las capturas de la web están en capturas/ y no se tocan: esta orden solo escribe imagenes/.
import glob, math, os, pathlib, shutil, subprocess, sys, tempfile
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import fuente  # noqa: E402  (construccion/fuente.py: letras, pesos y constantes de la fuente)

SALIDA = RAIZ / 'imagenes'
ANCHO = 1200            # ancho de cada lámina en px CSS; el PNG sale con escala 2
MARGEN = 72             # margen lateral común a todas las láminas
UTIL = ANCHO - 2 * MARGEN
TEMAS = {
    'claro':  dict(fondo='#ecebe6', tinta='#1a1b1e', apagado='#5d6068', acento='#1f3fe0', linea='rgba(26,27,30,.18)'),
    'oscuro': dict(fondo='#14161a', tinta='#e8e5dc', apagado='#9a9ca5', acento='#86bdff', linea='rgba(232,229,220,.2)'),
}


def woff2(peso):
    return (RAIZ / 'woff2' / f'tceos-sans-{peso}.woff2').as_uri()


def css_base(tema):
    t = TEMAS[tema]
    caras = ''.join(
        f'@font-face{{font-family:"TCEOS Sans";src:url("{woff2(p)}") format("woff2");font-weight:{p};}}'
        for p in (400, 500, 600))
    return caras + f"""
:root{{--fondo:{t['fondo']};--tinta:{t['tinta']};--apagado:{t['apagado']};--acento:{t['acento']};--linea:{t['linea']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;background:var(--fondo)}}
body{{width:{ANCHO}px;font-family:"TCEOS Sans","Helvetica Neue",Arial,sans-serif;color:var(--tinta);-webkit-font-smoothing:antialiased}}
.lam{{width:{ANCHO}px;position:relative;overflow:hidden;background:var(--fondo);padding:56px {MARGEN}px 64px}}
.cabe{{display:flex;justify-content:space-between;align-items:baseline;font-size:30px;font-weight:500;color:var(--apagado);
      border-top:3px solid var(--tinta);padding-top:18px;margin-bottom:44px;letter-spacing:.01em}}
.cabe b{{font-weight:600;color:var(--tinta)}}
.nw{{white-space:nowrap}}
.pie{{font-size:28px;color:var(--apagado);margin-top:40px;line-height:1.35}}
"""


def pagina(tema, alto, cuerpo, guion=''):
    return (f'<!doctype html><html lang="es"><meta charset="utf-8"><title>TCEOS Sans</title>'
            f'<style>{css_base(tema)}.lam{{height:{alto}px}}</style>'
            f'<body><div class="lam">{cuerpo}</div>'
            f'<script>{guion}</script></body></html>')


def cabe(izq, der):
    return f'<div class="cabe"><span>{izq}</span><span>{der}</span></div>'


# ---------- datos de construccion/fuente.py ----------

def datos_s():
    """Contornos de la S en cada peso y su línea central, sacados de fuente.letras()."""
    espia, original = [], fuente.G.trazo

    def trazo(self, pts, ini=None, fin=None, cerrado=False, afina=(1, 1), V=None, H=None):
        espia.append((self, pts, V))
        return original(self, pts, ini, fin, cerrado, afina, V, H)

    fuente.G.trazo = trazo
    try:
        pesos, linea = {}, None
        for peso, (nombre, V, H) in fuente.PESOS.items():
            espia.clear()
            letra = fuente.letras(V, H)
            pesos[peso] = (nombre, letra['S'][0].c)
            # La S es la única llamada de ese() con altura CAP y el trazo de capital (V + 6, como en letras()).
            llamadas = [p for s, p, Vt in espia
                        if Vt == V + 6 and abs(p[0][1] - (fuente.CAP / 2 + fuente.CAP * .13)) < 1e-6]
            assert len(llamadas) == 1, 'no encuentro la línea central de la S'
            if linea is None:
                linea = llamadas[0]
    finally:
        fuente.G.trazo = original
    return pesos, linea


def curvas_linea(pts):
    """Curvas de la línea central de trazo() en fuente.py, sin recortar los extremos."""
    segs = []
    for a, b in zip(pts, pts[1:]):
        (x0, y0, d0), (x1, y1, d1) = a[:3], b[:3]
        k = a[3] if len(a) > 3 else fuente.K
        dx, dy = x1 - x0, y1 - y0

        def man(x, y, d, sg):
            if d == 'h': return (x + sg * k * dx, y)
            if d == 'v': return (x, y + sg * k * dy)
            L = math.hypot(*d); f = math.hypot(dx, dy) * .36 / L
            return (x + sg * d[0] * f, y + sg * d[1] * f)
        if d0 == d1 and ((d0 == 'v' and x0 == x1) or (d0 == 'h' and y0 == y1)):
            segs.append(((x0, y0), None, None, (x1, y1)))
        else:
            segs.append(((x0, y0), man(x0, y0, d0, 1), man(x1, y1, d1, -1), (x1, y1)))
    return segs


def pts_s(linea):
    """Puntos de la línea central con su posición (x, y) en unidades de fuente."""
    return [(p[0], p[1]) for p in linea]


# ---------- láminas ----------

def lamina_cabecera(tema):
    cuerpo = (
        '<div class="cabe"><span><b>TCEOS LABS</b></span><span>Tipografía · 400 · 500 · 600</span></div>'
        '<div class="nw"><span id="t1" style="font-weight:600;line-height:.8;display:inline-block;margin-left:-8px">TCEOS</span></div>'
        '<div class="nw" style="margin-top:18px"><span id="t2" style="font-weight:500;line-height:.8;color:var(--acento);display:inline-block;margin-left:-8px">Sans</span></div>'
        '<div style="border-top:3px solid var(--tinta);margin-top:48px;padding-top:22px;display:flex;justify-content:space-between;font-size:34px;color:var(--apagado)">'
        '<span>Tipografía de TCEOS LABS</span><span>400 · 500 · 600</span></div>')
    guion = ("Promise.all([document.fonts.load('600 100px \"TCEOS Sans\"'),document.fonts.load('500 100px \"TCEOS Sans\"')])"
             ".then(function(){var a=document.getElementById('t1'),b=document.getElementById('t2');"
             "a.style.fontSize='100px';var w=a.getBoundingClientRect().width;var s=100*" + str(UTIL) + "/w;"
             "a.style.fontSize=s+'px';b.style.fontSize=s+'px';});")
    return pagina(tema, 820, cuerpo, guion)


def lamina_idea(tema, pesos, linea):
    # Caja común de los tres contornos y de la línea central, en unidades de fuente.
    xs, ys = [], []
    for _, contornos in pesos.values():
        for c in contornos:
            for o in c:
                for p in o[1:]:
                    xs.append(p[0]); ys.append(p[1])
    for p in linea:
        xs.append(p[0]); ys.append(p[1])
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    alto_svg, margen = 600, 16
    s = (alto_svg - 2 * margen) / (y1 - y0)
    ancho_svg = (x1 - x0) * s + 2 * margen

    def p(q):
        return f'{(q[0] - x0) * s + margen:.1f} {(y1 - q[1]) * s + margen:.1f}'

    def ruta(contornos):
        d = []
        for c in contornos:
            for o in c:
                if o[0] == 'M': d.append('M ' + p(o[1]))
                elif o[0] == 'L': d.append('L ' + p(o[1]))
                else: d.append('C ' + ' '.join(p(q) for q in o[1:]))
            d.append('Z')
        return ' '.join(d)

    segs = curvas_linea(linea)
    d = f'M {p(segs[0][0])} '
    for ini, c1, c2, fin in segs:
        d += f'L {p(fin)} ' if c1 is None else f'C {p(c1)} {p(c2)} {p(fin)} '
    puntos = ''.join(f'<circle cx="{p(q).split()[0]}" cy="{p(q).split()[1]}" r="7" fill="var(--acento)"/>' for q in pts_s(linea))
    # 600 fuera, 500 dentro, 400 relleno sólido: el grosor crece alrededor de la misma línea.
    capas = (
        f'<path d="{ruta(pesos[600][1])}" fill="var(--acento)" fill-opacity=".13" stroke="var(--acento)" stroke-width="2.5" fill-rule="nonzero"/>'
        f'<path d="{ruta(pesos[500][1])}" fill="var(--acento)" fill-opacity=".32" stroke="var(--acento)" stroke-width="2.5" fill-rule="nonzero"/>'
        f'<path d="{ruta(pesos[400][1])}" fill="var(--tinta)" fill-rule="nonzero"/>'
        f'<path d="{d}" fill="none" stroke="var(--fondo)" stroke-width="3" stroke-dasharray="10 8"/>'
        f'{puntos}')
    svg = (f'<svg width="{ancho_svg:.0f}" height="{alto_svg}" viewBox="0 0 {ancho_svg:.0f} {alto_svg}" role="img" '
           f'aria-label="La S con su línea central y los contornos de los pesos 400, 500 y 600">{capas}</svg>')
    n400, n500, n600 = pesos[400][0], pesos[500][0], pesos[600][0]
    leyenda = (
        '<div style="display:flex;flex-direction:column;gap:22px;font-size:32px">'
        '<div style="display:flex;align-items:center;gap:18px"><svg width="64" height="26"><line x1="0" y1="13" x2="64" y2="13" stroke="var(--tinta)" stroke-width="3" stroke-dasharray="10 8"/></svg>Línea central</div>'
        '<div style="display:flex;align-items:center;gap:18px"><span style="width:64px;height:26px;background:var(--tinta)"></span>400 · Regular</div>'
        '<div style="display:flex;align-items:center;gap:18px"><span style="width:64px;height:26px;background:var(--acento);opacity:.32"></span>500 · Medium</div>'
        '<div style="display:flex;align-items:center;gap:18px"><span style="width:64px;height:26px;background:var(--acento);opacity:.13"></span>600 · SemiBold</div>'
        '</div>')
    cuerpo = (
        cabe('<b>02</b>&nbsp;&nbsp;Una línea y tres grosores', 'La S de fuente.py') +
        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:56px">'
        f'<div style="flex:0 0 {ancho_svg:.0f}px">{svg}</div>'
        f'<div style="flex:1;display:flex;flex-direction:column;gap:40px">'
        f'<p style="margin:0;font-size:36px;line-height:1.25;font-weight:500">Cada letra se define por la línea central de sus trazos. El peso decide cuánto engorda a cada lado.</p>'
        f'{leyenda}</div></div>'
        '<div class="pie">Grosor vertical / horizontal: 400 → 86 / 74 · 500 → 105 / 89 · 600 → 126 / 105</div>')
    return pagina(tema, 1000, cuerpo)


def lamina_pesos(tema):
    frase = 'Preferimos probarlo'
    filas = ''.join(
        f'<div style="display:flex;align-items:center;gap:40px;padding:38px 0;border-top:2px solid var(--linea)">'
        f'<div style="flex:0 0 250px;line-height:1.1"><div style="font-size:52px;font-weight:{p}">{p}</div>'
        f'<div style="font-size:30px;color:var(--apagado);margin-top:6px">{nombre}</div></div>'
        f'<div class="nw grupo" style="font-weight:{p};line-height:1">{frase}</div></div>'
        for p, nombre in ((400, 'Regular'), (500, 'Medium'), (600, 'SemiBold')))
    guion = ("Promise.all([400,500,600].map(function(p){return document.fonts.load(p+' 100px \"TCEOS Sans\"')}))"
             ".then(function(){var els=[].slice.call(document.querySelectorAll('.grupo'));"
             "var tam=Math.min.apply(null,els.map(function(e){e.style.fontSize='100px';return 100*" + str(UTIL - 290) +
             "/e.getBoundingClientRect().width;}));els.forEach(function(e){e.style.fontSize=tam+'px';});});")
    cuerpo = (cabe('<b>03</b>&nbsp;&nbsp;Pesos', 'La misma frase, en los tres pesos') +
              f'<div>{filas}</div>'
              '<div class="pie" style="border-top:2px solid var(--linea);padding-top:30px">Pesos 400, 500 y 600. Cada uno con su propio grosor, el mismo tamaño y el mismo ritmo.</div>')
    return pagina(tema, 900, cuerpo, guion)


def lamina_glifos(tema):
    ttf = str(RAIZ / 'ttf' / 'tceos-sans-600.ttf')
    fuente_ttf = TTFont(ttf)
    gs, cmap, hmtx = fuente_ttf.getGlyphSet(), fuente_ttf.getBestCmap(), fuente_ttf['hmtx']
    s = .5                                       # px por unidad de fuente
    base, alto_svg = 430, 620
    ancho_a = hmtx[cmap[ord('A')]][0]
    trazos = {}
    for nombre in (cmap[ord('A')], cmap[ord('g')]):
        pen = SVGPathPen(gs); gs[nombre].draw(pen); trazos[nombre] = pen.getCommands()
    cabezas = [('altura de mayúscula · 712', fuente.CAP), ('altura de x · 528', fuente.X), ('línea base · 0', 0)]
    lineas = ''.join(
        f'<line x1="0" y1="{base - v * s:.1f}" x2="{UTIL}" y2="{base - v * s:.1f}" stroke="var(--acento)" stroke-width="2.5"/>'
        f'<text x="{UTIL}" y="{base - v * s - 14:.1f}" text-anchor="end" font-size="30" font-weight="500" fill="var(--acento)">{t}</text>'
        for t, v in cabezas)
    svg = (f'<svg width="{UTIL}" height="{alto_svg}" viewBox="0 0 {UTIL} {alto_svg}" role="img" '
           f'aria-label="Las letras Ag con las líneas de mayúscula, altura de x y línea base">{lineas}'
           f'<g transform="translate(0 {base}) scale({s} {-s})" fill="var(--tinta)">'
           f'<path d="{trazos[cmap[ord("A")]]}"/>'
           f'<path transform="translate({ancho_a} 0)" d="{trazos[cmap[ord("g")]]}"/></g></svg>')
    filas = [
        'ABCDEFGHIJKL', 'MNÑOPQRSTUVW', 'XYZÁÉÍÓÚÜÇ¿¡', 'abcdefghijkl',
        'mnñopqrstuvw', 'xyzáéíóúüçªº', '0123456789&@', '#%?!“”‘’€«»—']
    faltan = [c for f in filas for c in f if ord(c) not in cmap]
    assert not faltan, f'faltan glifos: {faltan}'
    celdas = ''.join(f'<div>{c}</div>' for f in filas for c in f)
    cuerpo = (
        cabe('<b>04</b>&nbsp;&nbsp;Glifos', 'Altura de x, mayúscula y línea base') +
        f'<div style="margin-bottom:8px">{svg}</div>'
        f'<div style="display:grid;grid-template-columns:repeat(12,1fr);border-top:2px solid var(--linea);padding-top:18px;'
        f'font-size:56px;text-align:center;line-height:92px;font-weight:400">{celdas}</div>')
    return pagina(tema, 1720, cuerpo)


def lamina_uso(tema):
    muestras = [
        ('Titular · 600', '<div class="nw" id="u1" style="font-weight:600;line-height:1;display:inline-block">Probar sin prisa</div>'),
        ('Subtítulo · 500 · 56 px', '<div style="font-size:56px;font-weight:500;line-height:1.1">Una sola familia, en tres pesos.</div>'),
        ('Párrafo · 400 · 32 px', '<div style="font-size:32px;line-height:1.45;max-width:960px">Para leer en pantalla, la misma letra sirve en titulares, menús y párrafos largos, sin cambiar de familia.</div>'),
        ('Texto pequeño · 400 · 24 px', '<div style="font-size:24px;line-height:1.5;color:var(--apagado)">El mismo diseño a 24 px. La altura de x es 0,528 em.</div>'),
    ]
    bloques = ''.join(
        f'<div style="padding:34px 0 36px;border-top:2px solid var(--linea)"><div style="font-size:28px;color:var(--apagado);margin-bottom:18px">{t}</div>{m}</div>'
        for t, m in muestras)
    guion = ("document.fonts.load('600 100px \"TCEOS Sans\"').then(function(){var e=document.getElementById('u1');"
             "e.style.fontSize='100px';var s=100*" + str(UTIL) + "/e.getBoundingClientRect().width;e.style.fontSize=s+'px';});")
    cuerpo = cabe('<b>05</b>&nbsp;&nbsp;En uso', 'De titular a texto pequeño') + bloques
    return pagina(tema, 1020, cuerpo, guion)


# Corte de la captura: la línea que separa la portada de la parte de abajo (fila 728 de 800 en la captura de 2x).
CORTE_CSS = 364


def lamina_web(tema):
    escala = UTIL / 1200
    alto = CORTE_CSS * escala
    captura = (RAIZ / 'capturas' / f'web-{tema}.png').as_uri()
    cuerpo = (
        cabe('<b>06</b>&nbsp;&nbsp;La web', 'tceoslabs.com') +
        f'<div style="width:{UTIL}px;height:{alto:.2f}px;overflow:hidden;border-radius:14px;'
        f'box-shadow:0 0 0 2px var(--linea)"><img src="{captura}" alt="" style="display:block;width:{UTIL}px;height:auto"></div>'
        '<div class="pie">Portada de tceoslabs.com: la fuente es la del texto principal.</div>')
    return pagina(tema, 640, cuerpo)


def navegador():
    candidatos = [os.environ.get('CHROME')]
    candidatos += sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome')))[::-1]
    candidatos += [shutil.which(n) for n in ('google-chrome', 'chromium', 'chromium-browser')]
    for c in candidatos:
        if c and os.path.exists(c):
            return c
    sys.exit('No encuentro Chrome o Chromium. Define la variable CHROME con su ruta.')


def foto(chrome, html, png, alto):
    cmd = [chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
           '--allow-file-access-from-files', '--force-device-scale-factor=2',
           f'--window-size={ANCHO},{alto}', '--virtual-time-budget=5000', f'--screenshot={png}',
           pathlib.Path(html).as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode or not os.path.exists(png):
        sys.exit(f'Falló la captura de {png}:\n{r.stderr[-800:]}')


def main():
    chrome = navegador()
    pesos, linea = datos_s()
    fabricas = {
        'cabecera': lamina_cabecera,
        'idea': lambda tema: lamina_idea(tema, pesos, linea),
        'pesos': lamina_pesos,
        'glifos': lamina_glifos,
        'uso': lamina_uso,
        'web': lamina_web,
    }
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, fabrica in fabricas.items():
            for tema in TEMAS:
                html = os.path.join(tmp, f'{nombre}-{tema}.html')
                codigo = fabrica(tema)
                with open(html, 'w', encoding='utf-8') as f:
                    f.write(codigo)
                alto = int(codigo.split('.lam{height:')[1].split('px')[0])
                png = SALIDA / f'{nombre}-{tema}.png'
                foto(chrome, html, str(png), alto)
                print('escrita', png)


if __name__ == '__main__':
    main()
