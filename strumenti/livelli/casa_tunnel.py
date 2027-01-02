"""Sotto la grande casa: il cammino a chiocciola verso l'altare (1 gennaio 2027; Bru: "fai anche il cammino verso la stanza molto
creepy surreale e geometricamente strano"; poi v237: "la parte a chiocciola carina ma deve essere fatta meglio troviamo un modo di
mascherare i difetti").

    /usr/bin/python3 -I strumenti/livelli/casa_tunnel.py [cartella_prove]      (20 s, dai pezzi della casa)

Un corridoio della casa che si avvolge nel buio: si cammina sempre avanti e le pareti girano attorno, di lato, a testa in giu', fino
alla porta accesa che sta in piedi da sola nel mezzo. Niente e' stirato:
- la chiocciola e' la spirale a quattro centri dei disegnatori: quarti di cerchio coi centri sugli angoli di un quadrato, cosi' la
  parete e' sempre a squadra col pavimento e ogni riga e' un arco di cerchio vero, largo un pixel;
- la boiserie, i listelli, la passatoia e gli orli si disegnano gia' curvi, a tinte piatte, coi colori dei pezzi;
- pavimenti e carte da parati restano dritti, alla loro misura: la chiocciola li ritaglia;
- porte, ritratti e finestre stanno solo agli angoli che i pixel sanno fare (1:8, 5:12, 3:4 e i loro specchi), girati per intero;
- fra una stanza e l'altra una costola di legno, come i setti di un'ammonite: copre le giunte fra carte e pavimenti diversi.
Si arriva dalla porta blindata dello studio (casa_blindata.py), in un tratto di corridoio ancora dritto. Dietro i vetri qualcuno
guarda nella casa delle bambole: gli occhi (`occhi` nel json) si aprono quando Lei passa. Poi casa_stanze.py (le uscite)."""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_altare as al          # noqa: E402
import casa_blindata as bd        # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_tunnel'
W, H = 1580, 1740
CX, CY = 670, 910                                 # il primo centro
ALTA, LARGO = 176, 130                            # la parete e il pavimento
D = 80                                            # il lato del quadrato dei centri: a ogni quarto il raggio cala di D
R1 = 884
DRITTO = 450                                      # il corridoio prima di piegare
QUARTI = 6
C = [(CX, CY), (CX + D, CY), (CX + D, CY + D), (CX, CY + D)]
MX, MY = CX + D, CY + D                           # il mezzo: la sala tonda con la porta
RM = R1 - D * 6 - ALTA                            # il suo raggio
F, V, O, P2 = 'finestra_viola', 'porta_arco', 'pendolo', 'porta_doppia'
B_ = [(28, 18, 10), (41, 30, 21), (58, 41, 27), (78, 55, 37), (94, 66, 46), (107, 75, 50), (120, 87, 56), (120, 93, 71), (144, 104, 73)]      # i legni della boiserie


def centro(q): return C[(q - 1) % 4]
def piede(q): return R1 - D * (q - 1) - ALTA      # a che raggio la parete tocca il pavimento


def punto(q, t, h):
    """il punto della parete (h > 0) o del pavimento (h < 0) nel quarto q, girato di t gradi dal suo inizio; q = 0: il tratto
    dritto, t i pixel dall'inizio"""
    if q == 0: return np.array([CX - DRITTO + t, CY - piede(1) - h], float)
    c, T = centro(q), math.radians(90 * (q - 1) + t)
    r = piede(q) + h
    return np.array([c[0] + r * math.sin(T), c[1] - r * math.cos(T)])


def carta_dei_pixel():
    """per ogni pixel: il quarto (-1 niente, 0 il tratto dritto, 1-6, 7 la sala), i gradi (o i pixel) dall'inizio, l'altezza"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float); xx += 0.5; yy += 0.5
    Qm = np.full((H, W), -1, np.int8); t = np.zeros((H, W)); h = np.zeros((H, W))
    for q in range(1, QUARTI + 1):
        c = centro(q); dx, dy = xx - c[0], yy - c[1]
        k = (q - 1) % 4                                          # si riporta al primo quarto: in alto a destra
        for _ in range(k): dx, dy = dy, -dx
        r = np.hypot(dx, dy); a = r - piede(q)
        m = (dx >= 0) & (dy < 0) & (a < ALTA) & (a >= -LARGO) & (Qm < 0)
        Qm[m] = q; h[m] = a[m]; t[m] = np.degrees(np.arctan2(dx, -dy))[m]
    a = CY - piede(1) - yy
    m = (xx < CX) & (xx >= CX - DRITTO) & (a < ALTA) & (a >= -LARGO)
    Qm[m] = 0; h[m] = a[m]; t[m] = xx[m] - (CX - DRITTO)
    m = (np.hypot(xx - MX, yy - MY) < RM) & (Qm < 0)
    Qm[m] = 7; h[m] = -1
    return Qm, t, h


# --------------------------------------------------------------------------------------------------- disegnare curvo
def pixel(P):
    """i pixel di una linea spezzata, larga uno e senza gomiti"""
    q, prima = [], None
    for x, y in np.asarray(P, float):
        p = (int(math.floor(x)), int(math.floor(y)))
        if p == prima: continue
        if prima is not None and max(abs(p[0] - prima[0]), abs(p[1] - prima[1])) > 1:
            n = max(abs(p[0] - prima[0]), abs(p[1] - prima[1]))
            q += [(int(math.floor(prima[0] + (p[0] - prima[0]) * k / n + 0.5)), int(math.floor(prima[1] + (p[1] - prima[1]) * k / n + 0.5))) for k in range(1, n)]
        q.append(p); prima = p
    i = 1
    while i < len(q) - 1:
        a, b, d = q[i - 1], q[i], q[i + 1]
        if (a[0] == b[0] or a[1] == b[1]) and (d[0] == b[0] or d[1] == b[1]) and a[0] != d[0] and a[1] != d[1]: q.pop(i); i = max(1, i - 1)
        else: i += 1
    return np.array(q, int)


def traccia(M, P, c, v=None):
    """la linea P nel colore c (o, con v, quello che c'e' moltiplicato per v)"""
    q = pixel(P); q = q[(q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < W) & (q[:, 1] < H)]
    if v is not None: M[q[:, 1], q[:, 0]] = (M[q[:, 1], q[:, 0]] * v).astype(np.uint8)
    else: M[q[:, 1], q[:, 0]] = c


def arco(q, t0, t1, h):
    """i punti di un arco a un'altezza"""
    n = max(4, int(abs(t1 - t0) * (1.0 if q == 0 else (piede(q) + h) / 57.3) * 3))
    return [punto(q, t0 + (t1 - t0) * k / n, h) for k in range(n + 1)]


