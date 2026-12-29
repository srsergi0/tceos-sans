# TCEOS Sans: cada letra se define por la línea central de sus trazos; el grosor lo pone el peso.
# Uso: python3 fuente.py   ->  ../woff2/*.woff2 y ../ttf/*.ttf     (necesita fonttools, brotli y scipy)
import math, os
from scipy.optimize import brentq
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
AQUI = os.path.dirname(os.path.abspath(__file__)); SALIDA = os.path.join(AQUI, '..', 'woff2')
CAP, X, ASC, DESC, O, K = 712, 528, 734, -206, 10, .645   # K: qué tan cuadradas son las curvas
PESOS = {400: ('Regular', 86, 74), 500: ('Medium', 105, 89), 600: ('SemiBold', 126, 105)}  # grosor vertical y horizontal

class G:
    """Una letra: contornos ya cerrados. Los llenos giran en un sentido y los huecos en el otro."""
    def __init__(s, V, H): s.V, s.H, s.c = V, H, []
    def poli(s, *p):
        a = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        p = list(p) if a < 0 else list(p)[::-1]; s.c.append([('M', p[0])] + [('L', q) for q in p[1:]]); return s
    def caja(s, x0, y0, x1, y1): return s.poli((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    def diag(s, x0, y0, x1, y1, t=None):   # trazo inclinado con cortes horizontales; x = centro
        t = t or (s.V * .55 + s.H * .45); w = t * math.hypot(1, (x1 - x0) / (y1 - y0)) / 2
        return s.poli((x0 - w, y0), (x0 + w, y0), (x1 + w, y1), (x1 - w, y1))
    def ka(s, asta, W, A, corte, t0, t1):
        """Brazo y pierna de la k: el brazo muere en el asta y la pierna en el centro del brazo."""
        xa, xb = asta - 2, W - t0 * .78; m = (xb - xa) / (A * (1 - corte)); hw = t0 * math.hypot(1, m) / 2; y = lambda x, c: A * corte + (x - xa - c) / m
        s.poli((xb - hw, A), (xb + hw, A), (xa, y(xa, hw)), (xa, y(xa, -hw)))
        px, pm = W - t1 * .62, None; ty = A * (corte + (1 - corte) * .22); tx = xa + (ty - A * corte) * m; pm = (tx - px) / ty; w = t1 * math.hypot(1, pm) / 2
        def cruce(x0): v = (x0 - xa + A * corte * m) / (m - pm); return (x0 + pm * v, v)
        return s.poli((px - w, 0), (px + w, 0), cruce(px + w), cruce(px - w))
    def trazo(s, pts, ini=None, fin=None, cerrado=False, afina=(1, 1), V=None, H=None):
        """pts: (x, y, 'h'|'v'|(dx,dy)) = punto y dirección con que pasa. ini/fin: ('y', valor) corta el remate."""
        V, H = V or s.V, H or s.H; segs = []
        P = pts + [pts[0]] if cerrado else pts
        for a, b in zip(P, P[1:]):
            (x0, y0, d0), (x1, y1, d1) = a[:3], b[:3]; k = a[3] if len(a) > 3 else K
            def man(x, y, d, sg):
                dx, dy = x1 - x0, y1 - y0
                if d == 'h': return (x + sg * k * dx, y)
                if d == 'v': return (x, y + sg * k * dy)
                L = math.hypot(*d); f = math.hypot(dx, dy) * .36 / L; return (x + sg * d[0] * f, y + sg * d[1] * f)
            if d0 == d1 and ((d0 == 'v' and x0 == x1) or (d0 == 'h' and y0 == y1)): segs.append(((x0, y0), None, None, (x1, y1)))
            else: segs.append(((x0, y0), man(x0, y0, d0, 1), man(x1, y1, d1, -1), (x1, y1)))
        n = len(segs)
        def centro(i, t):
            a, b, c, d = segs[i]
            if b is None: return [a[j] + (d[j] - a[j]) * t for j in (0, 1)], [d[j] - a[j] for j in (0, 1)]
            u = 1 - t; p = [u**3 * a[j] + 3*u*u*t * b[j] + 3*u*t*t * c[j] + t**3 * d[j] for j in (0, 1)]
            return p, [3*u*u * (b[j] - a[j]) + 6*u*t * (c[j] - b[j]) + 3*t*t * (d[j] - c[j]) for j in (0, 1)]
        def suave(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
        def lado(i, t, sg):
            p, d = centro(i, t); L = math.hypot(*d) or 1; tx, ty = d[0] / L, d[1] / L; m = 1
            if i == 0: m *= afina[0] + (1 - afina[0]) * suave(t)
            if i == n - 1: m *= afina[1] + (1 - afina[1]) * suave(1 - t)
            g = math.hypot(V * ty, H * tx) * m / 2 * sg; return (p[0] - ty * g, p[1] + tx * g)
        def corte(c, i, sg, t0):
            if not c: return t0
            j = 'xy'.index(c[0]); f = lambda t: lado(i, t, sg)[j] - c[1]
            try: return brentq(f, .005, .995)
            except ValueError: raise ValueError(f'el corte {c} no toca el trazo {pts}')
        def curva(sg):
            out = []
            for i in range(n):
                a = corte(ini, 0, sg, 0) if i == 0 else 0; b = corte(fin, n - 1, sg, 1) if i == n - 1 else 1
                if segs[i][1] is None and not ((i == 0 and afina[0] != 1) or (i == n - 1 and afina[1] != 1)): out.append((lado(i, a, sg), None, None, lado(i, b, sg))); continue
                N = 3; e = 1e-4
                for q in range(N):
                    u, w = a + (b - a) * q / N, a + (b - a) * (q + 1) / N; h = (w - u) / 3
                    def der(t): lo, hi = max(0, t - e), min(1, t + e); A, B = lado(i, lo, sg), lado(i, hi, sg); return [(B[j] - A[j]) / (hi - lo) for j in (0, 1)]
                    p, r, dp, dr = lado(i, u, sg), lado(i, w, sg), der(u), der(w)
                    out.append((p, (p[0] + dp[0] * h, p[1] + dp[1] * h), (r[0] - dr[0] * h, r[1] - dr[1] * h), r))
            return out
        inv = lambda c: [(d, cc, b, a) for a, b, cc, d in reversed(c)]
        orden = lambda c: [('M', c[0][0])] + [('L', d) if b is None else ('C', b, cc, d) for a, b, cc, d in c]
        area = lambda c: sum(a[0] * d[1] - d[0] * a[1] for a, _, _, d in c)
        I, D = curva(1), curva(-1)
        if cerrado:
            fuera, dentro = (I, D) if abs(area(I)) > abs(area(D)) else (D, I)
            s.c += [orden(fuera if area(fuera) < 0 else inv(fuera)), orden(dentro if area(dentro) > 0 else inv(dentro))]
        else:
            R = inv(D); junto = I + [(I[-1][3], None, None, R[0][0])] + R; s.c.append(orden(junto if area(junto) + R[-1][3][0] * I[0][0][1] - I[0][0][0] * R[-1][3][1] < 0 else inv(junto)))
        return s
    def aro(s, x0, y0, x1, y1, V=None, H=None, k=K):
        V, H = V or s.V, H or s.H; l, r, b, t, mx, my = x0 + V/2, x1 - V/2, y0 + H/2, y1 - H/2, (x0 + x1) / 2, (y0 + y1) / 2
        return s.trazo([(mx, t, 'h', k), (r, my, 'v', k), (mx, b, 'h', k), (l, my, 'v', k)], cerrado=True, V=V, H=H)
    def mueve(s, dx=0, dy=0, giro=None, esc=1):
        f = (lambda p: (giro[0] - p[0], giro[1] - p[1])) if giro else (lambda p: (p[0] * esc + dx, p[1] * esc + dy))
        s.c = [[(o[0], *map(f, o[1:])) for o in c] for c in s.c]; return s
    def mas(s, g): s.c += g.c; return s
    def limites(s):
        if hasattr(s, 'lim'): return s.lim
        xs = [p[0] for c in s.c for o in c for p in ([o[-1]])]; return min(xs), max(xs)
    def pinta(s, pen):
        for c in s.c:
            pen.moveTo(c[0][1])
            for o in c[1:]: pen.lineTo(o[1]) if o[0] == 'L' else pen.curveTo(*o[1:])
            pen.closePath()

def letras(V0, H0):
    """Devuelve {nombre: (G, lado izquierdo, lado derecho)}; None en los lados = ancho fijo."""
    f = {}; e = V0 - 86                                  # e: cuánto engorda respecto a la normal
    v, h = V0 - 3, H0 - 3; VC, HC = V0 + 6, H0 + 4       # minúsculas y mayúsculas
    g = lambda: G(v, h); C = lambda: G(VC, HC)
    REC, RED, DIA = 77 - e * .12, 50 - e * .10, 15   # aire junto a rectas, curvas y diagonales
    def pon(n, q, l, r): f[n] = (q, l, r)

    # --- minúsculas ---
    def arco(q, x0, W, alto=X, baja=0): # hombro de n, h, m
        ap = x0 + (W - x0) * .54
        return q.trazo([(x0 + v * .34, alto * .56, 'v'), (ap, alto + O - h/2, 'h'), (W - v/2, alto * .62, 'v'), (W - v/2, baja, 'v')], afina=(.5, 1))
    nW = 434 + e * .75
    pon('n', arco(g().caja(0, 0, v, X), 0, nW), REC, REC - 5)
    pon('h', arco(g().caja(0, 0, v, ASC), 0, nW), REC, REC - 5)
    pon('u', arco(g().caja(0, 0, v, X), 0, nW).mueve(giro=(nW, X)), REC - 5, REC)
    mW = 374 + e * .8; pon('m', arco(arco(g().caja(0, 0, v, X), 0, mW), mW - v, 2 * mW - v), REC, REC - 5)
    pon('r', g().caja(0, 0, v, X).trazo([(v * .34, X * .5, 'v'), (278 + e * .5, X + 4 - h/2, 'h')], afina=(.5, 1)), REC, 14)
    oW = 494 + e * .75; pon('o', g().aro(0, -O, oW, X + O), RED, RED)
    bW = 480 + e * .75
    def panza(q): # panza a la derecha de un asta
        return q.trazo([(v * .34, X * .66, 'v'), (bW * .53, X + O - h/2, 'h'), (bW - v/2, X/2, 'v'), (bW * .53, -O + h/2, 'h'), (v * .34, X * .34, 'v')], afina=(.5, .5))
    # b y d no son espejo: la b es redonda abajo y la d apoya el pie; la q termina en una colita que la p no tiene
    pon('b', g().trazo([(v * .34, X * .66, 'v'), (bW * .53, X + O - h/2, 'h'), (bW - v/2, X/2, 'v'), (bW * .51, -O + h/2, 'h'), (v/2, X * .5, 'v')], afina=(.5, 1)).caja(0, X * .5 - 2, v, ASC), REC, RED); pon('p', panza(g()).caja(0, DESC, v, X), REC, RED)
    pon('d', panza(g()).mueve(giro=(bW, X)).caja(bW - v, 0, bW, ASC), RED, REC); qu_ = panza(g()).mueve(giro=(bW, X)).trazo([(bW - v/2, X, 'v'), (bW - v/2, DESC + 104 + e * .3, 'v'), (bW + 66 + e * .2, DESC + h/2, 'h')]); qu_.lim = (0, bW); pon('q', qu_, RED, REC + 4)
    pon('g', panza(g()).mueve(giro=(bW, X)).trazo([(bW - v/2, X, 'v'), (bW - v/2, -28, 'v'), (bW * .48, DESC - 4 + h/2, 'h'), (v * .62, -30, 'v')], fin=('y', -82)), RED, REC)
    cW = 458 + e * .65
    pon('c', g().trazo([(cW - v/2, X * .5, 'v'), (cW * .525, X + O - h/2, 'h'), (v/2, X/2, 'v'), (cW * .525, -O + h/2, 'h'), (cW - v/2, X * .5, 'v')], ini=('y', X * .695), fin=('y', X * .305)), RED, 26 - e * .15)
    eW = 484 + e * .7; yb = X * .485
    pon('e', g().trazo([(eW - v/2, yb - h * .45, 'v'), (eW - v/2, yb + 14, 'v'), (eW * .505, X + O - h/2, 'h'), (v/2, X/2, 'v'), (eW * .52, -O + h/2, 'h'), (eW - v * .55, X * .42, 'v')], fin=('y', X * .262)).caja(v * .6, yb - h * .45, eW - v * .8, yb + h * .45), RED, RED - 4)
    sW = 434 + e * .75
    def ese(q, W, A, V, H, c1, c2): # s, S y $
        m = A / 2
        return q.trazo([(W - V * .56, m + A * .13, 'v'), (W * .495, A + O - H/2, 'h'), (V * .55, A * .735, 'v', .52), (W * .5, m + A * .008, (1, -.27)), (W - V/2, A * .262, 'v', .56), (W * .5, -O + H/2, 'h'), (V * .5, m - A * .13, 'v')], ini=('y', c1), fin=('y', c2), V=V, H=H)
    pon('s', ese(g(), sW, X, v * .97, h * .97, X * .72, X * .285), 32 - e * .15, 32 - e * .15)
    aW = 442 + e * .75
    pon('a', g().trazo([(v * .72, X * .56, 'v'), (aW * .47, X + O - h/2, 'h'), (aW - v/2, X * .69, 'v'), (aW - v/2, 0, 'v')], ini=('y', X * .69))
        .trazo([(aW - v * .6, X * .578, (-1, -.055)), (aW * .52, X * .578 - .055 * (aW * .48 - v * .6), (-1, -.055)), (v * .5, X * .275, 'v'), (aW * .42, -O + h/2, 'h'), (aW - v * .36, X * .35, 'v')], afina=(1, .5), H=h * .94), 34 - e * .15, REC - 6)
    ft = 118 + e * .1  # centro del asta de f y t
    pon('f', g().trazo([(ft, 0, 'v'), (ft, ASC - 128, 'v'), (ft + 142 + e * .3, ASC + 4 - h/2, 'h')]).caja(0, X - h * .95, ft + 128 + e * .3, X), 14, 8)
    pon('t', g().trazo([(ft, X + 142, 'v'), (ft, 122, 'v'), (ft + 144 + e * .3, h/2 - 5, 'h')]).caja(0, X - h * .95, ft + 140 + e * .3, X), 14, 20)
    pto = v + 10
    punto = lambda q, x, y: q.caja(x, y, x + pto, y + pto)
    pon('dotlessi', g().caja(0, 0, v, X), REC, REC); pon('i', punto(g().caja(5, 0, 5 + v, X), 0, ASC - pto), REC - 5, REC - 5); pon('l', g().trazo([(v/2, ASC, 'v'), (v/2, 116 + e * .3, 'v'), (v/2 + 118 + e * .35, h/2 - 5, 'h')]), REC, 22)
    pon('j', punto(g().trazo([(100, X, 'v'), (100, -72, 'v'), (-10, DESC - 2 + h/2, 'h')]), 100 - pto / 2, ASC - pto), -20, REC - 5)
    d = v * .55 + h * .45
    kW = 442 + e * .7; pon('k', g().caja(0, 0, v, ASC).ka(v, kW, X, .36, d * .95, d), REC, DIA)
    def uve(q, x0, W, A, t, invierte=False):
        m, c = x0 + W / 2, t * .60; dx = (m - t * .10) - (x0 + c); hw = t * math.hypot(1, dx / A) / 2
        yi = A * (1 - (m - (x0 + c + hw)) / dx) # donde se encuentran los bordes interiores
        p = [(x0 + c - hw, A), (x0 + c + hw, A), (m, yi), (x0 + W - c - hw, A), (x0 + W - c + hw, A), (m + t * .10 + hw, 0), (m - t * .10 - hw, 0)]
        return q.poli(*[(2 * m - x, A - y) for x, y in p]) if invierte else q.poli(*p)
    vW = 470 + e * .7; pon('v', uve(g(), 0, vW, X, d), DIA, DIA)
    wW = 372 + e * .7; pon('w', uve(uve(g(), 0, wW, X, d * .95), wW - d * 1.16, wW, X, d * .95), DIA + 2, DIA + 2)
    xW = 452 + e * .8; pon('x', g().diag(d * .64, 0, xW - d * .67, X, d).diag(xW - d * .64, 0, d * .67, X, d), DIA, DIA)
    m = vW / 2; pte = (vW - 2 * d * .6) / 2 / X
    pon('y', g().diag(m + d * .02, 0, d * .6, X, d).diag(m - pte * -DESC, DESC, vW - d * .6, X, d), DIA, DIA)
    zW = 420 + e * .7; dz = d * .98; pon('z', g().caja(0, 0, zW, h).caja(8, X - h, zW - 2, X).diag(dz * .74, h * .3, zW - dz * .76, X - h * .3, dz), 28, 28)

    # --- mayúsculas ---
    D = VC * .55 + HC * .45; RC, RO, RD = 77 - e * .12, 45 - e * .1, 9
    AW = 640 + e * .8; pd = (AW / 2 - D * .62) / CAP; ya = 196
    pon('A', uve(C(), 0, AW, CAP, D, True).caja(D * .75 + pd * ya, ya, AW - D * .75 - pd * ya, ya + HC * .94), RD, RD)
    def asa(q, W, y0, y1, x0=0): r = (y1 - y0) * .47; r = min(r, W * .62); return q.trazo([(VC - 1, y1 - HC/2, 'h'), (W - r, y1 - HC/2, 'h'), (W - VC/2, (y0 + y1) / 2, 'v'), (W - r, y0 + HC/2, 'h'), (VC - 1, y0 + HC/2, 'h')])
    BW = 530 + e * .6; md = CAP * .525
    pon('B', asa(asa(C(), BW - 26, md - HC/2, CAP), BW, 0, md + HC/2).caja(0, 0, VC, CAP), RC, RO - 2)
    CW = 634 + e * .5
    pon('C', C().trazo([(CW - VC * .5, CAP * .5, 'v'), (CW * .515, CAP + O - HC/2, 'h'), (VC/2, CAP/2, 'v'), (CW * .515, -O + HC/2, 'h'), (CW - VC * .5, CAP * .5, 'v')], ini=('y', CAP * .695), fin=('y', CAP * .305)), RO, 34 - e * .15)
    DW = 590 + e * .6; rd = DW * .56; pon('D', C().trazo([(VC - 1, CAP - HC/2, 'h'), (DW - rd, CAP - HC/2, 'h'), (DW - VC/2, CAP/2, 'v'), (DW - rd, HC/2, 'h'), (VC - 1, HC/2, 'h')]).caja(0, 0, VC, CAP), RC, RO)
    EW = 488 + e * .5
    pon('E', C().caja(0, 0, VC, CAP).caja(VC - 1, 0, EW, HC).caja(VC - 1, md - HC * .48, EW - 28, md + HC * .48).caja(VC - 1, CAP - HC, EW - 6, CAP), RC, 34); pon('F', C().caja(0, 0, VC, CAP).caja(VC - 1, md - HC * .62, EW - 50, md + HC * .34).caja(VC - 1, CAP - HC, EW - 16, CAP), RC, 22)
    GW = 652 + e * .5; gy = CAP * .505
    pon('G', C().trazo([(GW - VC * .56, CAP * .5, 'v'), (GW * .515, CAP + O - HC/2, 'h'), (VC/2, CAP/2, 'v'), (GW * .515, -O + HC/2, 'h'), (GW - VC/2, CAP * .36, 'v'), (GW - VC/2, gy, 'v')], ini=('y', CAP * .69)).caja(GW * .53, gy - HC, GW - VC * .3, gy), RO, RC - 12)
    HW = 574 + e * .6; pon('H', C().caja(0, 0, VC, CAP).caja(HW - VC, 0, HW, CAP).caja(VC - 1, md - HC/2, HW - VC + 3, md + HC/2), RC, RC); pon('I', C().caja(0, 0, VC, CAP), RC, RC)
    JW = 424 + e * .5; pon('J', C().trazo([(JW - VC/2, CAP, 'v'), (JW - VC/2, CAP * .29, 'v'), (JW * .49, -O + HC/2, 'h'), (VC/2, CAP * .36, 'v')], fin=('y', CAP * .29)), 26, RC - 4)
    KW = 588 + e * .8; pon('K', C().caja(0, 0, VC, CAP).ka(VC, KW, CAP, .385, D * .97, D), RC, RD - 4)
    LW = 452 + e * .5; pon('L', C().caja(0, 0, VC, CAP).caja(VC - 1, 0, LW, HC), RC, 24)
    MW = 700 + e * .9; dm = D * .96; pon('M', C().caja(0, 0, VC, CAP).caja(MW - VC, 0, MW, CAP).diag(MW/2 - dm * .08, 0, dm * .60, CAP, dm).diag(MW/2 + dm * .08, 0, MW - dm * .60, CAP, dm), RC, RC)
    NW = 584 + e * .7; pon('N', C().caja(0, 0, VC, CAP).caja(NW - VC, 0, NW, CAP).diag(NW - D * .64, 0, D * .64, CAP, D * 1.02), RC, RC)
    OW = 690 + e * .5; pon('O', C().aro(0, -O, OW, CAP + O), RO, RO); pon('Q', C().aro(0, -O, OW, CAP + O).diag(OW - 24, -34, OW * .60, 176, D), RO, RO)
    PW = 520 + e * .6; pon('P', asa(C(), PW, CAP * .41, CAP).caja(0, 0, VC, CAP), RC, 26); RW = 546 + e * .7
    pon('R', asa(C(), RW - 14, CAP * .425, CAP).caja(0, 0, VC, CAP).diag(RW - D * .5, 0, RW * .53, CAP * .47, D), RC, 18)
    SW = 556 + e * .55; pon('S', ese(C(), SW, CAP, VC, HC, CAP * .69, CAP * .315), 38 - e * .15, 38 - e * .15)
    TW = 552 + e * .6; pon('T', C().caja(0, CAP - HC, TW, CAP).caja(TW/2 - VC/2, 0, TW/2 + VC/2, CAP - HC + 3), 18, 18)
    UW = 566 + e * .6; pon('U', C().trazo([(VC/2, CAP, 'v'), (VC/2, CAP * .36, 'v'), (UW/2, -O + HC/2, 'h'), (UW - VC/2, CAP * .36, 'v'), (UW - VC/2, CAP, 'v')]), RC - 4, RC - 4)
    VW = 612 + e * .8; pon('V', uve(C(), 0, VW, CAP, D), RD, RD); WW = 474 + e * .8; pon('W', uve(uve(C(), 0, WW, CAP, D * .96), WW - D * 1.16, WW, CAP, D * .96), RD + 4, RD + 4)
    XW = 600 + e * .9; pon('X', C().diag(D * .62, 0, XW - D * .66, CAP, D).diag(XW - D * .62, 0, D * .66, CAP, D), RD, RD)
    YW = 602 + e * .8; pon('Y', C().caja(YW/2 - VC/2, 0, YW/2 + VC/2, CAP * .42).diag(YW/2 - D * .04, CAP * .36, D * .64, CAP, D).diag(YW/2 + D * .04, CAP * .36, YW - D * .64, CAP, D), RD, RD)
    ZW = 548 + e * .7; pon('Z', C().caja(0, 0, ZW, HC).caja(10, CAP - HC, ZW - 4, CAP).diag(D * .76, HC * .3, ZW - D * .8, CAP - HC * .3, D), 28, 28)

    # --- cifras: todas del mismo ancho ---
    N = lambda: G(V0 + 2, H0); n, hn = V0 + 2, H0; F = 478 + e * .5; d = n * .55 + hn * .45
    cif = lambda k, q: pon(k, q, None, 556 + e * .4)
    cif('zero', N().aro(0, -O, F, CAP + O, k=.62))
    cif('one', N().caja(160, 0, 160 + n, CAP).poli((0, CAP - 196), (0, CAP - 196 + hn), (160, CAP), (160 + n * .5, CAP), (160 + n * .5, CAP - hn * 1.35), (160, CAP - hn * 1.42)))
    cif('two', N().trazo([(n/2, CAP * .6, 'v'), (F * .5, CAP + O - hn/2, 'h'), (F - n/2 - 4, CAP * .715, 'v'), (F * .52, CAP * .335, (-1, -.86)), (n * .60, hn * .4, (-.45, -1))], ini=('y', CAP * .665)).caja(8, 0, F, hn))
    my = CAP * .525
    cif('three', N().trazo([(n/2 + 6, CAP * .6, 'v'), (F * .485, CAP + O - hn/2, 'h'), (F - n/2 - 18, CAP * .74, 'v'), (F * .47, my, 'h'), (F * .33, my, 'h')], ini=('y', CAP * .7)).trazo([(F * .33, my, 'h'), (F * .47, my, 'h'), (F - n/2, CAP * .262, 'v'), (F * .485, -O + hn/2, 'h'), (n/2, CAP * .38, 'v')], fin=('y', CAP * .29)))
    W4 = F + 22; cif('four', N().caja(W4 - 96 - n, 0, W4 - 96, CAP).caja(0, 160, W4, 160 + hn).diag(d * .60, 160 + hn * .5, W4 - 96 - d * .62, CAP, d))
    y5 = CAP * .375; cif('five', N().caja(62 + n * .5, CAP - hn, F - 26, CAP).poli((58, CAP), (58 + n * .94, CAP), (24 + n * .92, y5), (24, y5)).trazo([(26 + n * .34, CAP * .40, 'v'), (F * .5, CAP * .65 - hn/2, 'h'), (F - n/2, CAP * .322, 'v'), (F * .48, -O + hn/2, 'h'), (n/2, CAP * .34, 'v')], fin=('y', CAP * .272), afina=(.5, 1)))
    def seis(m=.60, k=.6): # el palo recto sale tangente a la panza; m = inclinación
        q = N().aro(0, -O, F, CAP * .63, k=k); yc, yt = (CAP * .63 - O) / 2, CAP * .63; a, b = F / 2, yt - yc
        px = lambda t: 3 * (1 - t) * t * t * a * (1 - k) + t**3 * a; py = lambda t: yc + 3 * (1 - t)**2 * t * k * b + 3 * (1 - t) * t * t * b + t**3 * b
        t = brentq(lambda t: (px(t + 1e-5) - px(t - 1e-5)) - m * (py(t + 1e-5) - py(t - 1e-5)), .02, .98); w = d * math.hypot(1, m) / 2; x, y = px(t) + 1.5, py(t)
        return q.diag(x + w, y, x + w + m * (CAP - y), CAP, d)
    cif('six', seis()); cif('nine', seis().mueve(giro=(F, CAP)))
    cif('seven', N().caja(0, CAP - hn, F, CAP).diag(F * .30, 0, F - d * .57, CAP - 1, d))
    cif('eight', N().aro(18, CAP * .47 , F - 18, CAP + O).aro(0, -O, F, CAP * .47 + hn))

    # --- signos ---
    s = lambda: G(V0, H0); q0 = V0 + 14; V, H = V0, H0; d = V * .55 + H * .45
    P = lambda q, x=0, y=0: q.caja(x, y, x + q0, y + q0); coma = lambda q, x=0, y=0: P(q, x, y).poli((x + q0 * .42, y + 1), (x + q0, y + 1), (x + q0 * .62, y - 104), (x + q0 * .1, y - 104))
    pon('period', P(s()), 58, 58); pon('comma', coma(s()), 58, 58); pon('colon', P(P(s()), 0, X - q0), 62, 62); pon('semicolon', P(coma(s()), 0, X - q0), 62, 62)
    pon('ellipsis', P(P(P(s()), 240 + e), 480 + 2 * e), 70, 70); pon('periodcentered', P(s(), 0, X * .5 - q0 / 2), 58, 58); pon('bullet', s().aro(0, 190, 250, 440, V=125, H=125), 60, 60)
    ex = lambda: P(s()).poli((q0/2 - V * .36, 208), (q0/2 + V * .36, 208), (q0/2 + V * .54, CAP), (q0/2 - V * .54, CAP)); pon('exclam', ex(), 76, 76); pon('exclamdown', ex().mueve(giro=(q0, X)), 76, 76)
    IW = 452 + e * .5
    qu = lambda: P(s().trazo([(V/2, CAP * .6, 'v'), (IW * .49, CAP + O - H/2, 'h'), (IW - V/2, CAP * .715, 'v'), (IW * .60, CAP * .475, (-.75, -.72)), (IW * .465, 208, 'v')], ini=('y', CAP * .68)), IW * .465 - q0 / 2); pon('question', qu(), 38, 38); pon('questiondown', qu().mueve(giro=(IW, X)), 38, 38)
    pon('hyphen', s().caja(0, 232, 262, 232 + H), 44, 44); pon('endash', s().caja(0, 232, 500, 232 + H * .92), 0, 0); pon('emdash', s().caja(0, 232, 1000, 232 + H * .92), 0, 0); pon('underscore', s().caja(0, -125, 500, -125 + H * .7), 0, 0)
    par = lambda: s().trazo([(232, ASC + 70, (-.75, -1)), (V * .47, 280, 'v'), (232, -240, (.75, -1))], ini=('y', ASC - 8), fin=('y', -158), V=V * .94, H=V * .94); pon('parenleft', par(), 52, 26); pon('parenright', par().mueve(giro=(230, ASC - 166)), 26, 52)
    cor = lambda: s().caja(0, -170, V * .9, ASC).caja(V * .9 - 3, -170, 186, -170 + H * .85).caja(V * .9 - 3, ASC - H * .85, 186, ASC); pon('bracketleft', cor(), 70, 30); pon('bracketright', cor().mueve(giro=(186, ASC - 170)), 30, 70)
    pon('slash', s().diag(d * .55, -20, 300, ASC, d * .92), 8, 8); pon('backslash', s().diag(300, -20, d * .55, ASC, d * .92), 8, 8); pon('bar', s().caja(0, -190, V * .85, ASC + 30), 90, 90)
    com = lambda x=0: s().poli((x, CAP), (x + V, CAP), (x + V * .82, CAP - 250), (x + V * .18, CAP - 250)); pon('quotesingle', com(), 52, 52); pon('quotedbl', com().mas(com(V + 66)), 52, 52)
    cie = lambda x=0: coma(s(), x, CAP - q0); abr = lambda x=0: coma(s(), 0, 0).mueve(giro=(q0 + x, CAP - 104)); sp = q0 + 52
    pon('quoteright', cie(), 40, 40); pon('quoteleft', abr(), 40, 40); pon('quotedblright', cie().mas(cie(sp)), 40, 40); pon('quotedblleft', abr().mas(abr(sp)), 40, 40)
    ang = lambda x=0: s().diag(x + 60, 78, x + 190, 262, d * .9).diag(x + 190, 254, x + 60, 438, d * .9); an = 190 + d * .56 + 170
    gR = ang().mas(ang(170)); a, b = gR.limites(); gR.mueve(-a); w = b - a; pon('guillemotright', gR, 40, 40); gL = ang().mas(ang(170)).mueve(-a).mueve(giro=(w, 516)); pon('guillemotleft', gL, 40, 40)
    cy = CAP * .5; m2 = 240; t = H * .95
    pon('plus', s().caja(0, cy - t/2 - 20, 480, cy + t/2 - 20).caja(240 - t/2, cy - 260, 240 + t/2, cy + 220), 50, 50); pon('minus', s().caja(0, cy - t/2 - 20, 480, cy + t/2 - 20), 50, 50); pon('equal', s().caja(0, cy + 48, 480, cy + 48 + t).caja(0, cy - 88 - t, 480, cy - 88), 50, 50)
    may = lambda: s().poli((0, cy + 220), (0, cy + 220 - t * 1.12), (480, cy - 20 - t * .56), (480, cy - 20 + t * .56)).poli((0, cy - 260), (0, cy - 260 + t * 1.12), (480, cy - 20 + t * .56), (480, cy - 20 - t * .56)); pon('greater', may(), 50, 50); pon('less', may().mueve(giro=(480, 2 * cy - 40)), 50, 50)
    pon('multiply', s().diag(d * .7, cy - 210, 400, cy + 170, d).diag(400, cy - 210, d * .7, cy + 170, d), 60, 60); pon('degree', s().aro(0, CAP - 290, 300, CAP + O, V=V * .8, H=H * .85), 36, 36)
    pon('numbersign', s().diag(110, 0, 210, CAP, d * .82).diag(330, 0, 430, CAP, d * .82).caja(0, 196, 510, 196 + H * .85).caja(30, 446, 540, 446 + H * .85), 20, 20)
    r5 = 268 + e * .4; mini = lambda x, y: s().aro(x, y, x + r5, y + 340, V=V * .84, H=H * .84); pon('percent', mini(0, CAP - 340 + 6).mas(mini(r5 + 226, -6)).diag(r5 - 20, 0, r5 + 246, CAP, d * .8), 36, 36)
    pon('asterisk', (lambda q: [q.poli(*[(170 + math.cos(a) * u - math.sin(a) * w, CAP - 170 + math.sin(a) * u + math.cos(a) * w) for u, w in ((0, -t * .36), (170, -t * .44), (170, t * .44), (0, t * .36))]) for a in [math.pi / 2 + i * math.tau / 5 for i in range(5)]] and q)(s()), 30, 30)
    eW2 = 560; pon('Euro', s().trazo([(eW2 - V/2, CAP * .5, 'v'), (340, CAP + O - H/2, 'h'), (60 + V/2, CAP/2, 'v'), (340, -O + H/2, 'h'), (eW2 - V/2, CAP * .5, 'v')], ini=('y', CAP * .70), fin=('y', CAP * .30)).caja(0, 400, 390, 400 + H * .82).caja(0, 258, 370, 258 + H * .82), 16, 26)
    pon('dollar', ese(s(), F, CAP, V0, H0, CAP * .69, CAP * .315).caja(F/2 - V * .36, -92, F/2 + V * .36, CAP + 92), None, 556 + e * .4)
    pon('ampersand', s().trazo([(650 + e * .5, -62, (-1, 1.02)), (232, 400, (-.72, 1)), (150, 556, 'v'), (276, CAP + O - H/2, 'h'), (398, 566, 'v'), (262, 396, (-1, -.62)), (V/2, 186, 'v'), (238, -O + H/2, 'h'), (528, 352, (.12, 1))], ini=('y', 0)), 34, 10)
    aW2 = 860; pon('at', s().trazo([(676, -138, (-1, -.30)), (aW2/2, -190 + H * .4, 'h'), (V * .4, 262, 'v'), (aW2/2, ASC - 14, 'h'), (aW2 - V * .4, 290, 'v'), (706, 78, 'h'), (606, 170, 'v'), (606, 470, 'v')], V=V * .74, H=H * .8).aro(232, 72, 606 + V * .37, 480, V=V * .78, H=H * .82), 44, 44)
    fl = lambda: s().caja(0, cy - 20 - t/2, 640, cy - 20 + t/2).diag(640 - d * .5, cy - 20 - 6, 440, cy + 200, d * .9).diag(440, cy - 240, 640 - d * .5, cy - 20 + 6, d * .9); pon('arrowright', fl(), 50, 50); pon('arrowleft', fl().mueve(giro=(640, 2 * cy - 40)), 50, 50)
    pon('copyright', s().aro(0, -O, 740, CAP + O, V=V * .7, H=H * .74).mas(C().mas(f['C'][0]).mueve(212, 186, esc=.48)), 40, 40)
    pon('ordmasculine', s().aro(0, CAP - 330, 300, CAP + O, V=V * .72, H=H * .74), 34, 34); pon('ordfeminine', G(V, H).mas(f['a'][0]).mueve(0, CAP - X * .64, esc=.64), 30, 34)
    lla = lambda: s().trazo([(236, ASC - H * .42, 'h'), (128, ASC - 130, 'v'), (128, 400, 'v'), (0, 282, 'h')], V=V * .86, H=H * .84).trazo([(0, 282, 'h'), (128, 164, 'v'), (128, -40, 'v'), (236, -170 + H * .42, 'h')], V=V * .86, H=H * .84); pon('braceleft', lla(), 30, 34); pon('braceright', lla().mueve(giro=(236, ASC - 170)), 34, 30)
    pon('asciitilde', s().trazo([(H * .5, cy - 90, (.1, 1)), (140, cy + 40, 'h'), (340, cy - 60, 'h'), (480 - H * .5, cy + 70, (.1, 1))], V=H, H=H), 50, 50); pon('asciicircum', s().poli((0, CAP - 300), (V, CAP - 300), (200, CAP - 110), (400 - V, CAP - 300), (400, CAP - 300), (200 + V * .5, CAP), (200 - V * .5, CAP)), 40, 40)
    pon('grave', s().poli((112, CAP - 156), (112 + V * .86, CAP - 156), (V * .95, CAP), (-V * .14, CAP)), 60, 60)
    pon('space', s(), None, 284); f['nbspace'] = f['space']

    # --- acentos ---
    ax = (V0 + 4); hz = X + 92
    ac = {'acute': lambda: s().poli((0, 0), (V * .86, 0), (V * .95 + 112, 156), (112 - V * .14, 156)), 'dieresis': lambda: s().caja(0, 16, ax, 16 + ax).caja(ax + 78 - e * .3, 16, 2 * ax + 78 - e * .3, 16 + ax),
          'tilde': lambda: s().trazo([(H * .36, 10, (.1, 1)), (92, 104, 'h'), (206, 60, 'h'), (298 - H * .36, 156, (.1, 1))], V=H * .8, H=H * .86), 'ring': lambda: s().aro(0, 0, 214, 200, V=V * .7, H=H * .76)}
    ac['grave'] = lambda: s().poli((112 - V * .14 + V * .14, 0), (112 + V * .86, 0), (V * .95, 156), (-V * .14, 156)); ac['circumflex'] = lambda: s().poli((0, 0), (V * .9, 0), (150, 92), (300 - V * .9, 0), (300, 0), (150 + V * .52, 156), (150 - V * .52, 156))
    def con(nombre, base, a, my):
        q, l, r = f[base]; x0, x1 = q.limites(); k = ac[a](); a0, a1 = k.limites(); cx = (x0 + x1) / 2 + ({'a': -6, 'u': 0, 'n': 6, 'A': 0}.get(base, 0)); pon(nombre, G(v, h).mas(G(v, h).mas(q)).mas(k.mueve(cx - (a0 + a1) / 2 + ({'acute': 18, 'grave': -18}.get(a, 0)), my)), l, r); f[nombre][0].lim = (x0, x1)
    for b in 'aeouyn':
        for a in ac:
            if (b == 'n') != (a == 'tilde') and not (b in 'ao' and a == 'tilde'): continue
            if a == 'ring' and b != 'a': continue
            con(b + a, b, a, hz - 20 if a != 'dieresis' else hz - 14); con(b.upper() + a, b.upper(), a, CAP + 46)
    for a in ('acute', 'grave', 'circumflex', 'dieresis'):
        con('i' + a, 'dotlessi', a, hz - 20 if a != 'dieresis' else hz - 14); con('I' + a, 'I', a, CAP + 46)
        if a in ('circumflex', 'dieresis'): f['i' + a] = (f['i' + a][0], REC + 12, REC + 12)
    for b, base in (('ccedilla', 'c'), ('Ccedilla', 'C')):
        q, l, r = f[base]; x0, x1 = q.limites(); cx = (x0 + x1) / 2; pon(b, G(v, h).mas(q).mas(s().trazo([(cx + 6, 6, 'v'), (cx + 6, -52, 'v')], V=H * .8).trazo([(cx - 20, -58, 'h'), (cx + 92, -128, 'v'), (cx - 76, -196, 'h')], V=H * .85, H=H * .7)), l, r)
    for q, _, _ in f.values():
        if not hasattr(q, 'lim') and q.c: q.lim = q.limites()
    return f

UNI = {**{c: ord(c) for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'}, **{n: 48 + i for i, n in enumerate('zero one two three four five six seven eight nine'.split())}, 'nbspace': 0xa0, 'dotlessi': 0x131}
from fontTools.agl import AGL2UV
def codigo(n): return UNI.get(n) or AGL2UV.get(n)

def construye(peso):
    nombre, V, H = PESOS[peso]; f = letras(V, H); orden = ['.notdef'] + list(f); fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(orden)
    gl, met = {}, {}; p = TTGlyphPen(None); G(V, H).caja(60, 0, 440, 700).pinta(p); gl['.notdef'] = p.glyph(); met['.notdef'] = (500, 60)
    for n, (q, l, r) in f.items():
        x0, x1 = q.limites() if q.c else (0, 0)
        if l is None: ancho = r; dx = (ancho - (x1 - x0)) / 2 - x0 if n != 'one' else (ancho - (x1 - x0)) / 2 - x0 - 14
        else: ancho = l + (x1 - x0) + r; dx = l - x0
        p = TTGlyphPen(None); k = G(V, H).mas(q); k.mueve(dx); k.pinta(Cu2QuPen(p, .5, reverse_direction=False)); g = p.glyph()
        if g.numberOfContours > 0: g.flags[0] |= 0x40
        gl[n] = g; met[n] = (round(ancho), 0)
    fb.setupCharacterMap({codigo(n): n for n in f if codigo(n)}); fb.setupGlyf(gl); tab = fb.font['glyf']
    fb.setupHorizontalMetrics({n: (a, getattr(tab[n], 'xMin', 0) or 0) for n, (a, _) in met.items()}); fb.setupHorizontalHeader(ascent=952, descent=-213)
    fam = 'TCEOS Sans'; fb.setupNameTable({'familyName': fam if peso == 400 else f'{fam} {nombre}', 'styleName': 'Regular', 'typographicFamily': fam, 'typographicSubfamily': nombre, 'uniqueFontIdentifier': f'TCEOSSans-{nombre}-1.0', 'fullName': f'{fam} {nombre}', 'psName': f'TCEOSSans-{nombre}', 'version': 'Version 1.000', 'copyright': 'Copyright 2026 TCEOS LABS (https://github.com/srsergi0/tceos-sans)', 'licenseDescription': 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org', 'licenseInfoURL': 'https://openfontlicense.org'})
    fb.setupOS2(usWeightClass=peso, sTypoAscender=952, sTypoDescender=-213, sTypoLineGap=28, usWinAscent=1000, usWinDescent=230, sxHeight=X, sCapHeight=CAP, version=4, fsSelection=0x40 | 0x80, achVendID='TCEO'); fb.setupPost(underlinePosition=-100, underlineThickness=round(H * .8))
    fam_ = lambda bs: ' '.join(sorted(n for n in f if any(n == b or (n.startswith(b) and n[len(b):] in ('acute', 'grave', 'circumflex', 'dieresis', 'tilde', 'ring', 'cedilla')) for b in bs.split())))
    pares = [('T', 'a c d e g o q s', -72), ('T', 'n m r u p z v w x y', -56), ('T', 'A', -62), ('T', 'period comma hyphen', -80), ('V W', 'A', -48), ('V W', 'a c d e g o q s', -30), ('V W', 'period comma', -76), ('Y', 'a c d e g o q s', -62), ('Y', 'A', -62), ('Y', 'n m r u p v w x z', -40), ('Y', 'period comma hyphen', -80), ('A', 'T Y', -62), ('A', 'V W', -48), ('A', 'v w y', -22), ('A', 'C G O Q', -14), ('L', 'T Y V', -76), ('L', 'W v w y', -40), ('P', 'A', -56), ('P', 'period comma', -100), ('P', 'a c d e g o q', -14), ('F', 'A', -48), ('F', 'period comma', -84), ('F', 'a e o', -14), ('R', 'T V W Y', -14), ('K', 'C G O Q', -22), ('K', 'v w y', -26), ('r', 'period comma', -60), ('r', 'a c d e g o q', -10), ('v w y', 'period comma', -54), ('v w y', 'a c d e g o q', -8), ('a c e o b p', 'v w y', -8), ('k', 'c d e g o q', -14), ('f', 'period comma', -30), ('O D Q', 'T V Y A X', -16), ('c e o b p', 'x', -8), ('x', 'c d e g o q', -10)]
    addOpenTypeFeaturesFromString(fb.font, 'languagesystem DFLT dflt; languagesystem latn dflt; feature kern {\n' + '\n'.join(f'enum pos [{fam_(a)}] [{fam_(b)}] {k};' if False else f'pos [{fam_(a)}] [{fam_(b)}] {k};\nsubtable;' for a, b, k in pares) + '\n} kern;')
    os.makedirs(SALIDA, exist_ok=True); fb.font.flavor = 'woff2'; r = os.path.join(SALIDA, f'tceos-sans-{peso}.woff2'); fb.save(r); return len(orden), os.path.getsize(r)
if __name__ == '__main__':
    from fontTools.ttLib import TTFont
    TTF = os.path.join(AQUI, '..', 'ttf')
    for p in PESOS:
        print(p, *construye(p))
        # Los TTF son los mismos contornos sin comprimir: se leen del WOFF2 recién escrito y se guardan como TTF.
        f = TTFont(os.path.join(SALIDA, f'tceos-sans-{p}.woff2')); f.flavor = None
        os.makedirs(TTF, exist_ok=True); f.save(os.path.join(TTF, f'tceos-sans-{p}.ttf'))
