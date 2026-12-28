"""Le pozze, l'entrata della palude: il terreno davanti al bosco ridisegnato (dicembre 2026, Bru: "stessa cosa l'entrata
della palude, la visuale deve essere fatta in modo che non si notino i difetti dell'utilizzo delle immagini").

Il ricalco del disegno (pozze.py) reggeva nel bosco, ma sotto, dove si erano tolti i nostri alberi, il rammendo aveva
lasciato blocchi d'acqua e di fango coi bordi dritti, e il prato acceso finiva di colpo contro il fango scuro. Qui dal
ricalco resta solo il bosco (alberi, radici, la pozza in fondo coi raggi); il resto e' disegnato: terre con la loro
riva (la terra viva sotto l'erba, le radici, la riga d'acqua, il riflesso), isolotti, acqua che dal nero del bosco si
apre al chiaro, erba che verso il bosco si fa bagnata e scura. Le radici ad arco e i sassi del disegno sono pezzi in
piedi: Lei ci passa dietro.

La strada antica del masso prosegue dritta, gira ad angolo retto e affonda nell'acqua verso il varco.

  /usr/bin/python3 strumenti/livelli/pozze_terra.py [anteprima.png]      (25 s), poi velo.py (l'ombra del bosco)

Scrive pozze.png, _passi, _guado, _prato, _fiori.json, _pezzi.json, pezzi/pozze/ e la vita (vita_palude.fai). Parte sempre dal ricalco del
commit BASE, quindi si rifa' quante volte si vuole; pozze.py (dal disegno) riscriverebbe la mappa vecchia.
"""
import functools
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import prato as pr            # noqa: E402
import strada_antica as sa    # noqa: E402
import vuoto_terra as vt      # noqa: E402

LIV = os.path.normpath(os.path.join(QUI, '..', '..', 'art', 'livelli'))
BASE = 'be9b5bd'
W, H = 1280, 640
G = 'pezzi/pozze/'
C = lambda *t: np.array(t, float)
# i toni: il fango e l'acqua sono quelli del disegno, le rive quelli della palude dentro (palude_ingresso)
FANGO = C((24, 27, 22), (32, 34, 29), (40, 40, 34), (49, 47, 39), (60, 56, 45), (72, 65, 50), (84, 76, 57))
SOTTO = C(*[tuple(np.array(c) * 0.9) for c in sa.PIETRA[[0, 0, 1, 2, 3, 4, 4]]])   # le lastre viste di fianco
ACQUA = C((19, 32, 33), (24, 39, 39), (29, 46, 46), (34, 54, 54), (41, 66, 65), (50, 80, 77), (64, 98, 92), (96, 134, 124))
TERRA = C((22, 21, 14), (37, 33, 21), (53, 45, 28), (72, 59, 36), (97, 80, 49), (124, 103, 64), (158, 112, 64))
# l'erba in tre stagioni, dal bagnato sotto il bosco al prato di sempre: profondo, scuro, medio, base, luce
ERBE = [C((24, 42, 28), (37, 58, 32), (50, 76, 37), (67, 96, 44), (92, 122, 56)),
        C((36, 66, 28), (55, 92, 37), (72, 114, 44), (96, 138, 54), (124, 164, 70)),
        C(*[pr.TINTE['A'][k] for k in ('profondo', 'scuro', 'medio', 'base', 'luce')])]
# la strada antica continua quella del masso (x 503, il motivo alla riga giusta): dritta, gira ad angolo retto, entra
# nell'acqua e affonda verso il varco nel bosco
STRADA = [(503, 700), (503, 512), (650, 512), (650, 150)]
RIGA_CIMA = (40 + H) % 55
yy, xx = np.mgrid[0:H, 0:W]


def linea(P):
    return np.interp(np.arange(W), [p[0] for p in P], [p[1] for p in P])[None, :]


def curva(P, giri=3):
    """il poligono ammorbidito (Chaikin): niente spigoli"""
    P = np.array(P, float)
    for _ in range(giri):
        Q = np.roll(P, -1, 0)
        P = np.stack([P * 0.75 + Q * 0.25, P * 0.25 + Q * 0.75], 1).reshape(-1, 2)
    return [tuple(p) for p in P]


def sotto(m, h):
    """quanti pixel piu' su c'e' il bordo di m (1..h), 0 se niente"""
    d = np.zeros(m.shape, int)
    for k in range(h, 0, -1):
        s = np.zeros_like(m); s[k:] = m[:-k]; d[s & ~m] = k
    return d


def sopra(m, h):
    return sotto(m[::-1], h)[::-1]


@functools.lru_cache(None)
def righe(seme, px, py):
    return vt.rumore(seme, H, W, px, py)