def squadra(q, t, u, h):
    """un punto a fianco di u pixel (misurati al piede) e alto h da quello a t gradi: dritto, a squadra con la parete"""
    if q == 0: return punto(0, t + u, h)
    T = math.radians(90 * (q - 1) + t); p = punto(q, t, h); k = (piede(q) + h) / piede(q)
    return p + np.array([math.cos(T), math.sin(T)]) * u * k


def riempi(M, P, c):
    cv2.fillPoly(M, [np.round(np.asarray(P) - 0.5).astype(np.int32)], tuple(int(v) for v in c))


TRATTI = {0: (0.0, float(DRITTO)), **{q: (0.0, 90.0) for q in range(1, QUARTI + 1)}}


# --------------------------------------------------------------------------------------------------- com'e' fatta
PASSI = {0: 0.0}                                  # da che metro comincia ogni quarto, misurato al piede della parete
PASSI.update({q: DRITTO + sum(piede(k) * math.pi / 2 for k in range(1, q)) for q in range(1, QUARTI + 2)})
LUNGO = PASSI[QUARTI + 1]


def a_metro(s):
    q = max(k for k in range(QUARTI + 1) if PASSI[k] <= s + 1e-6)
    return q, (s - PASSI[q]) if q == 0 else (s - PASSI[q]) / piede(q) * 180 / math.pi


def metro(q, t): return PASSI[q] + (t if q == 0 else math.radians(t) * piede(q))


G = {'1:4': math.degrees(math.atan2(1, 4)), '1:1': 45.0, '4:1': math.degrees(math.atan2(4, 1))}
COSTOLE = [(0, 277)] + [(q, G[k]) for q in range(1, QUARTI + 1) for k in ('1:4', '1:1', '4:1')] + [(QUARTI, 90.0)]
# da quale costola in poi: la carta, il pavimento, la passatoia
TRATTO = [((0, 0), 'viola', 'parquet', True), ((1, G['4:1']), 'carta_damasco', 'lastre', False), ((2, G['4:1']), 'carta_vecchia', 'lastricato', False),
          ((3, G['4:1']), 'carta_damasco', 'tappeto', False), ((4, G['4:1']), 'viola', 'parquet_rotto', False), ((5, G['4:1']), 'carta_vecchia', 'caselle', False)]
VIOLETTO = [(0, (24, 13, 27)), (40, (48, 26, 50)), (60, (70, 41, 73)), (80, (94, 56, 94)), (100, (118, 73, 114)), (130, (146, 96, 136))]
# gli angoli che i pixel sanno fare, dall'inizio del quarto: (coseno, seno)
A_ = {'a': (8 / 65 ** .5, 1 / 65 ** .5), 'b': (12 / 13., 5 / 13.), 'c': (.8, .6), 'd': (.6, .8), 'e': (5 / 13., 12 / 13.), 'f': (1 / 65 ** .5, 8 / 65 ** .5)}
K_ = 'cucito:'
COSE = [  # (quarto, posto (pixel nel tratto dritto), cosa, a che altezza sta il suo fondo)
    (0, 212, F, 66), (0, 330, 'ritratto_fanciulla', 68), (0, 424, O, 0),
    (1, 'a', F, 66), (1, 'b', 'ritratto_famiglia', 68), (1, 'c', F, 66), (1, 'd', V, 0), (1, 'e', K_ + 'vecchia', 68), (1, 'f', F, 66),
    (2, 'a', O, 0), (2, 'b', F, 66), (2, 'c', K_ + 'signore', 68), (2, 'd', F, 66), (2, 'e', V, 0), (2, 'f', K_ + 'famiglia', 68),
    (3, 'a', F, 66), (3, 'b', 'ritratto_vecchia', 68), (3, 'c', F, 66), (3, 'd', O, 0), (3, 'e', K_ + 'fanciulla', 68), (3, 'f', V, 0),
    (4, 'a', V, 0), (4, 'b', V, 0), (4, 'c', V, 0), (4, 'd', V, 0), (4, 'e', V, 0), (4, 'f', F, 66),
    (5, 'a', F, 66), (5, 'b', F, 66), (5, 'c', F, 66), (5, 'd', F, 66), (5, 'e', F, 66), (5, 'f', K_ + 'fanciulla', 68),
    (6, 'a', K_ + 'fanciulla', 68), (6, 'b', K_ + 'fanciulla', 68), (6, 'c', K_ + 'fanciulla', 68), (6, 'd', K_ + 'fanciulla', 68), (6, 'e', K_ + 'fanciulla', 68)]