# ---------------------------------------------------------------- la pianta
def pianta():
    """le terre: bosco (il fango sotto gli alberi), fango (gli isolotti nudi), erba (il prato e gli isolotti verdi)"""
    bosco = yy < linea([(0, 300), (90, 306), (180, 296), (270, 312), (350, 300), (410, 284), (450, 262), (486, 243), (540, 236),
                        (556, 214), (574, 206), (580, 0), (726, 0), (728, 206), (744, 222), (800, 236), (850, 250), (930, 262),
                        (1010, 252), (1090, 268), (1180, 276), (1280, 284)])
    prato = [(362, 640), (352, 612), (392, 590), (380, 566), (430, 546), (470, 548), (486, 520), (462, 498), (508, 476), (566, 484),
             (590, 456), (572, 430), (610, 408), (676, 410), (704, 428), (760, 420), (786, 396), (850, 388), (902, 402), (950, 392),
             (1010, 404), (1050, 384), (1120, 392), (1180, 376), (1290, 384), (1420, 390), (1420, 800), (362, 800)]
    verdi = [('e', 214, 392, 76, 25), ('e', 262, 410, 60, 17), ('e', 148, 508, 88, 27), ('e', 92, 494, 58, 20), ('e', 948, 330, 74, 17),
             ('e', 1000, 338, 46, 13), ('e', 1180, 326, 66, 15), ('e', 500, 424, 27, 9), ('e', 336, 500, 34, 11), ('e', 846, 344, 22, 7)]
    fanghi = [('e', 392, 388, 78, 21), ('e', 440, 374, 44, 14), ('e', 530, 284, 58, 15), ('e', 788, 280, 78, 17), ('e', 72, 612, 84, 24),
              ('e', 258, 588, 52, 15), ('e', 96, 392, 40, 11), ('e', 1096, 322, 28, 8)]
    e = vt.storta(vt.sagoma([('p', curva(prato))], H, W), 41, 9, 4) | vt.storta(vt.sagoma(verdi, H, W), 43, 9, 5)
    f = vt.storta(vt.sagoma(fanghi, H, W), 47, 16, 9)
    b = vt.storta(bosco, 51, 7, 4); b[:200] = bosco[:200]
    f &= ~ndimage.binary_dilation(e, iterations=3) & ~b
    for m in (e, f):                                   # niente briciole ne' buchi
        lab, n = ndimage.label(m); gr = np.bincount(lab.ravel()); gr[0] = 0; m &= gr[lab] > 160
    return b, f, e & ~b


# ---------------------------------------------------------------- le materie
def fango(chiaro):
    """il fango a tocchi di pennello corti e coricati; chiaro 0..1 = lontano dagli alberi"""
    v = righe(61, 40, 13) * 0.36 + righe(62, 12, 5) * 0.40 + righe(63, 5, 2) * 0.24
    i = np.clip(np.floor((v - 0.27) / 0.46 * 5 + chiaro * 1.9), 0, 6).astype(int)
    M = FANGO[i]
    r = np.random.default_rng(64)
    for _ in range(5200):                              # foglie cadute e sassolini
        x, y = int(r.integers(2, W - 5)), int(r.integers(2, H - 3)); k = r.random()
        c = (98, 74, 42) if k < 0.4 else (82, 60, 38) if k < 0.7 else (66, 78, 42) if k < 0.92 else (120, 104, 72)
        M[y, x:x + int(r.integers(2, 4))] = c
        if k < 0.3: M[y + 1, x + 1:x + 3] = FANGO[1]
    return M


def superficie(luce):
    """l'acqua: tono scuro dove riflette il bosco, che si rompe in strisce coricate verso il chiaro. Torna gli indici"""
    v = luce * 3.6 + (righe(71, 90, 5) - 0.5) * 2.6 + (righe(72, 30, 3) - 0.5) * 1.5
    i = np.clip(np.floor(1.2 + v), 0, 5).astype(int)
    r = np.random.default_rng(73)
    for _ in range(900):                               # i filini di luce
        x, y = int(r.integers(4, W - 26)), int(r.integers(190, H - 2)); l = int(r.integers(4, 18))
        if r.random() < 0.25 + 0.75 * luce[y, x]:
            i[y, x:x + l] = np.minimum(i[y, x:x + l] + 1, 6)
            if r.random() < 0.3: i[y + 1, x + 2:x + l - 2] = np.minimum(i[y + 1, x + 2:x + l - 2] + 1, 6)
    return i


def erba(fuori):
    """il prato di sempre (prato.py), che verso l'acqua e il bosco passa ai verdi bagnati; torna i colori e la stagione"""
    cache = os.environ.get('POZZE_CACHE')               # il prato e' la parte lenta (10 s): rifacendo spesso, si tiene
    if cache and os.path.exists(cache):
        t = np.load(cache)
    else:
        t = pr.prato(H, W, 77, pr.TINTE['A'], fiori=[])[0][-1]
        c_, p_, _ = sa.strada(t.astype(float), STRADA, seme=19, riga_cima=RIGA_CIMA)
        t = np.dstack([np.rint(c_), p_]).astype(int)
        if cache: np.save(cache, t)
    pietra = t[..., 3] > 0; t = t[..., :3]; verde = np.zeros((H, W), bool); q = np.zeros((H, W), int)
    for k, n in enumerate(('profondo', 'scuro', 'medio', 'base', 'luce')):
        z = (t == np.array(pr.TINTE['A'][n])).all(-1); q[z] = k; verde |= z
    d = ndimage.distance_transform_edt(~fuori)
    g = d / 120.0 + np.clip((yy - 400) / 420.0, -0.25, 0.4) + (righe(81, 70, 24) - 0.5) * 0.5 + (righe(82, 14, 6) - 0.5) * 0.30 + (righe(83, 4, 3) - 0.5) * 0.16
    s = np.where(g < 0.20, 0, np.where(g < 0.62, 1, 2))
    return np.where(verde[..., None], np.stack(ERBE)[s, q], t), s, q, pietra, t


@functools.lru_cache(None)
def bocca():
    """le rive si abbassano sulla bocca della pozza in fondo: li' il fango scivola nell'acqua"""
    b = np.clip(np.minimum(np.abs(xx - 520) / 70.0, np.abs(xx - 768) / 60.0), 0.12, 1)
    return np.where(yy < 262, b, 1.0)


def riva(M, m, alto, tono, seme, verde, TERRA=TERRA):
    """la riva di una terra: sotto il bordo davanti la terra viva a strie con le radici e qualche sasso, i ciuffi che
    ricadono, la riga d'acqua mossa e il riflesso. tono(y, x) = indice della stagione dell'erba. Torna la faccia"""
    r = np.random.default_rng(seme)
    d = sotto(m, 40)
    al = np.round(alto * np.clip(0.30 + righe(seme, 34, 60) * 1.25, 0.3, 1.25) * bocca() + (righe(seme + 9, 5, 5) - 0.5) * 3).astype(int)
    al = np.maximum(al, 1)
    for _ in range(2): al = np.where(d > 0, np.minimum(al, ndimage.uniform_filter1d(al, 5, axis=1) + 1), al)
    f = (d > 0) & (d <= al)
    v = righe(seme + 1, 5, 9) * 0.6 + righe(seme + 6, 3, 4) * 0.4                  # la terra viva: zolle, non assi
    t = np.clip(np.floor((v - 0.28) / 0.44 * 4.2 + 0.4) + (d < 3) * -1 + (d >= al - 1) * -2, 0, 4).astype(int)
    M[f] = TERRA[t][f]
    x = int(r.integers(4, 20))
    while x < W - 6:                                   # le radici e i sassi incastrati, uno ogni tanto
        col = np.nonzero(f[:, x])[0]
        if len(col) > 5:
            for a in np.split(col, np.nonzero(np.diff(col) > 1)[0] + 1):
                if len(a) < 6: continue
                px = x + 0.0; dr = r.choice((-0.6, -0.3, 0.3, 0.6))
                if r.random() < 0.62:
                    for y in a:
                        ix = int(px)
                        if 1 < ix < W - 2 and f[y, ix]:
                            M[y, ix] = TERRA[5]; M[y, ix + 1] = TERRA[4]
                            if f[y, min(W - 1, ix + 2)]: M[y, ix + 2] = TERRA[0]
                        px += dr + (r.random() - 0.5) * 0.9
                else:
                    y = int(a[len(a) // 2]); c = 6 if r.random() < 0.22 else 4        # un sasso tondo
                    M[y - 1:y + 2, x:x + 5] = TERRA[c]; M[y - 2, x + 1:x + 4] = TERRA[5]; M[y - 1, x + 1] = TERRA[5]
                    M[y + 2, x + 1:x + 5] = TERRA[0]; M[y + 1, x + 4] = TERRA[1]; M[y - 1:y + 1, x + 5] = TERRA[0]
        x += int(r.integers(9, 26))
    # la riga d'acqua: rotta e mossa, poi il riflesso scuro della riva
    on = np.round((righe(seme + 2, 9, 9)[H // 3] - 0.5) * 3).astype(int)[None, :]
    dl = d - al - on
    fuori = (d > 0) & ~f
    rotta = righe(seme + 3, 13, 3)
    M[fuori & (dl <= 1)] = TERRA[0]
    M[fuori & (dl >= 1) & (dl <= 2) & (rotta > 0.36)] = ACQUA[7]
    M[fuori & (dl == 2) & (rotta > 0.36) & (rotta < 0.5)] = ACQUA[6]
    M[fuori & (dl >= 5) & (dl <= 5) & (rotta > 0.60)] = ACQUA[6]
    return f, fuori & (dl > 2) & (dl < 4 + al * (0.7 + 0.6 * righe(seme + 4, 20, 3)))


def orli(M, m, S, seme, verde):
    """l'orlo di sopra: davanti i ciuffi ricadono sulla riva e prendono luce, dietro i fili d'erba spuntano sull'acqua"""
    r = np.random.default_rng(seme)
    P = np.stack(ERBE)
    giu, su = sotto(m, 8), sopra(m, 6)
    if verde:
        lung = np.repeat(r.integers(1, 7, W), r.integers(1, 4, W))[:W]              # quanto ricade ogni ciuffo
        alt = np.repeat(r.integers(0, 5, W), r.integers(1, 3, W))[:W]
        st = ndimage.grey_dilation(np.where(m, S, 0), size=(17, 3))
        z = (giu > 0) & (giu <= lung[None, :]); k = np.where(giu >= lung[None, :] - 1, 1, 2)
        M[z] = P[st, k][z]
        z2 = (su > 0) & (su <= alt[None, :]); M[z2] = P[st, np.where(su >= alt[None, :], 3, 2)][z2]
        bordo = m & (sotto(~m[::-1], 4)[::-1] > 0)                                    # gli ultimi 4 pixel davanti
        luc = np.repeat(r.random(W), r.integers(1, 4, W))[:W][None, :] + (righe(seme + 5, 3, 3) - 0.5)
        M[bordo & (luc > 0.42)] = P[S, 4][bordo & (luc > 0.42)]
        M[bordo & (luc <= 0.42) & (luc > 0.2)] = P[S, 3][bordo & (luc <= 0.42) & (luc > 0.2)]
    else:
        bordo = m & (sotto(~m[::-1], 1)[::-1] > 0); q = righe(seme + 5, 9, 9) > 0.42
        M[bordo & q] = (104, 92, 66)
        dietro = m & (sotto(~m, 2) > 0); q = righe(seme + 6, 12, 6) > 0.5
        M[dietro] = FANGO[1]; M[dietro & q & (sotto(~m, 2) == 1)] = ACQUA[5]


def ciuffo(M, x, y, alto, P, r, dove=None):
    """un ciuffo d'erba: lame a ventaglio, scure al piede e chiare in punta, la luce da sinistra"""
    n = int(r.integers(5, 9))
    for i in range(n):
        a = (i / (n - 1.0) - 0.5) * 1.9 + (r.random() - 0.5) * 0.2; h = alto * (1 - 0.35 * abs(a)) * r.uniform(0.8, 1.1)
        for s in range(int(h) + 1):
            u = s / h; px = int(round(x + a * alto * 0.55 * u ** 1.6)); py = int(round(y - s))
            if 0 <= px < W and 0 <= py < H and (dove is None or dove[py, px]):
                M[py, px] = P[1 if u < 0.3 else 2 if u < 0.6 else 4 if (a < 0.2 and u > 0.75) else 3]
                if u < 0.45 and px + 1 < W: M[py, px + 1] = P[1]


# ---------------------------------------------------------------- i pezzi
CORTECCIA = C((30, 26, 18), (52, 44, 29), (78, 66, 42), (106, 91, 58), (138, 121, 78), (168, 151, 102))
MUSCHIO = C((38, 54, 28), (60, 82, 38), (88, 112, 48), (122, 146, 64))
SASSO = C((36, 40, 38), (58, 62, 56), (84, 88, 78), (112, 114, 98), (142, 142, 122))


def radice(seme, w, h, dorso, gambe):
    """una radice che esce dal fango e ci rientra: il dorso nodoso e storto, le gambe che se ne staccano e si aprono
    come dita; ogni tratto un tubo coi toni netti della corteccia, la luce da sopra a sinistra, il muschio sul dorso a
    chiazze che pendono. dorso e gambe: punti (x, y, mezza grossezza)"""
    r = np.random.default_rng(seme); A = np.zeros((h, w, 4)); Y, X = np.mgrid[0:h, 0:w].astype(float)
    nm = ndimage.zoom(r.random((h // 4 + 3, w // 6 + 3)), (4, 6), order=1)[:h, :w]; fine = r.random((h, w))

    def tratto(P, muschio):
        P = np.array(P, float); n = 26 * (len(P) - 1); t = np.linspace(0, len(P) - 1, n); i = np.minimum(t.astype(int), len(P) - 2); u = (t - i)[:, None]
        p = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])                   # Catmull-Rom: passa per i punti
        a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
        q = 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
        g = np.maximum(q[:, 2] * (1 + 0.16 * np.sin(np.linspace(0, len(P) * 3.4, n) + r.random() * 6)), 0.75)   # i nodi
        best = np.full((h, w), 9.0); dove = np.zeros((h, w), int)
        for k in range(n):
            e = np.hypot(X - q[k, 0], Y - q[k, 1]) / g[k]; z = e < best; best[z] = e[z]; dove[z] = k
        m = best <= 1
        T = np.gradient(q[:, :2], axis=0); T /= np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-6
        nx = (X - q[dove, 0]) / g[dove]; ny = (Y - q[dove, 1]) / g[dove]
        l = 0.50 - 0.30 * nx - 0.52 * ny; tr = nx * -T[dove, 1] + ny * T[dove, 0]
        l = l + np.where(np.abs((tr * 1.6 + 0.35 * np.sin(dove / 7.0)) % 1 - 0.5) < 0.14, -0.20, 0.04) * (g[dove] > 2.2)   # le fibre
        c = CORTECCIA[np.clip((l * 6).astype(int), 0, 5)]
        if muschio:
            mu = (ny < 0.10 + (nm - 0.5) * 1.7 + (fine - 0.5) * 0.4) & (nm > 0.36)
            c[mu] = MUSCHIO[np.clip((l * 4 - 0.2 + (fine > 0.8) * 0.8).astype(int), 0, 3)][mu]
        A[m, :3] = c[m]; A[m, 3] = 255
        if muschio:
            for x in range(2, w - 2):                                            # il muschio che pende
                col = np.nonzero(m[:, x] & mu[:, x])[0]
                if len(col) and r.random() < 0.13:
                    y = col.max()
                    for j in range(int(r.integers(2, 6))):
                        if y + j < h: A[y + j, x] = (*MUSCHIO[0 if j else 1], 255)
    for gm in gambe: tratto(gm, False)
    tratto(dorso, True)
    return A.astype(np.uint8)


def sasso(seme, w, h, muschio):
    """un sasso tondo, piatto sotto: le facce a toni netti, il muschio in cima"""
    r = np.random.default_rng(seme); Y, X = np.mgrid[0:h, 0:w].astype(float)
    u = (X - w / 2 + 0.5) / (w / 2); v = (Y - h * 0.56) / (h * 0.56); a = np.arctan2(v, u)
    bordo = 1 + 0.07 * np.sin(a * 3 + r.random() * 6) + 0.05 * np.sin(a * 5 + r.random() * 6)
    m = (np.hypot(u, v) < bordo) & (Y < h - 1 + 0.0)
    n = ndimage.zoom(r.random((h // 4 + 3, w // 5 + 3)), (4, 5), order=1)[:h, :w]
    l = 0.50 - 0.34 * u - 0.52 * v + (n - 0.5) * 0.42
    c = SASSO[np.clip((l * 5).astype(int), 0, 4)]
    z = (v < -0.18 + (n - 0.5) * 1.3) & (r.random() < 2) if muschio else np.zeros_like(m)
    c[z] = MUSCHIO[np.clip((l * 3.6).astype(int), 0, 3)][z]
    return np.dstack([c, m * 255.0]).astype(np.uint8)


# le radici e i sassi: seme e misura, poi dove stanno (centro in basso)
RADICI = {
    'radice_1': (3, 118, 50, [(3, 45, 3.0), (12, 34, 4.0), (25, 23, 4.8), (38, 12, 5.4), (56, 9, 5.6), (73, 14, 4.8), (85, 26, 3.8), (99, 31, 3.0), (115, 40, 1.6)],
                 [[(24, 23, 3.4), (27, 32, 2.8), (21, 40, 2.2), (17, 48, 1.4)], [(38, 14, 3.4), (45, 24, 2.8), (42, 35, 2.4), (47, 47, 1.4)],
                  [(44, 30, 1.8), (53, 38, 1.5), (60, 46, 1.0)], [(72, 15, 3.0), (70, 27, 2.4), (77, 37, 1.9), (73, 47, 1.2)], [(86, 26, 2.4), (92, 36, 1.8), (89, 46, 1.0)]]),
    'radice_2': (8, 88, 38, [(2, 33, 2.6), (11, 21, 3.6), (24, 11, 4.4), (39, 12, 4.4), (52, 20, 3.6), (68, 23, 2.6), (86, 33, 1.4)],
                 [[(12, 21, 2.6), (19, 28, 2.0), (14, 36, 1.2)], [(38, 13, 2.8), (43, 23, 2.2), (36, 34, 1.4)], [(41, 24, 1.6), (50, 30, 1.2), (53, 36, 0.9)], [(54, 20, 2.2), (61, 29, 1.6), (58, 36, 1.0)]]),
    'radice_3': (14, 128, 42, [(2, 37, 3.0), (15, 28, 4.2), (32, 25, 4.8), (49, 15, 5.2), (68, 9, 5.4), (86, 14, 4.6), (97, 25, 3.6), (110, 27, 2.6), (126, 36, 1.4)],
                 [[(32, 26, 3.0), (38, 33, 2.2), (33, 40, 1.4)], [(67, 11, 3.4), (73, 21, 2.8), (68, 32, 2.0), (72, 40, 1.2)], [(72, 23, 1.9), (81, 31, 1.5), (84, 39, 1.0)],
                  [(88, 15, 2.8), (92, 27, 2.0), (88, 38, 1.2)], [(98, 25, 2.2), (106, 35, 1.5), (104, 41, 0.9)]]),
    'radice_4': (21, 70, 32, [(2, 28, 2.4), (13, 16, 3.4), (28, 8, 4.0), (43, 13, 3.4), (55, 21, 2.2), (68, 28, 1.2)],
                 [[(27, 9, 2.6), (32, 18, 2.0), (26, 30, 1.2)], [(44, 13, 2.2), (47, 23, 1.6), (42, 31, 1.0)], [(12, 17, 2.0), (18, 24, 1.5), (15, 31, 0.9)]])}
SASSI = {'sasso_1': (2, 30, 19, True), 'sasso_2': (5, 40, 24, True), 'sasso_3': (9, 22, 14, False), 'sasso_4': (12, 17, 11, True)}
POSTI = [('radice_1', 398, 390), ('radice_2', 528, 288), ('radice_3', 792, 286), ('radice_4', 84, 606), ('radice_2', 1012, 266), ('radice_4', 262, 304),
         ('sasso_2', 226, 390), ('sasso_1', 306, 456), ('sasso_4', 330, 462), ('sasso_2', 1190, 330), ('sasso_1', 128, 508), ('sasso_3', 152, 514),
         ('sasso_2', 912, 470), ('sasso_4', 940, 476), ('sasso_1', 1120, 560), ('sasso_3', 446, 596), ('sasso_1', 756, 486), ('sasso_4', 738, 494), ('sasso_3', 262, 592)]
CANNE = [(300, 420, 0), (322, 428, 2), (468, 440, 1), (448, 436, 0), (404, 556, 1), (386, 560, 2), (556, 452, 0), (574, 446, 2), (742, 408, 1), (764, 404, 0),
         (1016, 352, 0), (1036, 350, 1), (900, 392, 2), (918, 388, 1), (232, 516, 1), (252, 512, 0), (76, 474, 2), (54, 478, 1), (20, 466, 0), (28, 560, 1),
         (1128, 382, 2), (1246, 336, 1), (180, 604, 2), (160, 610, 0), (300, 606, 1), (150, 372, 1), (134, 376, 2), (1262, 372, 0), (320, 632, 0), (338, 628, 2)]


def canne(k):
    """un gruppo di canne: lame alte che si piegano in punta e le spighe brune; alte come i fianchi di Lei"""
    r = np.random.default_rng(90 + k); w, h = 34, (40, 46, 33)[k]
    a = np.zeros((h, w, 4), np.uint8); P = np.vstack([ERBE[0], ERBE[1][3:4]]).astype(int)

    def punto(x, y, c):
        if 0 <= x < w and 0 <= y < h: a[y, x] = (*[int(v) for v in c], 255)
    for i in range((11, 13, 9)[k]):
        x0 = w / 2 + r.normal(0, 4.2); al = h * r.uniform(0.45, 0.93); pi = (x0 - w / 2) / 9.0 + r.normal(0, 0.35)
        ton = int(r.integers(0, 3))
        for s in range(int(al)):
            u = s / al; x = int(round(x0 + pi * 9 * u ** 2.2)); y = h - 1 - s
            punto(x, y, P[min(5, 1 + ton + (u > 0.55))])
            if u < 0.6: punto(x + 1, y, P[max(0, ton)])
    for i in range((2, 3, 1)[k]):                      # le spighe
        x = int(w / 2 + r.integers(-8, 9)); cima = int(r.integers(1, 7)); l = int(r.integers(8, 11))
        for y in range(cima, h - 4): punto(x, y, (74, 92, 46))
        for y in range(cima + 3, cima + 3 + l):
            punto(x - 1, y, (128, 84, 50)); punto(x, y, (98, 62, 38)); punto(x + 1, y, (62, 40, 28))
        punto(x, cima + 2, (128, 84, 50)); punto(x, cima + 3 + l, (62, 40, 28))
    return a


# le ninfee intere della palude dentro (indici in palude_ingresso_vita.json trovati per misura) e dove galleggiano
def ninfee():
    v = json.load(open(os.path.join(LIV, 'palude_ingresso_vita.json')))
    t = np.asarray(Image.open(os.path.join(LIV, v['ninfee'])).convert('RGBA'))
    buone = []
    for x0, y0, w, h, ax, ay, tipo in v['piante']:
        a = t[ay:ay + h, ax:ax + w]
        if tipo == 0 and 9 <= w <= 60 and 5 <= h <= 46 and (a[..., 3] > 0).mean() > 0.42: buone.append(a)
    fiori = [a for a in buone if (a[..., :3].astype(int).sum(2) > 600)[a[..., 3] > 0].mean() > 0.12]
    foglie = [a for a in buone if not any(a is f for f in fiori)]
    return sorted(fiori, key=lambda a: -a.size), sorted(foglie, key=lambda a: -a.size)


GALLEGGIANO = [(338, 446), (560, 372), (870, 316), (722, 338), (60, 440), (1066, 356), (420, 512), (236, 552), (1250, 300), (470, 326), (590, 330), (18, 536)]


def main(anteprima=None):
    repo = os.path.join(QUI, '..', '..')
    D = np.asarray(Image.open(io.BytesIO(subprocess.check_output(['git', '-C', repo, 'show', BASE + ':art/livelli/pozze.png'])))
                   .convert('RGB')).astype(float)
    bosco, isole, prato = pianta()
    lastre = vt.storta(vt.sagoma([('r', 619, 362, 682, 388), ('r', 624, 318, 664, 338), ('r', 655, 288, 681, 303), ('r', 620, 262, 640, 274)], H, W), 57, 5, 5)
    lastre &= ~bosco & ~prato & ~isole
    terra = bosco | isole | prato | lastre
    # ---- cosa resta del ricalco: il bosco, le radici, la pozza in fondo (il bordo a frastagli)
    fr = (righe(31, 26, 10) - 0.5) * 22 + (righe(32, 7, 4) - 0.5) * 12
    tieni = yy < linea([(0, 268), (120, 276), (240, 276), (330, 268), (420, 252), (470, 236), (540, 232), (600, 236), (700, 236), (760, 228),
                        (840, 240), (930, 236), (1010, 226), (1090, 238), (1180, 246), (1280, 250)]) + fr
    # ---- l'acqua: la luce cresce via dal bosco
    riva_b = linea([(0, 300), (400, 290), (520, 250), (580, 215), (730, 215), (850, 260), (1280, 285)])
    luce = np.clip((yy - riva_b - 10) / 190.0, 0, 1) * np.clip(0.35 + xx / 620.0, 0.35, 1)
    ia = superficie(luce)
    som = (np.abs(xx - 650) <= 33) & (yy > 206) & (yy < 430)     # la strada sott'acqua: il suo disegno, nei toni dell'acqua
    # ---- le rive (prima quelle in fondo) e i riflessi
    E, S, Q, pietra, T = erba(ndimage.binary_dilation(~prato, iterations=1))
    lu = T @ np.array([0.3, 0.59, 0.11]); rotta = righe(91, 16, 9) * 0.6 + righe(92, 6, 5) * 0.4
    fondo_ = np.clip((yy - 206) / 210.0, 0, 1)            # verso il bosco e' piu' profonda: si spegne
    som &= pietra & (rotta > 0.30 + 0.24 * (1 - fondo_))
    gra = np.where(lu > 150, 2, np.where(lu > 118, 1, np.where(lu < 84, -1, 0)))
    gra = np.where(fondo_ < 0.4, np.minimum(gra, 1), gra)
    ia = np.where(som, np.clip(ia + gra + 1, 0, 6), ia); M = ACQUA[ia].copy()
    fac = np.zeros((H, W), bool); rif = np.zeros((H, W), bool)
    for m, alto, seme, v in ((bosco, 12, 101, False), (isole, 9, 111, False), (lastre, 5, 117, False), (prato, 12, 121, True)):
        f, q = riva(M, m, alto, S, seme, v, SOTTO if m is lastre else TERRA); fac |= f; rif |= q
    rif &= ~terra & ~fac
    giu = np.maximum(ia - 2, 0); scuri = rif & (M == ACQUA[ia]).all(-1); M[scuri] = ACQUA[giu][scuri]
    # ---- le terre
    chiaro = np.clip((yy - 250) / 170.0, 0, 1)
    F = fango(chiaro)
    # il muschio e l'erba bagnata che riprendono il fango, a chiazze coi bordi di foglie
    mu = righe(65, 34, 13) * 0.62 + righe(66, 9, 5) * 0.26 + righe(67, 3, 3) * 0.12
    mu = mu > np.where(bosco, 0.60, 0.53) + 0.5 * np.clip((284 - yy) / 30.0, 0, 1)
    F[mu] = ERBE[0][Q][mu]; F[mu & ~np.roll(mu, -1, 0)] = ERBE[0][1]; F[mu & ~np.roll(mu, 1, 0)] = ERBE[0][4]
    M[bosco | isole] = F[bosco | isole]; M[prato] = E[prato]
    # le lastre che spuntano: la strada com'e', col muschio, un poco bagnata
    sec = pietra & lastre; M[sec] = T[sec] * 0.86; M[lastre & ~pietra] = ERBE[0][Q][lastre & ~pietra]
    orli(M, bosco, S, 131, False); orli(M, isole, S, 141, False); orli(M, prato & ~pietra, S, 151, True)
    ombra = prato & (sotto(~prato, 3) > 0) & (S == 0)
    # ---- ciuffi: fitti sul bagnato, radi sul prato
    r = np.random.default_rng(171); P = np.stack(ERBE)
    posti = [(int(r.integers(8, W - 8)), int(r.integers(300, H - 4))) for _ in range(900)]
    for x, y in sorted(posti, key=lambda p: p[1]):
        if prato[y, x] and prato[max(0, y - 2):y + 3, x - 3:x + 4].all() and r.random() < (0.5, 0.26, 0.05)[S[y, x]]:
            ciuffo(M, x, y, int(r.integers(6, 12)), P[S[y, x]], r)
        elif isole[y, x] and r.random() < 0.16:
            ciuffo(M, x, y, int(r.integers(4, 8)), P[0], r)
    # ---- il ricalco sopra: solo dov'e' bosco o pozza in tutti e due
    r_ = slice(186, 232), slice(386, 430)               # un ciuffo acceso del ricalco (ai piedi di un nostro cespuglio tolto)
    acceso = ndimage.binary_dilation((D[r_][..., 1] - D[r_][..., 0] > 22) & (D[r_][..., 1] - D[r_][..., 2] > 12), iterations=3)
    D[r_][acceso] = D[186:232, 340:384][acceso]
    acqua_d = (D[..., 2] - D[..., 0] >= 10)
    v = tieni & (bosco | (~terra & ~fac)) & ~((yy > 214) & ~bosco & ~acqua_d & (xx > 450) & (xx < 850))
    v |= yy < 206
    M[v] = D[v]
    # ---- i pezzi
    os.makedirs(os.path.join(LIV, G), exist_ok=True)
    pezzi, piedi = [], []
    figure = {n: radice(*v_) for n, v_ in RADICI.items()}; figure.update({n: sasso(*v_) for n, v_ in SASSI.items()})
    for n, a in figure.items():
        Image.fromarray(a, 'RGBA').save(os.path.join(LIV, G + n + '.png'))
    for n, x, y in POSTI:
        h, w = figure[n].shape[:2]; pezzi.append([G + n + '.png', x, y, w // 2, h - 1])
        piedi.append((x, y - 3, w * 0.46, 6 if n.startswith('radice') else 5))
        o = ((xx - x - 4) / (w * 0.52)) ** 2 + ((yy - y) / (h * 0.13 + 1.5)) ** 2 < 1
        M[o & ~v] = M[o & ~v] * 0.68
    for k in range(3):
        Image.fromarray(canne(k), 'RGBA').save(os.path.join(LIV, G + 'canne_%d.png' % (k + 1)))
    alt = [canne(k).shape for k in range(3)]
    for x, y, k in CANNE:
        pezzi.append([G + 'canne_%d.png' % (k + 1), x, y, 17, alt[k][0] - 1])
        o = ((xx - x - 2) / 11.0) ** 2 + ((yy - y) / 3.0) ** 2 < 1; M[o] = M[o] * 0.74
        piedi.append((x, y - 1, 7, 3))
    # ---- le ninfee sull'acqua
    fondo = M.copy(); gal = np.zeros((H, W), bool)
    fiori, foglie = ninfee(); acqua = ~terra & ~fac & (yy > 200)
    libera = ndimage.binary_erosion(acqua, iterations=4)
    for i, (x, y) in enumerate(GALLEGGIANO):
        for k, (a, dx, dy) in enumerate(((fiori[i % len(fiori)] if i % 2 == 0 else foglie[i % 6], 0, 0), (foglie[(i * 3 + 1) % 9], 22, 9), (foglie[(i * 5 + 2) % 12], -20, 11), (foglie[(i * 2 + 5) % 14], 6, 17))):
            h, w = a.shape[:2]; x0, y0 = x + dx - w // 2, y + dy - h // 2
            if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H: continue
            m = a[..., 3] > 0
            if not libera[y0:y0 + h, x0:x0 + w][m].all() or gal[y0:y0 + h, x0:x0 + w][m].any(): continue
            c = a[..., :3].astype(float); k_ = 0.62 + 0.38 * luce[y, x]
            M[y0:y0 + h, x0:x0 + w][m] = (c * np.array([k_, k_, k_ * 0.98]))[m]; gal[y0:y0 + h, x0:x0 + w] |= m
    salva(M, fondo, v, bosco, terra, fac, prato & ~pietra, S, gal, piedi, pezzi, anteprima)


def salva(M, fondo, v, bosco, terra, fac, prato, S, gal, piedi, pezzi, anteprima):
    import pozze as pz
    M = np.clip(np.rint(M), 0, 255).astype(np.uint8)
    Image.fromarray(M).save(os.path.join(LIV, 'pozze.png'), optimize=True)
    acqua = ~terra & ~fac

    def maschera(m, nome):
        a = np.zeros((H, W, 4), np.uint8); a[m] = 255; Image.fromarray(a, 'RGBA').save(os.path.join(LIV, 'pozze' + nome), optimize=True)
    # dove si cammina: tutto sotto gli alberi (Bru: "tutto il pavimento percorribile fino agli alberi solidi")
    bx, by = zip(*pz.BOSCO)
    ok = yy >= np.interp(xx, bx, by)
    pol = vt.sagoma([('p', pz.POZZA)], H, W)
    ok |= pol & acqua
    vecchi = np.asarray(Image.open(io.BytesIO(subprocess.check_output(['git', '-C', os.path.join(QUI, '..', '..'), 'show', BASE + ':art/livelli/pozze_passi.png']))).convert('RGBA'))[..., 3] > 0
    ok[:250] &= vecchi[:250]                            # la pozza in fondo: come prima (le sue ninfee)
    ok[250:, :66] = False                               # a sinistra il buio del bosco
    for x, y, rx, ry in piedi:
        ok &= ~(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 < 1)
    ok &= ~ndimage.binary_dilation(gal, iterations=2)
    ok = pz.apri(ok, 'destra', 262, H)
    ok = pz.principale(ok)
    print('verso la palude:', 'si passa' if pz.passaggio(ok) else 'CHIUSO', '- si cammina su', int(ok.sum()))
    maschera(ok, '_passi.png')
    ag = ndimage.binary_dilation(acqua & (yy > 96) & (pol | (yy > 206)), iterations=1)
    maschera(ag, '_guado.png'); maschera(prato, '_prato.png')
    onde = ndimage.binary_erosion(acqua & (yy > 100) & (pol | (yy > 206)), iterations=3)
    nota = "Scritto da strumenti/livelli/pozze_terra.py: non toccare a mano."
    # i fiori in piedi, a gruppetti sull'erba asciutta (margherita, ranuncolo, salvia e le piccole: l'ordine di fiori.py)
    r = np.random.default_rng(205); fiori = []; lib = ndimage.binary_erosion(prato & (S == 2), iterations=7) & ok
    for _ in range(4000):
        x, y = int(r.integers(8, W - 8)), int(r.integers(300, H - 6))
        if len(fiori) > 95: break
        if lib[y, x] and righe(206, 60, 40)[y, x] > 0.52:
            k = 0 if righe(207, 90, 60)[y, x] < 0.45 else 1 if righe(207, 90, 60)[y, x] < 0.62 else 2
            fiori.append([x, y, k + (3 if r.random() < 0.5 else 0)]); lib[max(0, y - 7):y + 8, max(0, x - 9):x + 10] = False
    with open(os.path.join(LIV, 'pozze_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": sorted(fiori, key=lambda q: (q[1], q[0]))}, f); f.write('\n')
    with open(os.path.join(LIV, 'pozze_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede nel disegno].",
                   "pezzi": sorted(pezzi, key=lambda p: p[2])}, f, indent=1, ensure_ascii=False); f.write('\n')
    # la vita: l'acqua che si muove, le piante che galleggiano (quelle del disegno nella pozza in fondo e le nostre), i
    # raggi, la nebbiolina
    import vita_palude as vp
    ac = acqua & (yy > 96) & (pol | (yy > 206))
    vecchie = vp.piante(M, ac, 'pozze') & (yy < 236) & pol
    sotto_ = vp.riempi_rgb(M, vecchie, ac); f_ = np.clip(np.rint(fondo), 0, 255).astype(np.uint8); f_[vecchie] = sotto_[vecchie]
    vp.fai('pozze', dati=dict(acqua=ac, piante=gal | vecchie, onde=onde, fondo=f_))
    if anteprima:
        im = Image.fromarray(M).convert('RGBA')
        for n, x, y, px, py in sorted(pezzi, key=lambda p: p[2]):
            a = Image.open(os.path.join(LIV, n)).convert('RGBA'); im.paste(a, (x - px, y - py), a)
        im.convert('RGB').save(anteprima)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