def giro(q, posto):
    """(coseno, seno) dell'angolo della parete in quel posto, e i gradi dall'inizio del quarto"""
    if q == 0: return (1.0, 0.0), posto
    c, s = A_[posto]; t = math.degrees(math.atan2(s, c))
    for _ in range((q - 1) % 4): c, s = -s, c
    return (c, s), t


def gira(a, c, s):
    """il pezzo intero (RGBA) girato, in senso orario, dell'angolo di coseno c e seno s: otto volte piu' grande alla maniera dei
    pixel, poi un pixel solo; torna l'immagine e dove sta il suo angolo rispetto al mezzo del bordo di sotto"""
    K = a.astype(np.int64); K[K[..., 3] < 128] = 0; K[K[..., 3] >= 128, 3] = 255
    K = K[..., 0] << 24 | K[..., 1] << 16 | K[..., 2] << 8 | K[..., 3]
    n = 1
    if min(abs(c), abs(s)) > 1e-9:
        for _ in range(3): K = df._scale2x(K); n *= 2
    h, w = a.shape[:2]
    P = np.array([(-w / 2, -h), (w / 2, -h), (-w / 2, 0), (w / 2, 0)])
    Q = np.stack([P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c], 1)
    x0, y0 = np.floor(Q.min(0) + 1e-6).astype(int); x1, y1 = np.ceil(Q.max(0) - 1e-6).astype(int)
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    u, v = xx * c + yy * s + w / 2, -xx * s + yy * c + h
    i, j = np.floor(u * n + 1e-6).astype(int), np.floor(v * n + 1e-6).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < w * n) & (j < h * n)
    o = np.zeros(xx.shape, np.int64); o[ok] = K[j[ok], i[ok]]
    return np.stack([o >> 24 & 255, o >> 16 & 255, o >> 8 & 255, o & 255], -1).astype(np.uint8), (int(x0), int(y0))


def SCACCHI():
    """la scacchiera dell'ultima stanza e della sala: una griglia sola, con la porta nel mezzo di un quadro"""
    return al.spenta(al.scacchiera(W // 30 + 2, H // 30 + 2, np.random.default_rng(5)))[10:10 + H, 15:15 + W]


def piastrelle(el, che, rng):
    """un pavimento dritto grande quanto la mappa"""
    if che == 'caselle': return SCACCHI()
    if che == 'tappeto':
        t = so.pezzo('tappeto_vecchia')[30:110, 40:250, :3]
        T = np.concatenate([np.concatenate([t, t[:, ::-1]], 1), np.concatenate([t[::-1], t[::-1, ::-1]], 1)])
        return np.tile(T, (H // T.shape[0] + 1, W // T.shape[1] + 1, 1))[:H, :W].copy()
    rotto = che.endswith('_rotto'); che = che.split('_')[0]
    lato, passo = (36, 36) if che == 'parquet' else (38, el[che]['passo'])
    sani = [0, 1, 2, 4, 5, 8, 14, 15] if che == 'parquet' else list(range(14))
    s = np.asarray(Image.open(os.path.join(ART, ci.CART, che + '.png')).convert('RGB'))
    tutti = [k for k in range(s.shape[1] // lato) if k not in sani] or sani
    M = np.zeros((H + passo, W + passo, 3), np.uint8); M[:] = (62, 54, 48)
    for y in range(0, H, passo):
        for x in range(0, W, passo):
            k = tutti[int(rng.integers(len(tutti)))] if rng.random() < (0.45 if rotto else 0.05) else sani[int(rng.integers(len(sani)))]
            M[y:y + lato, x:x + lato] = s[:, k * lato:(k + 1) * lato]
    if che in ('lastre', 'lastricato'): M = np.clip(M * np.array([0.78, 0.77, 0.78]), 0, 255).astype(np.uint8)
    return M[:H, :W]


def parete_curva(M, Qm, h, sez, el):
    """la parete: lo zoccolo, i pannelli, il listello, la carta, il listello alto, la cornice"""
    w = (Qm >= 0) & (Qm <= QUARTI) & (h >= 0)
    Y_, X_ = np.mgrid[0:H, 0:W]
    for i, (_, carta, _, _) in enumerate(TRATTO):
        c = ci._carica(el, 'carta_vecchia' if carta == 'viola' else carta)[..., :3]; m = w & (sez == i) & (h >= 60)
        if carta == 'viola': c = np.clip(al.rampa(c, VIOLETTO), 0, 255).astype(np.uint8)            # lo stesso damasco, in viola
        M[m] = c[Y_[m] % c.shape[0], X_[m] % c.shape[1]]
    for a, b, c in ((0, 2, B_[0]), (2, 5, B_[4]), (5, 18, B_[3]), (18, 20, B_[1]), (20, 51, B_[4]), (51, 52, B_[1]), (52, 56, B_[5]), (56, 57, B_[0]),
                    (57, 59, (84, 80, 72)), (59, 63, (152, 147, 131)), (63, 65, (161, 155, 143)), (65, 66, (96, 84, 72)),
                    (166, 168, (84, 80, 72)), (168, 170, (152, 147, 131)), (170, ALTA, B_[2])):
        m = w & (h >= a) & (h < b); M[m] = c
    for q, (t0, t1) in TRATTI.items():                                    # le righe sottili
        for a, c in ((4.5, B_[7]), (17.5, B_[6]), (55.5, B_[8]), (56.5, B_[0]), (66.5, (40, 28, 32)), (165.5, (60, 52, 52)), (173.5, B_[5]), (175.5, B_[0])):
            traccia(M, arco(q, t0, t1, a), c)


def pannelli(M):
    """i pannelli della boiserie fra una costola e l'altra: il campo con gli angoli smussati, sotto il pannellino"""
    S = [0.0] + [metro(q, t) for q, t in COSTOLE]
    for s0, s1 in zip(S[:-1], S[1:]):
        s0, s1 = s0 + (4 if s0 == 0 else 13), s1 - 13
        n = max(1, int(round((s1 - s0) / 27.0))); w = (s1 - s0) / n
        for k in range(n):
            q, t = a_metro(s0 + w * (k + 0.5)); a = w / 2 - 2.5

            def p(u, z): return squadra(q, t, u, z)

            def quadro(u0, z0, u1, z1, sm=0):
                if not sm: return [p(u0, z0), p(u1, z0), p(u1, z1), p(u0, z1)]
                return [p(u0 + sm, z0), p(u1 - sm, z0), p(u1, z0 + sm), p(u1, z1 - sm), p(u1 - sm, z1), p(u0 + sm, z1), p(u0, z1 - sm), p(u0, z0 + sm)]
            riempi(M, quadro(-a, 22, a, 49), B_[2]); riempi(M, quadro(-a + 1, 23, a - 1, 48), B_[4])
            g = quadro(-a + 4, 26, a - 4, 45, 3)
            riempi(M, g, B_[5])
            traccia(M, [g[7], g[6], g[5], g[4]], B_[2]); traccia(M, [g[4], g[3], g[2], g[1], g[0], g[7]], B_[7])
            traccia(M, [p(-a, 22), p(a, 22), p(a, 49)], B_[7])
            riempi(M, quadro(-a, 7, a, 15), B_[2]); riempi(M, quadro(-a + 1, 8, a - 1, 14), B_[4]); traccia(M, [p(-a + 1, 13.5), p(a - 1, 13.5)], B_[6])


def locale(q, t):
    """le coordinate a squadra con la parete in quel posto: u a fianco, z in alto, e il riquadro di pixel dove cercare"""
    P = [squadra(q, t, u, z) for u in (-22, 22) for z in (-6, ALTA + 6)]
    x0, y0 = np.maximum(0, np.floor(np.min(P, 0)).astype(int)); x1, y1 = np.ceil(np.max(P, 0)).astype(int)
    x1, y1 = min(W, x1), min(H, y1)
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    if q == 0: return (slice(y0, y1), slice(x0, x1)), xx - (CX - DRITTO + t), CY - piede(1) - yy
    c, T = centro(q), math.radians(90 * (q - 1) + t)
    dx, dy = xx - c[0], yy - c[1]
    return (slice(y0, y1), slice(x0, x1)), dx * math.cos(T) + dy * math.sin(T), dx * math.sin(T) - dy * math.cos(T) - piede(q)


def costola(M, q, t, Qm):
    """una costola di legno, dal pavimento fino in cima: il fusto scanalato, lo zoccolo, il capitello; l'ombra a destra"""
    z_, u, z = locale(q, t)
    N = M[z_]; muro = (Qm[z_] >= 0)
    for a, b in ((9, 15),):
        m = (u >= a) & (u < b) & (z >= 0) & (z < ALTA) & muro; N[m] = (N[m] * 0.55).astype(np.uint8)
    fusto = ((-9, -8, B_[0]), (-8, -6, B_[7]), (-6, -2, B_[5]), (-2, -1, B_[1]), (-1, 0, B_[3]), (0, 1, B_[3]), (1, 2, B_[7]), (2, 5, B_[4]), (5, 8, B_[2]), (8, 9, B_[0]))
    for a, b, c in fusto:
        m = (u >= a) & (u < b) & (z >= 0) & (z < ALTA); N[m] = c
    for z0, z1 in ((0, 17), (150, 166)):
        for a, b, c in ((-12, -11, B_[0]), (-11, -9, B_[7]), (-9, 5, B_[5]), (5, 9, B_[3]), (9, 11, B_[2]), (11, 12, B_[0])):
            m = (u >= a) & (u < b) & (z >= z0) & (z < z1); N[m] = c
        for a, c in ((z0 + 3, B_[1]), (z0 + 4, B_[7]), (z1 - 5, B_[1]), (z1 - 4, B_[7]), (z1 - 1, B_[8]), (z1, B_[0])):
            m = (np.abs(u) < 12) & (z >= a) & (z < a + 1); N[m] = c
    for a in (30, 90, 150 - 14):                                          # le borchie d'ottone
        for r, c in ((3.1, B_[0]), (2.2, (150, 112, 52)), (1.1, (206, 164, 92))): N[np.hypot(u, z - a) < r] = c


def soglia(M, q, t, pav):
    """il listello d'ottone per terra dove cambia il pavimento"""
    c, T = centro(q), math.radians(90 * (q - 1) + t)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    dx, dy = xx - c[0], yy - c[1]
    u = dx * math.cos(T) + dy * math.sin(T); r = dx * math.sin(T) - dy * math.cos(T)
    m0 = pav & (r <= piede(q)) & (r > piede(q) - LARGO - 1)
    for a, b, col in ((-5, -4, (20, 13, 12)), (-4, -2, (104, 76, 40)), (-2, 1, (168, 128, 66)), (1, 2, (206, 164, 92)), (2, 4, (92, 66, 38)), (4, 5, (20, 13, 12))):
        M[m0 & (u >= a) & (u < b)] = col


def passatoia(M, Qm, t, h, sez, cap):
    """la passatoia viola della casa, che segue la curva: il fregio a losanghe, i fili d'oro; finisce dritta alla costola"""
    riga = -h; e = np.abs(riga - 67)
    tr = [i for i, x in enumerate(TRATTO) if x[3]]
    m0 = (Qm >= 0) & (Qm <= QUARTI) & (h < 0) & np.isin(sez, tr)
    s = np.where(Qm == 0, t, DRITTO + np.radians(t) * (piede(1) - 67))
    fine = DRITTO + math.radians(G['4:1']) * (piede(1) - 67)
    e = np.maximum(e, np.maximum(36 - (fine - 16 - s), 36 - (s - cap)))     # i due capi
    for a, b, c in ((35, 36, (44, 26, 40)), (33, 35, (95, 60, 83)), (32, 33, (172, 120, 107)), (26, 32, (123, 71, 65)), (25, 26, (172, 120, 107)), (24, 25, (70, 36, 56)), (-1, 24, (95, 49, 82))):
        M[m0 & (e >= a) & (e < b)] = c
    lungo = np.where(np.abs(riga - 67) >= e - 1e-6, s, riga - 67 + 500.0)
    los = m0 & (e >= 26) & (e < 32)
    d = np.abs(lungo % 12 - 6) + np.abs(e - 29) * 1.1
    M[los & (d < 4.2)] = (151, 100, 88); M[los & (d < 2.2)] = (190, 140, 112)
    m = m0 & (e >= 36) & (e < 38); M[m] = (M[m] * 0.6).astype(np.uint8)


def orli(M, pav, solido):
    """dove il pavimento finisce nel vuoto: il listello di legno, e sotto lo spessore delle assi che si perde nel buio"""
    d = cv2.distanceTransform(np.pad(solido.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    for a, b, c in ((0, 1, B_[0]), (1, 3, B_[6]), (3, 6, B_[4]), (6, 7, B_[1])):
        M[pav & (d > a) & (d <= b)] = c
    giu = np.zeros((H, W), int)                                           # quanto sotto un orlo
    su = np.zeros(W, int) + 99
    for y in range(H):
        su = np.where(pav[y], 0, su + 1); giu[y] = su
    v = ~solido & (giu <= 24)
    X_ = np.mgrid[0:H, 0:W][1]
    for a, b, c in ((1, 2, B_[1]), (2, 8, B_[3]), (8, 9, B_[1]), (9, 16, B_[2]), (16, 24, B_[1])):
        M[v & (giu >= a) & (giu < b)] = c
    m = v & (X_ % 23 == 0) & (giu >= 2); M[m] = B_[0]
    m = v & (giu >= 20); M[m] = (M[m] * 0.5).astype(np.uint8)


# ------------------------------------------------------------------------------------------------------- gli occhi
def vetri(w):
    """i vetri di finestra_viola: dentro le tende, senza i listelli"""
    r, g, b = (w[..., k].astype(int) for k in range(3))
    yy, xx = np.mgrid[0:w.shape[0], 0:w.shape[1]]
    m = (w[..., 3] > 127) & (yy >= 19) & (yy <= 84) & (xx >= 14) & (xx <= 56) & ~((r - g > 9) & (r > 30))
    for a0, a1 in ((34, 37),):
        m &= ~((xx >= a0) & (xx <= a1) & (yy >= 19))
    for a0, a1 in ((35, 36), (52, 54), (67, 69)):
        m &= ~((yy >= a0) & (yy <= a1))
    lb_n, lb = cv2.connectedComponents(m.astype(np.uint8), connectivity=4)
    for k in range(1, lb_n):
        if (lb == k).sum() < 24: m &= lb != k
    return m


PELLE = [(34, 24, 32), (52, 37, 46), (76, 54, 62)]                 # le palpebre
BIANCO = [(98, 92, 104), (146, 139, 146), (190, 184, 180)]
IRIDE = [(30, 8, 14), (92, 20, 30), (150, 40, 44), (202, 86, 70)]
STADI = 6                                                          # buio, fessura, mezzo, aperto: guarda a sinistra, dritto, a destra


def occhio(apre, guarda):
    """la finestra 70x100 con l'occhio dietro: 'apre' 0-1, 'guarda' di quanti pixel e' spostata l'iride. Tinte piatte."""
    yy, xx = np.mgrid[0:100, 0:70].astype(float)
    cx, cy = 35.5, 54.0
    o = np.zeros((100, 70, 3), np.uint8)
    # le palpebre: due archi che si aprono; sopra piu' scuro (la piega)
    su = cy - 27 * apre * np.sqrt(np.clip(1 - ((xx - cx) / 27.0) ** 2, 0, 1)) + 1
    giu = cy + 21 * apre * np.sqrt(np.clip(1 - ((xx - cx) / 27.0) ** 2, 0, 1)) - 1
    o[:] = PELLE[1]
    o[yy < su - 7 - 6 * apre] = PELLE[0]
    o[(yy >= su - 4) & (yy < su)] = PELLE[2]; o[(yy > giu) & (yy <= giu + 3)] = PELLE[2]; o[yy > giu + 15] = PELLE[0]
    dentro = (yy >= su) & (yy <= giu) & (apre > 0.02)
    o[dentro] = BIANCO[2]
    o[dentro & (np.hypot((xx - cx) / 1.15, yy - cy) > 17)] = BIANCO[1]
    o[dentro & (yy < su + 4)] = BIANCO[0]
    for a0, l, storto in ((0.35, 9, 0.5), (2.5, 10, -0.6), (3.5, 8, 0.4), (5.8, 9, -0.4), (0.0, 7, 0.9), (3.1, 8, -0.8)):           # le vene
        for k in range(l):
            q = 24 - k
            x, y = int(round(cx + 1.1 * q * np.cos(a0) + storto * k * 0.5)), int(round(cy + q * np.sin(a0) * 0.9 + storto * ((k // 3) % 2)))
            if 0 <= x < 70 and 0 <= y < 100 and dentro[y, x]: o[y, x] = (150, 74, 78)
    d = np.hypot(xx - cx - guarda, (yy - cy) / 1.04)
    o[dentro & (d < 13.2)] = IRIDE[0]
    o[dentro & (d < 11.8)] = IRIDE[1]
    a = np.arctan2(yy - cy, xx - cx - guarda)
    o[dentro & (d < 11.2) & (d > 6) & ((np.floor((a + np.pi) / (2 * np.pi) * 22) % 2) == 0)] = IRIDE[2]
    o[dentro & (d < 8.4) & (d > 6.2)] = IRIDE[3]
    o[dentro & (d < 6.2)] = (7, 4, 8)
    o[dentro & (np.abs(xx - cx - guarda + 5) < 2) & (np.abs(yy - cy + 6) < 2)] = (232, 230, 226)
    o[dentro & (yy < su + 2)] = (16, 10, 16)                                                  # l'ombra delle ciglia
    o[(yy >= su - 1) & (yy < su + 1) & (np.abs(xx - cx) < 27)] = (16, 10, 16)
    return o


def porta_accesa():
    """la porta che sta in piedi da sola, aperta: dentro c'e' solo luce, a tinte piatte"""
    a = so.pezzo(V).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, rag = (w - 1) / 2.0, 20.5
    def arco(stretto):
        R = rag - stretto
        alto = 30 - 1
        return (np.abs(xx - cx) <= R) & (((yy >= alto) & (yy < h - 2)) | (np.hypot(xx - cx, yy - alto) <= R))
    a[arco(-2)] = (20, 13, 14, 255)
    for st_, c in ((0, (72, 92, 138)), (4, (118, 146, 190)), (9, (172, 198, 226)), (14, (226, 238, 246))):
        a[arco(st_)] = c + (255,)
    return a


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(8)
    Qm, t, h = carta_dei_pixel()
    s = np.full((H, W), -1.0)                                             # quanto lontano dall'inizio, al piede
    for q in range(QUARTI + 1):
        m = Qm == q; s[m] = PASSI[q] + (t[m] if q == 0 else np.radians(t[m]) * piede(q))
    sez = np.zeros((H, W), np.int8)
    for i, ((q, g), *_) in enumerate(TRATTO): sez[s >= metro(q, g)] = i
    sala = Qm == 7
    pav = ((Qm >= 0) & (Qm <= QUARTI) & (h < 0)) | sala
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    # i pavimenti
    for i, (_, _, che, _) in enumerate(TRATTO):
        m = pav & ~sala & (sez == i); M[m] = piastrelle(el, che, rng)[m]
    M[sala] = SCACCHI()[sala]
    parete_curva(M, Qm, h, sez, el)
    pannelli(M)
    passatoia(M, Qm, t, h, sez, 24)
    for (q, g), *_ in TRATTO[1:]: soglia(M, q, g, pav)
    # il cerchio d'ottone attorno alla porta
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    rs = np.hypot(xx - MX, yy - MY)
    for r0, l in ((158.0, 2), (150.0, 1)):
        for a, b, c in ((-1 - l, -l, (20, 13, 12)), (-l, 0, (168, 128, 66)), (0, 1, (206, 164, 92)), (1, 2, (20, 13, 12))):
            M[pav & (rs >= r0 + a) & (rs < r0 + b)] = c
    # le ombre della parete sul pavimento
    for largo, v in ((13, 0.80), (5, 0.64)):
        m = pav & ~sala & (h > -largo); M[m] = (M[m] * v).astype(np.uint8)
    # le cose alla parete
    finestre = []
    for q, posto, nome, z in COSE:
        (c, s_), g = giro(q, posto)
        a = so.pezzo(nome); b, (ox, oy) = gira(a, c, s_)
        p = np.floor(punto(q, g, z) + 1e-6).astype(int)
        x0, y0 = p[0] + ox, p[1] + oy
        o = np.floor(np.array([2 * c + 3 * s_ * -1, 2 * s_ + 3 * c]) + 0.5).astype(int)       # l'ombra: a destra e in basso, girata anche lei
        m = np.zeros((H, W), bool); m[y0 + o[1]:y0 + o[1] + b.shape[0], x0 + o[0]:x0 + o[0] + b.shape[1]] = b[..., 3] > 127
        m &= ~pav & (Qm >= 0); M[m] = (M[m] * 0.5).astype(np.uint8)
        ci._metti(M, b, x0, y0)
        if nome == F: finestre.append((q, g, c, s_, x0, y0, b.shape[1], b.shape[0], z))
    for q, g in COSTOLE: costola(M, q, g, Qm)
    # il capo del corridoio: il muro di fianco visto da sopra, come nelle altre stanze
    toni = tuple(np.array(B_[k], np.uint8) for k in (1, 3, 5))
    carta = np.full((H, W), -1, np.int8); x0, y0, y1 = CX - DRITTO, CY - R1, CY - piede(1) + LARGO + 7
    carta[y0:y1, x0 - 54:x0] = 1
    rett = np.zeros((H, W), bool); rett[CY - piede(1):CY - piede(1) + LARGO, x0:x0 + 200] = True
    muro, _ = al.muri(M, rett, carta, el, toni, [(x0, x0 - 54, x0, y0, y1)])
    M[y1 - 2:y1, x0 - 54:x0] = B_[1]
    # la porta blindata
    bd.posa(M, PORTA[0], PORTA[1]); ci._metti(M, so.pezzo('pezzi/squarcio/lampada_rossa'), *LAMPADA)
    solido = (Qm >= 0) | muro
    for q, g in COSTOLE[-1:]:
        z_, u, z = locale(q, g); k = solido[z_]; k |= (np.abs(u) < 12) & (z >= 0) & (z < ALTA)
    orli(M, pav, solido)
    # il filo rosso per terra, da una porta all'altra
    P = []
    for k in np.linspace(96, LUNGO - 120, 5200):
        q, g = a_metro(k); P.append(punto(q, g, -(100 + 9 * math.sin(k / 47.0) + 5 * math.sin(k / 19.0 + 1))))
    a, b = np.array(P[-1]), np.array([MX + 3, MY + 16], float); k = np.linspace(0, 1, 500)[:, None]
    g_ = np.array([P[-1]]) - np.array([P[-8]]); g_ = g_ / max(1e-6, np.hypot(*g_[0]))
    fine = (1 - k) ** 2 * a + 2 * k * (1 - k) * (a + g_ * 130) + k ** 2 * b
    so.filo_per_terra(M, np.concatenate([np.array(P), fine]), pav)

    # ------------------------------------------------------------------------------------------ dove si cammina
    lontano = cv2.distanceTransform(np.pad(pav.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    ok = pav & (lontano > 13) & ~(pav & ~sala & (h > -22))
    ok[PORTA[1] - 4:PORTA[1] + 40, PORTA[0] - 24:PORTA[0] + 24] = True
    E = so.sotto_json()
    pezzi, candele = [], []

    def sul(k, riga):
        q, g = a_metro(k); return punto(q, g, -riga)

    def candela(nome, x, y, **q):
        p, g_ = so.gruppo_candele(E, nome, int(x), int(y), **q)
        pezzi.append(p); candele.append(g_)
        so.ellisse_chiusa(ok, x, y - 1, E[nome]['w'] / 2 + 6, 9)
    for nome, k, riga in CANDELE: candela(nome, *sul(k, riga), accese=True)
    for f, k, riga in GIOCATTOLI:
        x, y = sul(k, riga); t_ = so.pezzo('pezzi/casa/peluche/' + f); a, b = t_.shape[:2]
        pezzi.append(['pezzi/casa/peluche/%s.png' % f, int(x), int(y), b // 2, a]); so.ellisse_chiusa(ok, x, y - 3, b / 2 + 4, 8)
    for nome, dx_, dy_ in CANDELE_MEZZO: candela(nome, MX + dx_, MY + dy_, accese=True)
    porta = porta_accesa()
    sp.scrivi('porta_accesa', porta)
    pezzi.append(['pezzi/casa/sotto/porta_accesa.png', MX, MY + 8, porta.shape[1] // 2, porta.shape[0]])
    ok[MY - 6:MY + 8, MX - 40:MX + 40] = False
    # ------------------------------------------------------------------------------------------ gli occhi
    for f in os.listdir(os.path.join(ART, 'pezzi/casa/sotto')):
        if f.startswith('occhio_'): os.remove(os.path.join(ART, 'pezzi/casa/sotto', f))
    vt = vetri(so.pezzo(F))
    disegni = [occhio(0.0, 0), occhio(0.25, -5), occhio(0.62, -5), occhio(1.0, -7), occhio(1.0, 0), occhio(1.0, 7)]
    occhi = []
    for i, (q, g, c, s_, x0, y0, bw, bh, z) in enumerate(finestre):
        foglio = np.zeros((bh, bw * STADI, 4), np.uint8)
        for j, d in enumerate(disegni):
            base = np.zeros((100, 70, 4), np.uint8); base[vt, :3] = d[vt]; base[vt, 3] = 255
            foglio[:, j * bw:(j + 1) * bw] = gira(base, c, s_)[0]
        nome = 'occhio_%02d' % (i + 1)
        sp.scrivi(nome, foglio)
        xc, yc = punto(q, g, z + 46)
        occhi.append({'file': 'pezzi/casa/sotto/%s.png' % nome, 'x': int(x0), 'y': int(y0), 'w': int(bw), 'n': STADI, 'cx': round(xc), 'cy': round(yc),
                      'dx': round(c, 3), 'dy': round(s_, 3), 'r': 265})
    M, ok = so.scrivi_zona(ZONA, 'Il cammino', M, ok, pezzi, USCITE, (PORTA[0], PORTA[1] + 60), (0, 1), prove, candele=candele, occhi=occhi)
    print('lungo', int(LUNGO), 'occhi', len(occhi))
    notte(M, Qm, h, pav, sala, muro, pezzi, candele, prove)


def notte(M, Qm, h, pav, sala, muro, pezzi, candele, prove):
    """buio: le pareti si perdono salendo, in fondo la luce della porta"""
    from scipy.ndimage import gaussian_filter
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    livello = np.where(pav, 0.60, 0.0)
    livello = np.where((Qm >= 0) & (Qm <= QUARTI) & (h >= 0), 0.74 - 0.50 * np.clip(h / ALTA, 0, 1) ** 1.3, livello)
    livello[muro] = 0.42
    livello = gaussian_filter(livello, 9)
    dx, dy = xx - MX, yy - (MY + 6)
    avanti = 0.35 + 0.65 * al.liscio((dy + 50) / 90.0)                    # la luce esce dalla porta verso di noi
    luce = np.clip(1.10 * avanti / (1 + (dx * dx + (1.25 * dy) ** 2) / 104.0 ** 2) ** 1.5, 0, 1)
    luce = gaussian_filter(luce * (0.25 + 0.75 * np.clip(livello / 0.40, 0, 1)), 3)
    vano = np.zeros((H, W)); vano[MY - 66:MY + 7, MX - 21:MX + 21] = 1; vano[MY - 90:MY - 66, MX - 14:MX + 14] = 1
    luce = np.maximum(luce, gaussian_filter(vano, 1.2))
    base = so.scrivi_notte(ZONA, livello, prove, luci=[(luce, (0.74, 0.88, 1.0))] + bd.spia(H, W, *LAMPADA))
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(MX + 30, MY + 150))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'tun_np.png'))
        o.save(os.path.join(prove, 'tun_n.png'))


PORTA = (CX - DRITTO + 92, CY - piede(1))         # la porta blindata
LAMPADA = (PORTA[0] - 16, 29)
CANDELE = [('candele_02', 400, 24), ('candele_03', 690, 112), ('candele_01', 980, 22), ('candele_04', 1240, 112), ('candele_02', 1520, 24), ('candele_05', 1840, 110), ('candele_01', 2110, 22),
           ('candele_03', 2380, 112), ('candele_04', 2690, 24), ('candele_02', 2960, 112), ('candele_01', 3230, 22), ('candele_05', 3500, 112), ('candele_02', 3790, 24), ('candele_04', 4030, 110),
           ('candele_03', 4330, 24), ('candele_02', 4620, 26), ('candele_05', 4900, 24)]
CANDELE_MEZZO = [('candele_07', -168, 30), ('candele_05', -96, 120), ('candele_04', 150, -40), ('candele_03', -104, -120), ('candele_02', 66, -140), ('candele_02', -176, -40), ('candele_04', 70, 150)]
GIOCATTOLI = [('orso_blu', 860, 22), ('bambola_ricci', 1700, 24), ('coniglio', 2250, 108), ('bambola_marinara', 3060, 22), ('orsetto', 3640, 108), ('bambola_rossa', 4160, 24)]
USCITE = {'inizio': {'rett': [PORTA[0] - 24, PORTA[1] - 4, PORTA[0] + 24, PORTA[1] + 15], 'entrata': [PORTA[0], PORTA[1] + 42], 'verso': [0, 1]},
          'porta': {'rett': [MX - 19, MY + 8, MX + 19, MY + 24], 'entrata': [MX, MY + 48], 'verso': [0, 1]}}

if __name__ == '__main__':
    main()
