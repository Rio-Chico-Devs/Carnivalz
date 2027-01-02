"""Sotto la grande casa: la stanza del boss (1 gennaio 2027; Bru: "creiamo la stanza del boss, lungo cammino verso l'altare, al
passaggio si accendono le candele sparte ai lati della stanza sono sparse in modo disordinato come in un luogo di culto, poi
l'altare a tre piani di strana forma geometrica ... per terra sui primi gradini dell'altare il boss, la bambola che non si muove
ancora, metti anche il resto degli oggetti che sai"; poi v237: "la stanza boss non deve essere distorta, va fatto meglio un po il
tutto e' carino ma la zona con la porta non deve essere warpata").

    /usr/bin/python3 -I strumenti/livelli/casa_altare.py [cartella_prove]      (15 s, dai pezzi della casa)

Tutto dritto, sulla griglia della scacchiera (30): niente e' piegato ne' girato. La navata sale all'abside in tre ripiani, con una
cappella per lato a ogni ripiano (la parete che si vede di fronte, un ritratto ricucito, le offerte); i muri attorno sono quelli delle
altre stanze (la parete di fondo in piccolo, ci.MURI). In fondo la porta enorme del gioco nel suo muro di pietra. L'altare e' la
costruzione della lavagna dello studio: una stella, un pentagono, una stella; i lati hanno solo le pendenze del pentagono, che viste
di tre quarti sono 0, 1:2 e 2:1: righe di pixel regolari. Le candele: gruppi sparsi (casa_sotto_pezzi.py), spente; la pagina le
accende quando Lei passa. Poi casa_stanze.py (le uscite)."""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_cantina as cc         # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402

ART = ci.ART
ZONA = 'casa_altare'
LUCE = sp.LUCE
Q = 30                                            # il quadro della scacchiera: tutto cade su questa griglia
W, H = 1440, 2790
CX, CY = 720, 772                                 # l'asse della stanza e il centro dell'altare
LATO = 54                                         # lo spessore dei muri visti da sopra (ci.MURI)
# l'abside: in mezzo la parete della porta enorme (piede SU), ai lati due pareti piu' avanti e piu' basse (piede ALI)
SU, ALI, GIU = 330, 450, 1170
CORO = (345, 1095)
ABS = (165, 1275)
ALTA_CORO, ALTA_ALI, ALTA_CAP = 300, 210, 158
NAV = (495, 945)                                  # la navata: 15 quadri
FINE = 2700                                       # la porta da cui si arriva
GRADINATE = [2175, 1650]                          # dove la navata sale: il piede di ogni gradinata
CAPPELLE = [2475, 1950, 1440]                     # il piede della parete di fondo delle cappelle (una per lato)
FONDA, LARGA_CAP = 120, 180                       # quanto sono profonde e larghe
VIOLA = [(0, (9, 6, 13)), (50, (26, 20, 34)), (90, (50, 40, 62)), (130, (80, 68, 92)), (170, (116, 102, 126)), (210, (158, 146, 164))]
MALVA = [(0, (12, 9, 14)), (50, (36, 30, 40)), (90, (70, 60, 72)), (130, (108, 96, 106)), (170, (148, 136, 142)), (210, (190, 180, 180))]
OSSO = [(0, (16, 12, 12)), (50, (50, 42, 40)), (90, (96, 84, 74)), (130, (142, 128, 110)), (170, (184, 172, 148)), (210, (222, 214, 190))]
ROCCIA = [(0, (6, 5, 9)), (50, (18, 15, 24)), (90, (36, 31, 44)), (130, (58, 51, 66)), (170, (84, 75, 92)), (210, (118, 107, 124))]
FERRO = [(0, (5, 5, 8)), (40, (17, 16, 22)), (70, (33, 31, 41)), (100, (54, 51, 64)), (140, (88, 83, 100)), (200, (140, 133, 150))]
PIANO = 42                                        # quanto e' alto ogni piano dell'altare
OTTONE = ((66, 44, 24), (150, 108, 52), (206, 164, 92))


def rampa(rgb, R):
    l = rgb.astype(float) @ LUCE
    return np.stack([np.interp(l, [a for a, _ in R], [c[k] for _, c in R]) for k in range(3)], -1)


def tono(R, v):
    return tuple(int(round(float(np.interp(v, [a for a, _ in R], [c[k] for _, c in R])))) for k in range(3))


def liscio(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------------------------- i pavimenti
def scacchiera(nx, ny, rng):
    """i quadri bianchi e neri del foglio (solo quelli col bordo pulito)"""
    c = np.asarray(Image.open(os.path.join(ART, ci.CART, 'caselle.png')).convert('RGB'))
    T = [c[:, k * 30:(k + 1) * 30] for k in range(84)]

    def sana(t):
        l = t @ LUCE
        return abs(l[:, :3].mean() - l[:, 8:22].mean()) < 9 and abs(l[:, -3:].mean() - l[:, 8:22].mean()) < 9
    B, N = [t for t in T[:42] if sana(t)], [t for t in T[42:] if sana(t)]
    P = np.zeros((ny * 30, nx * 30, 3), np.uint8)
    for j in range(ny):
        for i in range(nx):
            q = B if (i + j) % 2 == 0 else N
            P[j * 30:j * 30 + 30, i * 30:i * 30 + 30] = np.rot90(q[rng.integers(len(q))], rng.integers(4))
    return P


def spenta(rgb):
    """la scacchiera un poco piu' sporca: il bianco verso l'osso, il nero verso il viola"""
    q = rgb.astype(float)
    return np.clip(np.where((q @ LUCE > 110)[..., None], q * [0.80, 0.77, 0.74], q * [1.0, 0.94, 1.06]), 0, 255).astype(np.uint8)


def lastre_(el, larga, alta, rng, sposta=(0, 0)):
    """le lastre di Bru (quelle pulite), dritte, alla loro misura"""
    ls = np.asarray(Image.open(os.path.join(ART, ci.CART, 'lastre.png')).convert('RGB'))
    L, passo = 38, el['lastre']['passo']
    S = np.zeros((alta + passo * 2, larga + passo * 2, 3), np.uint8); S[:] = (96, 90, 84)
    for y in range(0, alta + passo, passo):
        for x in range(0, larga + passo, passo):
            q = int(rng.integers(14))
            S[y + 1:y + 1 + L, x + 1:x + 1 + L] = np.rot90(ls[:, q * L:(q + 1) * L], rng.integers(4))
    a, b = sposta
    return S[b:b + alta, a:a + larga]


# --------------------------------------------------------------------------------------------- le pareti di fronte
def telo(el, larga, alta, carta, cose, seme, strappi=3):
    M = np.zeros((alta, larga, 3), np.uint8)
    st.parete(M, {'W': larga, 'muro': alta, 'lato': 20, 'carta': carta, 'strappi': strappi}, el, np.random.default_rng(seme))
    for n, x, y in cose:
        t = so.pezzo(n)
        ci._metti(M, t, x - t.shape[1] // 2, y)
    return M


def ruota():
    """il meccanismo circolare: la ruota della turbina dello Squarcio, intera (sotto il piedistallo la copriva)"""
    a = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/turbina.png')).convert('RGBA')).copy()
    cx, cy, r = RUOTA
    q = a[cy - r:cy + r + 1, cx - r:cx + r + 1].copy()
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    sotto = yy > 0.52 * r                          # la parte coperta dal piedistallo: quella di sopra, capovolta
    q[sotto] = q[::-1][sotto]
    q[np.hypot(xx, yy) > r + 0.4, 3] = 0
    q[..., :3] = np.where(q[..., 3:] > 127, np.clip(rampa(q[..., :3], FERRO) * 1.12, 0, 255), 0).astype(np.uint8)
    q[..., 3] = (q[..., 3] > 127) * 255
    return q


RUOTA = (126, 91, 82)


def sassi(w, h, B, rng):
    """un muro di blocchi largo w e alto h"""
    return cc.corsi(h // 15 + 1, w, B, rng)[0][:h]


def porta_enorme(el, w, h, rng):
    """la parete di fondo del coro: in mezzo il muro di pietra con la porta enorme, dritto fra due lesene; ai lati la carta"""
    M = telo(el, w, h, 'carta_cella', [], 21, 0)
    A, B = cc.blocchi()
    a0, a1 = w // 2 - PIETRA_L // 2, w // 2 + PIETRA_L // 2
    R = np.clip(rampa(sassi(PIETRA_L, h, B, rng), ROCCIA), 0, 255).astype(np.uint8)
    M[:, a0:a1] = R
    corn = np.clip(rampa(cc.righe(A, 277, 289, PIETRA_L), ROCCIA) * 1.25, 0, 255).astype(np.uint8)
    M[0:12, a0:a1] = corn
    M[12:16, a0:a1] = (M[12:16, a0:a1] * 0.55).astype(np.uint8)
    # le due lesene dove la pietra tocca la carta: un blocco per corso, col filo di luce a sinistra
    for x in (a0 - 11, a1 - 11):
        L = np.clip(rampa(sassi(22, h, B, rng), VIOLA) * 1.1, 0, 255).astype(np.uint8)
        M[:, x:x + 22] = L
        M[:, x] = tono(VIOLA, 150); M[:, x + 21] = tono(VIOLA, 24); M[:, x + 22:x + 26] = (M[:, x + 22:x + 26] * 0.6).astype(np.uint8)
        M[0:12, x - 3:x + 25] = np.clip(rampa(cc.righe(A, 277, 289, 28), VIOLA) * 1.2, 0, 255).astype(np.uint8)
        M[h - 14:, x - 3:x + 25] = np.clip(rampa(cc.righe(A, 277, 289, 28), VIOLA) * 1.0, 0, 255).astype(np.uint8)[[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 10, 10, 11]]
    # la porta: stipiti e architrave di pietra, due ante di lamiera coi chiodi
    dw, dh = 262, 272
    x0, y0 = w // 2 - dw // 2, h - dh
    S = np.clip(rampa(sassi(30, dh, B, rng), VIOLA) * 1.05, 0, 255).astype(np.uint8)
    M[y0:h, x0 - 30:x0], M[y0:h, x0 + dw:x0 + dw + 30] = S, S[:, ::-1]
    M[y0:h, x0 - 31] = M[y0:h, x0 + dw + 30] = tono(VIOLA, 20)
    M[y0:h, x0 - 30] = tono(VIOLA, 150); M[y0:h, x0 + dw + 29] = tono(VIOLA, 40)
    arc = np.clip(rampa(cc.righe(A, 277, 289, dw + 76), VIOLA) * 1.15, 0, 255).astype(np.uint8)
    M[y0 - 12:y0, x0 - 38:x0 + dw + 38] = arc
    m = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/muro.png')).convert('RGB'))
    lastra = m[13:69]                             # le lastre coi chiodi
    for lato in (0, 1):
        a = np.zeros((dh, dw // 2, 3), np.uint8)
        for j in range(dh // 56 + 1):
            q = lastra[:, 12 + (j * 78 + lato * 41) % 130:][:, :dw // 2][:max(0, dh - j * 56)]
            a[j * 56:j * 56 + q.shape[0], :q.shape[1]] = q
        a = np.clip(rampa(a, FERRO), 0, 255)
        a[:, :5] *= 1.25; a[:, 5] = tono(FERRO, 10); a[:, -6:-1] *= 1.18; a[:, -7] = tono(FERRO, 10); a[:5] *= 1.25; a[5] = tono(FERRO, 10)
        a = np.clip(a, 0, 255).astype(np.uint8)
        M[y0:h, x0 + lato * (dw // 2):x0 + lato * (dw // 2) + dw // 2] = a
    M[y0:h, w // 2 - 1:w // 2 + 1] = (3, 3, 5)                                       # dove le ante si toccano
    M[y0:y0 + 7, x0:x0 + dw] = (M[y0:y0 + 7, x0:x0 + dw] * 0.5).astype(np.uint8)     # l'ombra dell'architrave
    M[y0:h, x0:x0 + 5] = (M[y0:h, x0:x0 + 5] * 0.55).astype(np.uint8)
    r = ruota()
    ci._metti(M, np.dstack([np.full(r.shape[:2] + (3,), 4, np.uint8), r[..., 3:]]), w // 2 - r.shape[1] // 2 + 3, y0 + 52 + 4)
    ci._metti(M, r, w // 2 - r.shape[1] // 2, y0 + 52)
    return M


PIETRA_L = 420                                    # quanto e' largo il muro di pietra della porta


def muri(M, pav, carta, el, toni, fianchi=()):
    """i muri visti da sopra attorno al pavimento, come nelle altre stanze (ci.muri_carta), ma attorno a una pianta qualunque di
    angoli retti; la carta cambia da un tratto all'altro: carta = (H, W) con l'indice in CARTE (-1: niente muro). fianchi: dove il
    muro corre di fianco a una parete di fronte, [(x del pavimento piu' vicino, x0, x1, y0, y1)]. Torna dove e quanto lontano"""
    d = cv2.distanceTransform((~pav).astype(np.uint8), cv2.DIST_C, 3).astype(int)
    P = np.pad(d, 1, mode='edge')
    di_lato = np.abs(P[1:-1, 2:] - P[1:-1, :-2]) > np.abs(P[2:, 1:-1] - P[:-2, 1:-1])
    for xp, x0, x1, y0, y1 in fianchi:
        d[y0:y1, x0:x1] = np.abs(np.arange(x0, x1) - xp)[None]
        di_lato[y0:y1, x0:x1] = True
    Y, X = np.mgrid[:d.shape[0], :d.shape[1]]
    lungo = np.where(di_lato, Y, X)
    bois = ci._carica(el, 'boiserie')[..., :3]
    la, lb = ci._carica(el, 'listello_alto')[..., :3], ci._carica(el, 'listello')[..., :3]
    scuro, medio, chiaro = toni
    strati = [(bois, 64 - k) for k in range(19)] + [(lb, r) for r in (5, 3, 1, 0)] + [None] * 18 + \
        [(la, r) for r in (6, 4, 1, 0)] + [scuro, chiaro, chiaro] + [medio] * 4 + [scuro] * 2
    dove = np.zeros(d.shape, bool)
    for k, s in enumerate(strati, 1):
        q = (d == k) & (carta >= 0)
        dove |= q
        if s is None:
            for i, n in enumerate(CARTE):
                c = ci._carica(el, n)[..., :3]; u = q & (carta == i)
                M[u] = c[Y[u] % c.shape[0], X[u] % c.shape[1]]
        elif isinstance(s, tuple):
            M[q] = s[0][s[1], lungo[q] % s[0].shape[1]]
        else:
            M[q] = s
    M[(d == 1) & (carta >= 0)] = scuro
    return dove, d


CARTE = ('carta_vecchia', 'carta_cella', 'carta_damasco')


# --------------------------------------------------------------------------------------------- l'altare
PHI = (1 + 5 ** .5) / 2


def _verso(k):
    """le cinque direzioni del pentagono (una ogni 36 gradi) viste di tre quarti, con la pendenza dei pixel: 0, 1:2, 2:1"""
    return np.array([(1, 0), (2, -1), (1, -2), (-1, -2), (-2, -1), (-1, 0), (-2, 1), (-1, 2), (1, 2), (2, 1)][k % 10], float)


def _giro(p, passi):
    P = [np.array(p, float)]
    for k, l in passi:
        q = min(k % 5, 5 - k % 5)
        P.append(P[-1] + _verso(k) * l / (1.0 if q == 0 else 2 / math.cos(math.pi / 5) if q == 1 else 1 / math.cos(2 * math.pi / 5)))
    return np.array(P)


def stella(R, cx, cy, scala):
    """la stella a cinque punte di raggio R, la punta lontana in alto; l'incavo davanti e' spianato, largo 'scala', per i gradini"""
    l = 2 * R * math.sin(2 * math.pi / 5) / PHI ** 2
    P = _giro((0, 0), [(8, l), (0, l), (6, l), (8, l), (4, l), (6, l), (2, l), (4, l), (0, l), (2, l)])[:-1] + [cx, cy - R * 0.69]
    i = [k for k in range(10) if abs(P[k][0] - cx) < 1 and P[k][1] > cy][0]
    v, s = P[i], scala / 2.0
    a, b = np.array([cx + s, v[1] + s / 2]), np.array([cx - s, v[1] + s / 2])
    return np.array(list(P[:i]) + [a, b] + list(P[i + 1:]))


def pentagono(R, cx, cy):
    """dritto: un lato davanti"""
    a = 2 * R * math.sin(math.pi / 5)
    P = _giro((0, 0), [(9, a), (7, a), (5, a), (3, a), (1, a)])[:-1]
    return P - [0, (P[:, 1].min() + P[:, 1].max()) / 2] + [cx, cy]


class Altare:
    def __init__(self, M, el, rng):
        self.M, self.el, self.rng = M, el, rng
        self.sagoma = np.zeros(M.shape[:2], bool)         # quello che l'altare copre
        self.A, self.B = cc.blocchi()

    def piano(self, P, R, k, seme):
        """un piano: P la pianta (sul terreno), R la rampa di colore; torna dove si cammina sopra"""
        M, h = self.M, PIANO
        HH, WW = M.shape[:2]
        P = np.round(P - [0, h * k]).astype(int)
        larga = P[:, 0].max() - P[:, 0].min() + 40
        F = np.concatenate([cc.righe(self.A, 277, 289, larga), cc.corsi(h // 15 + 1, larga, self.B, self.rng)[0]])[:h]
        zoc = np.clip(rampa(cc.righe(self.A, 277, 289, larga), R) * 0.9, 0, 255).astype(np.uint8)
        # l'ombra sul piano di sotto: la pianta spostata in basso a destra, due gradini
        base = np.zeros((HH, WW), np.uint8); cv2.fillPoly(base, [P], 1)
        for s, v in ((16, 0.78), (8, 0.62)):
            o = np.zeros_like(base); cv2.fillPoly(o, [P + [s, s // 2]], 1)
            o = (o > 0) & ~(base > 0); M[o] = (M[o] * v).astype(np.uint8)
        area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        G = P if area > 0 else P[::-1]
        facce = []
        for i in range(len(G)):
            a, b = G[i], G[(i + 1) % len(G)]
            if b[0] < a[0]:                                       # la normale guarda verso di noi
                facce.append((max(a[1], b[1]), b, a))
        for _, a, b in sorted(facce, key=lambda f: f[0]):
            n = b[0] - a[0]; pend = (b[1] - a[1]) / float(n)
            luce = 0.92 if abs(pend) < 0.1 else 1.04 if pend > 0 else 0.66          # di fronte, verso la luce, in ombra
            if abs(pend) > 1: luce = 1.0 if pend > 0 else 0.54
            for i in range(n + 1):                                # colonna per colonna: i corsi seguono il lato, niente e' stirato
                x = a[0] + i; y = int(math.floor(a[1] + pend * i + 0.5))
                c = rampa(F[:, (x - P[:, 0].min()) % larga], R)
                c[-6:] = zoc[2:8, (x - P[:, 0].min()) % larga]
                if abs(pend) > 1:                                 # sui lati ripidi ogni colonna scende di due: le righe spesse due
                    c[:-1] = np.where((c[1:] @ LUCE < c[:-1] @ LUCE)[:, None], c[1:], c[:-1])
                M[y - h + 1:y + 1, x] = np.clip(c * luce, 0, 255).astype(np.uint8)
                self.sagoma[y - h + 1:y + 1, x] = True
            for x, t in ((a[0], 190 if pend >= 0 else 60), (b[0], 30)):      # lo spigolo
                y = a[1] if x == a[0] else b[1]
                M[y - h + 1:y + 1, x] = tono(R, t * luce)
        T = P - [0, h]
        m = np.zeros((HH, WW), np.uint8); cv2.fillPoly(m, [T], 1)
        x0, y0, x1, y1 = T[:, 0].min(), T[:, 1].min(), T[:, 0].max() + 1, T[:, 1].max() + 1
        L = lastre_(self.el, x1 - x0, y1 - y0, np.random.default_rng(seme), ((20 - (CX - x0) % 40) % 40, 7))
        t = np.clip(rampa(L, R) * 0.95, 0, 255).astype(np.uint8)
        q = m[y0:y1, x0:x1] > 0
        M[y0:y1, x0:x1][q] = t[q]
        # la cornice: un listello chiaro sull'orlo, la fascia liscia, la riga scura; con gli stessi spigoli della pianta
        for s, v in ((8, 158), (3, 216), (1, 176)):
            self._orlo(m, s, tono(R, v), y0, y1, x0, x1)
        self._orlo(m, 8, tono(R, 40), y0, y1, x0, x1, True)
        self.sagoma |= m > 0
        return m > 0

    def _orlo(self, m, s, c, y0, y1, x0, x1, riga=False):
        """dipinge i pixel del ripiano a meno di s dall'orlo (misurati di tre quarti); riga: solo il filo subito dentro"""
        q = (m[y0 - 2:y1 + 2, x0 - 2:x1 + 2] > 0).astype(np.uint8)
        k = np.array([[(abs(u) + 1.35 * abs(v)) <= s + 0.4 for u in range(-s, s + 1)] for v in range(-s, s + 1)], np.uint8)
        d = cv2.erode(q, k, borderValue=0)
        if riga: q, d = d, cv2.erode(d, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)), borderValue=0)
        self.M[y0 - 2:y1 + 2, x0 - 2:x1 + 2][(q > 0) & (d == 0)] = c

    def scala(self, cx, larga, y_alto, pedate, R, alzate=None):
        """i gradini davanti a un piano: dall'orlo di sopra scendono di PIANO (o di quanto dicono le alzate)"""
        n = len(pedate)
        al = alzate or [int(round(PIANO * (i + 1) / (n + 1))) - int(round(PIANO * i / (n + 1))) for i in range(n + 1)]
        return gradini(self.M, self.sagoma, self.el, self.A, self.B, self.rng, cx, larga, y_alto, pedate, al, R)


def gradini(M, sagoma, el, A, B, rng, cx, larga, y_alto, pedate, alzate, R):
    """una rampa vista di fronte: alzate coi blocchi, pedate con le lastre, il filo di luce sullo spigolo; i gradini bassi si
    allargano di pedate[i][1]; torna [x0, y0, x1, y1]"""
    y = y_alto
    F = cc.corsi(3, larga + 160, B, rng)[0]
    L = lastre_(el, larga + 160, 80, rng, (9, 0))
    for i, a in enumerate(alzate):
        w = larga + 2 * sum(pedate[j][1] for j in range(i)); x0 = cx - w // 2
        r = np.clip(rampa(F[1 + 15 * (i % 3):][:a, 11 * i:11 * i + w], R) * 0.78, 0, 255).astype(np.uint8)
        M[y:y + a, x0:x0 + w] = r
        M[y, x0:x0 + w] = tono(R, 46); M[y + a - 1, x0:x0 + w] = tono(R, 24)
        M[y:y + a, x0] = tono(R, 130); M[y:y + a, x0 + w - 1] = tono(R, 30)
        sagoma[y:y + a, x0:x0 + w] = True
        y += a
        if i < len(pedate):
            p, piu = pedate[i]
            w += 2 * piu; x0 = cx - w // 2
            t = np.clip(rampa(L[4 + 13 * (i % 3):][:p, 17 * (i % 4):17 * (i % 4) + w], R) * 1.02, 0, 255).astype(np.uint8)
            M[y:y + p, x0:x0 + w] = t
            M[y:y + 2, x0:x0 + w] = tono(R, 74)
            M[y:y + p, x0] = tono(R, 180); M[y:y + p, x0 + w - 1] = tono(R, 70)
            M[y + p - 2, x0:x0 + w] = tono(R, 166); M[y + p - 1, x0:x0 + w] = tono(R, 214)
            sagoma[y:y + p, x0:x0 + w] = True
            y += p
    return [int(cx - larga // 2), int(y_alto), int(cx + larga // 2), int(y)]


# --------------------------------------------------------------------------------------------- la stanza
def pianta():
    """il pavimento: abside, navata, cappelle; e le pareti di fronte [(x0, x1, piede, alta)]"""
    p = np.zeros((H, W), bool)
    p[SU:GIU, CORO[0]:CORO[1]] = True
    p[ALI:GIU, ABS[0]:ABS[1]] = True
    p[GIU:FINE, NAV[0]:NAV[1]] = True
    fronti = [(CORO[0], CORO[1], SU, ALTA_CORO), (ABS[0], CORO[0], ALI, ALTA_ALI), (CORO[1], ABS[1], ALI, ALTA_ALI)]
    for y in CAPPELLE:
        for a, b in ((NAV[0] - LARGA_CAP, NAV[0]), (NAV[1], NAV[1] + LARGA_CAP)):
            p[y:y + FONDA, a:b] = True
            fronti.append((a, b, y, ALTA_CAP))
    return p, fronti


def toppa(M, el, x, y, nx, ny, che, rng, scasso):
    """un pezzo di un altro pavimento cucito sulla scacchiera: dritto, a quadri interi, coi punti rossi a cavallo del bordo;
    'scasso' toglie dei quadri agli angoli [(i, j)]"""
    import deforma as df
    T = so._tessuto(el, che, rng)
    m = np.zeros(M.shape[:2], bool)
    for j in range(ny):
        for i in range(nx):
            if (i, j) not in scasso: m[y + j * Q:y + j * Q + Q, x + i * Q:x + i * Q + Q] = True
    yy, xx = np.nonzero(m)
    M[m] = (T[(yy - y) % T.shape[0], (xx - x) % T.shape[1]] * 0.86).astype(np.uint8)
    c = m & ~(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    M[c] = (16, 10, 14)
    for yy_, xx_ in zip(*np.nonzero(c)):
        v = m[yy_, xx_ - 1] != m[yy_, xx_ + 1]; o = m[yy_ - 1, xx_] != m[yy_ + 1, xx_]
        if v and not o and (yy_ - y) % 15 == 7: df.punto(M, (xx_ - 5, yy_ - 1), (xx_ + 5, yy_ + 1))
        if o and not v and (xx_ - x) % 15 == 7: df.punto(M, (xx_ - 1, yy_ - 5), (xx_ + 1, yy_ + 5))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(5)
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    pav, fronti = pianta()
    A_, B_ = cc.blocchi()
    # ------------------------------------------------------------------------------------------ il pavimento
    K = spenta(scacchiera(W // Q + 1, H // Q + 1, rng))
    M[pav] = K[:H, 15:W + 15][pav] if K.shape[1] >= W + 15 else K[:H, :W][pav]
    lastre = np.clip(rampa(lastre_(el, W, H, rng, (20, 10)), VIOLA) * 0.92, 0, 255).astype(np.uint8)
    # le cappelle e il coro davanti alla porta: lastre di pietra viola, con una riga d'ottone dove finisce la scacchiera
    pietra = np.zeros((H, W), bool)
    for a, b, y, alta in fronti[3:]:
        pietra[y:y + FONDA, a:b] = True
    M[pietra] = lastre[pietra]
    for a, b, y, alta in fronti[3:]:
        x = b - 3 if a < CX else a                  # la soglia fra la cappella e la navata
        M[y:y + FONDA, x:x + 3] = np.array([OTTONE[0], OTTONE[2], OTTONE[1]], np.uint8)[None]
    for t in TOPPE:
        toppa(M, el, *t[:5], rng, t[5])
    # ------------------------------------------------------------------------------------------ i muri attorno, visti da sopra
    carta = np.zeros((H, W), int)
    carta[:] = 2                                     # la carta cambia dove la cornice di una cappella copre il muro
    carta[CAPPELLE[2] - ALTA_CAP:CAPPELLE[1] - ALTA_CAP] = 0; carta[CAPPELLE[1] - ALTA_CAP:CAPPELLE[0] - ALTA_CAP] = 1
    for a, b, y, alta in fronti[1:3]: carta[:y, a - LATO - 2:b + LATO + 2] = -1      # sopra l'abside non c'e' niente
    fianchi = []
    for a, b, y, alta in fronti[1:]:                # di fianco a una parete di fronte il muro sale fino alla sua cornice
        x0, x1, xp = (a - LATO, a, a) if a < CX else (b, b + LATO, b - 1)
        carta[:y, x0:x1] = np.where(carta[:y, x0:x1] >= 0, -1, carta[:y, x0:x1]) if y == ALI else carta[:y, x0:x1]
        carta[y - alta - LATO:y - alta, x0:x1] = -1
        carta[y - alta:y, x0:x1] = carta[y + 4, x0]
        fianchi.append((xp, x0, x1, y - alta, y))
    toni_ = st.parete(np.zeros((210, 300, 3), np.uint8), {'W': 300, 'muro': 210, 'lato': 20, 'carta': 'carta_cella', 'strappi': 0}, el, rng)
    varco = (slice(FINE, H), slice(CX - 42, CX + 42))   # la porta da cui si arriva: un varco nel muro davanti
    con_varco = pav.copy(); con_varco[varco] = True
    muro_su, d = muri(M, con_varco, carta, el, toni_, fianchi)
    # ------------------------------------------------------------------------------------------ le pareti di fronte
    vicina = np.full((H, W), 999.0)                 # quanto e' in alto ogni punto delle pareti (per la luce)
    vicina[muro_su] = d[muro_su] * 2.0
    for i, (a, b, y, alta) in enumerate(fronti):
        if i == 0: T = porta_enorme(el, b - a, alta, rng)
        else:
            c, cose = PARETI[i - 1]
            T = telo(el, b - a, alta, c, cose, 30 + i, 1 if i < 3 else 0)
        for n, x, yy_ in CORO_COSE if i == 0 else ():
            t = so.pezzo(n); ci._metti(T, t, x - t.shape[1] // 2, yy_)
        M[y - alta:y, a:b] = T
        vicina[y - alta:y, a:b] = np.arange(alta, 0, -1)[:, None]
        M[y - 1:y, a:b] = (14, 10, 12)
    # la testata del muro dove le ali vengono avanti: lo spessore, fra la parete bassa e quella della porta
    for x0, x1 in ((CORO[0] - 16, CORO[0]), (CORO[1], CORO[1] + 16)):
        L = np.clip(rampa(sassi(16, ALI - SU + ALTA_CORO, B_, rng), VIOLA), 0, 255).astype(np.uint8)
        M[SU - ALTA_CORO:ALI, x0:x1] = L
        M[SU - ALTA_CORO:ALI, x0] = tono(VIOLA, 120); M[SU - ALTA_CORO:ALI, x1 - 1] = tono(VIOLA, 16)
        vicina[SU - ALTA_CORO:ALI, x0:x1] = np.minimum(300, np.arange(ALI - SU + ALTA_CORO, 0, -1))[:, None]
    # l'ombra dei muri sul pavimento
    f = (~pav).astype(np.uint8)
    for s, v_ in ((10, 0.74), (4, 0.58)):
        o = np.zeros_like(pav); o[s:] = ~pav[:-s]
        o |= np.roll(~pav, s // 2, 1); o &= pav
        M[o] = (M[o] * v_).astype(np.uint8)
    # ------------------------------------------------------------------------------------------ le gradinate della navata
    larga = NAV[1] - NAV[0]
    salite = []
    for y in GRADINATE:
        alz, ped = [10, 10, 10], [(13, 0), (13, 0)]
        y0 = y - sum(alz) - 26
        g = np.zeros((H, W), bool)
        gradini(M, g, el, A_, B_, rng, CX, larga, y0, ped, alz, VIOLA)
        M[y0 - 3:y0, NAV[0]:NAV[1]] = np.array([tono(VIOLA, 60), tono(VIOLA, 160), tono(VIOLA, 214)], np.uint8)[:, None]
        for s, v_ in ((9, 0.72), (4, 0.56)):
            M[y:y + s, NAV[0]:NAV[1]] = (M[y:y + s, NAV[0]:NAV[1]] * v_).astype(np.uint8)
        salite.append((y0, y))
    # ------------------------------------------------------------------------------------------ il pentagono d'ottone attorno all'altare
    PE = np.round(pentagono(R1 * 1.0, CX, CY)).astype(int)
    S1 = stella(R1, CX, CY, 132)
    punte = [S1[np.argmin(S1[:, 1])], S1[np.argmax(S1[:, 0])], max((p for p in S1 if p[0] > CX), key=lambda p: p[1]),
             max((p for p in S1 if p[0] < CX), key=lambda p: p[1]), S1[np.argmin(S1[:, 0])]]
    PE = np.round(np.array([CX, CY]) + (np.array(punte) - [CX, CY]) * 1.045).astype(int)
    for s, c in ((1, OTTONE[0]), (0, OTTONE[1])):
        q = np.zeros((H, W), np.uint8); cv2.polylines(q, [PE + [0, s]], True, 1, 2 if s == 0 else 3)
        q = (q > 0) & pav; M[q] = c
    q = np.zeros((H, W), np.uint8); cv2.polylines(q, [PE], True, 1, 1); M[(q > 0) & pav] = OTTONE[2]
    # ------------------------------------------------------------------------------------------ l'altare
    AL = Altare(M, el, rng)
    R_1 = AL.piano(S1, VIOLA, 0, 61)
    y1 = int(round(S1[[abs(p[0] - CX) < 70 and p[1] > CY for p in S1]][:, 1].max())) - PIANO
    s1 = AL.scala(CX, 132, y1, [(9, 2), (11, 6), (29, 16)], VIOLA)
    visto1 = R_1.copy(); prima = AL.sagoma.copy(); AL.sagoma[:] = False
    S2 = pentagono(R2, CX, CY - 2)
    R_2 = AL.piano(S2, MALVA, 1, 62)
    y2 = int(round(S2[:, 1].max())) - 2 * PIANO
    s2 = AL.scala(CX, 92, y2, [(8, 0), (8, 2), (9, 3)], MALVA)
    visto1 &= ~AL.sagoma; sopra1 = AL.sagoma.copy()
    visto2 = R_2.copy(); AL.sagoma[:] = False
    S3 = stella(R3, CX, CY - 4, 64)
    R_3 = AL.piano(S3, OSSO, 2, 63)
    y3 = int(round(S3[[abs(p[0] - CX) < 40 and p[1] > CY for p in S3]][:, 1].max())) - 3 * PIANO
    s3 = AL.scala(CX, 64, y3, [(7, 0), (8, 2), (8, 3)], OSSO)
    visto2 &= ~AL.sagoma; visto1 &= ~AL.sagoma
    sagoma = prima | sopra1 | AL.sagoma
    # ------------------------------------------------------------------------------------------ la passatoia, dalla porta ai gradini
    c = so.corsia(el, 2400)
    y_fine = s1[3]
    libera = np.zeros(H, bool); libera[y_fine:H - 6] = True
    M[y_fine:H - 6, CX - 37:CX + 37] = c[:H - 6 - y_fine]
    for y0, y in salite:                            # sui gradini si piega: la pedata un poco piu' chiara, l'alzata in ombra
        yy_ = y0
        for a, p in zip([10, 10, 10], [13, 13, 0]):
            M[yy_:yy_ + a, CX - 37:CX + 37] = (M[yy_:yy_ + a, CX - 37:CX + 37] * 0.62).astype(np.uint8)
            if p: M[yy_ + a + p - 2:yy_ + a + p, CX - 37:CX + 37] = np.clip(M[yy_ + a + p - 2:yy_ + a + p, CX - 37:CX + 37] * 1.3, 0, 255).astype(np.uint8)
            yy_ += a + p
        M[y:y + 5, CX - 37:CX + 37] = (M[y:y + 5, CX - 37:CX + 37] * 0.66).astype(np.uint8)
    M[H - 6:] = so.NERO
    M[y_fine:y_fine + 7, CX - 96:CX + 96] = (M[y_fine:y_fine + 7, CX - 96:CX + 96] * 0.62).astype(np.uint8)
    filo_rosso(M, pav | con_varco, y_fine)

    # ------------------------------------------------------------------------------------------ dove si cammina
    lontano = cv2.distanceTransform(np.pad(pav.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    ok = pav & (lontano > 11) & (cv2.dilate(sagoma.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0)
    ok[FINE - 20:H - 8, CX - 32:CX + 32] = True
    for v, (x0, y0, x1, y1_), orlo in ((visto1, s1, 6), (visto2, s2, 10), (R_3, s3, 10)):
        dd = cv2.distanceTransform(np.pad(v.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
        ok |= dd > orlo
        ok[y0 - 15:y1_ + 14, x0 + 9:x1 - 9] = True                                          # la sua rampa, fino al ripiano sotto
    ok[s2[3] - 7:s2[3] + 9, s2[0] - 16:s2[2] + 16] = True                                     # dai piedi della seconda scala si va sui bracci della stella
    # ------------------------------------------------------------------------------------------ le cose
    E = so.sotto_json()
    pezzi, candele = [], []

    def metti(f, x, y, rx=0, ry=0, piede=None):
        t = so.pezzo(f); h, w = t.shape[:2]
        px, py = piede or (w // 2, h)
        pezzi.append([f if f.endswith('.png') else ci.CART + f + '.png', int(x), int(y), int(px), int(py)])
        if rx:
            so.ellisse_chiusa(ok, x, y - ry * 0.4, rx, ry)

    def candela(nome, x, y, **q):
        p, g = so.gruppo_candele(E, nome, x, y, **q)
        pezzi.append(p); candele.append(g)
        w = E[nome]['w']
        so.ellisse_chiusa(ok, x, y - 1, w / 2 + 7, 9 if w < 40 else 13)
    sotto = 'pezzi/casa/sotto/'
    # la bambola, buttata su un fianco sui primi gradini
    boss = [CX - 6, s1[3] - 13]
    metti(sotto + 'bambola.png', *boss, 38, 13, (30, 33))
    # sull'altare: la fotografia, le lettere mai spedite, la bottiglia, le candele consumate
    cima = int(CY - 4 - 3 * PIANO - 0.69 * R3 + 2 * R3 * math.sin(2 * math.pi / 5) / PHI ** 2 * 0.65)    # dove comincia il braccio lontano della stella
    foto = [CX, cima + 6]
    metti(sotto + 'foto.png', foto[0], foto[1], 34, 9)
    lett = [CX - 38, cima + 42]                                              # di fianco: davanti alla fotografia ci si sta in piedi
    metti(sotto + 'lettere.png', *lett, 30, 9)
    metti(sotto + 'bottiglia_vino.png', CX + 46, cima + 20, 9, 6)
    for i, (nome, x, y) in enumerate(ALTARE_CANDELE):                       # si accendono tutte insieme, un giro dal basso in alto
        candela(nome, CX + x, CY + y)
        candele[-1]['da'], candele[-1]['dopo'], candele[-1]['r'] = ALTARE_DA, round(0.17 * max(0, i - 1), 2), 0
    for f, x, y in ALTARE_STATUE:
        metti(f, CX + x, CY + y, 26, 10)
    for f, x, y in COLONNE:
        metti(f, x, y, 22, 11)
        if x != CX: metti(f, 2 * CX - x, y, 22, 11)
    for f, x, y in GIOCATTOLI:
        f = 'pezzi/casa/peluche/%s.png' % f
        t = so.pezzo(f); metti(f, x, y, t.shape[1] // 2 + 4, 8)
    for f, x, y, rx, ry in MOBILI:
        metti(f, x, y, rx, ry)
    # le candele sparse ai lati, in disordine: piu' fitte verso l'altare
    r2 = np.random.default_rng(23)
    posti = [(p[1], p[2], so.pezzo(p[0]).shape[1]) for p in pezzi]
    gr = np.zeros((H, W), bool)
    for y0, y in salite: gr[y0 - 8:y + 8] = True

    def libero(x, y, rx, aria=10):
        return all(abs(x - a) > rx + c_ * 0.5 + aria or abs(y - b) > 22 + aria * 0.5 for a, b, c_ in posti)
    misure = {n: E[n]['w'] for n in sp.GRUPPI}
    nav = 0
    for lato in (-1, 1):
        y = FINE - 30
        while y > GIU + 10:
            k = (FINE - y) / (FINE - GIU)
            cap = any(c_ - 4 < y < c_ + FONDA for c_ in CAPPELLE)
            n = str(r2.choice(list(misure), p=[(lambda p: p / sum(0.4 + (misure[m] / 70.0) * (0.3 + 1.6 * k) for m in misure))(0.4 + (misure[q] / 70.0) * (0.3 + 1.6 * k)) for q in misure]))
            w = misure[n]
            da, a = 37 + 30 + w / 2, 225 - 14 - w / 2                           # dalla passatoia alla parete
            t = r2.beta(2.0, 1.15)                                              # piu' spesso verso il muro
            x = CX + lato * (da + (a - da) * t)
            if not cap and not gr[int(y), 0] and libero(x, y, w / 2):
                candela(n, x, y); posti.append((x, y, w)); nav += 1
            y -= r2.uniform(20, 58) * (1.25 - 0.5 * k)
    prove_, fatti = 0, 0
    while prove_ < 8000 and fatti < 40:
        prove_ += 1
        x, y = r2.uniform(ABS[0], ABS[1]), r2.uniform(SU + 16, GIU - 8)
        dd = lontano[int(y), int(x)]
        if not pav[int(y), int(x)] or not 16 < dd < 104 or abs(x - CX) < 130 and y > CY: continue
        if abs(x - CX) < 160 and y < SU + 90: continue                          # davanti alla porta enorme si passa
        n = str(r2.choice(list(misure))); w = misure[n]
        if w / 2 + 9 > min(x - ABS[0], ABS[1] - x) or not libero(x, y, w / 2, 6): continue
        if sagoma[int(y) - 46:int(y) + 46, max(0, int(x) - int(w / 2) - 44):int(x) + int(w / 2) + 44].any(): continue
        if y < ALI + 14 and not CORO[0] + w / 2 + 8 < x < CORO[1] - w / 2 - 8: continue
        candela(n, x, y); posti.append((x, y, w)); fatti += 1
        # si accendono passandoci vicino, o dopo quelle dell'altare: un'onda che da li' si allarga fino alle pareti
        candele[-1]['da'], candele[-1]['dopo'] = ALTARE_DA, round(1.7 + max(0, math.hypot(x - CX, y - CY) - 280) / 150 + float(r2.uniform(0, 0.35)), 2)
    for nome, x, y in CAPPELLE_CANDELE:
        candela(nome, x, y)
    for g_ in candele:                                                      # quelle a cui Lei non e' passata vicino: l'onda le prende per ultime
        if 'da' not in g_: g_['da'], g_['dopo'] = ALTARE_DA, round(2.4 + max(0, g_['y'] - GIU) / 480.0 + float(r2.uniform(0, 0.3)), 2)
    print('candele: gruppi', len(candele), 'fiamme', sum(len(g['cime']) for g in candele), 'navata', nav, 'attorno', fatti)
    partenza = (CX, FINE - 44)
    leggere = [{'x': foto[0] + 10, 'y': foto[1] + 22, 'r': 46, 'gx': foto[0], 'gy': foto[1] - 20, 'cosa': 'la fotografia', 'testo': ['La stessa ragazzina delle altre foto. Stringe la bambola contro il fianco.']},
               {'x': lett[0], 'y': lett[1] + 6, 'r': 36, 'gx': lett[0], 'gy': lett[1] - 4, 'cosa': 'le lettere', 'testo': LETTERE},
               {'x': boss[0], 'y': boss[1], 'r': 58, 'cosa': 'la bambola', 'testo': ['Una bambola cucita a mano. Non ha un bel aspetto ma sembra essere stata amata.', 'Qualcosa di oscuro si annida tra le cuciture.']},
               {'x': CX, 'y': SU + 14, 'r': 74, 'cosa': 'la porta enorme', 'testo': PORTA}]
    M, ok = so.scrivi_zona(ZONA, "L'altare", M, ok, pezzi, USCITE, partenza, (0, -1), prove, candele=candele, leggere=leggere,
                           alza=[CY + 720, CY + 330, 240])                  # la vista sale verso l'altare: da che y, fin dove, quanto
    notte(M, con_varco, vicina, pezzi, candele, prove)


def filo_rosso(M, pav, y0):
    """il filo che si e' sfilato dalla bambola: dalla porta ai gradini, molle per terra, un pixel e la sua ombra"""
    y = np.arange(y0, H - 8)
    k = (y - y0) / float(FINE - y0)
    x = CX + 30 * np.sin(y / 61.0 + 0.4) * (0.35 + 0.65 * np.minimum(1, k * 5)) + 17 * np.sin(y / 23.0) * np.sin(y / 170.0)
    so.filo_per_terra(M, np.stack([x, y], 1), pav)


def notte(M, pav, vicina, pezzi, candele, prove):
    """quasi buio: il pavimento si intuisce, le pareti si perdono salendo; il resto lo fanno le candele"""
    from scipy.ndimage import gaussian_filter
    livello = np.where(pav, 0.47, 0.0)
    livello = np.where(vicina < 900, 0.62 * (1 - 0.36 * np.clip(vicina / 250.0, 0, 1)), livello)
    livello = gaussian_filter(livello, 7)
    yy = np.mgrid[0:H, 0:W][0]
    livello = livello * (1 - 0.8 * liscio((yy - FINE) / 60.0))
    base = so.scrivi_notte(ZONA, livello, prove)
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(CX, 1900))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'alt_np.png'))
        o.crop((CX - 480, 420, CX + 480, 1140)).save(os.path.join(prove, 'alt_nz.png'))
        o.crop((CX - 480, 1760, CX + 480, 2480)).save(os.path.join(prove, 'alt_nn.png'))


R1 = 450.0                                         # i raggi dei tre piani
R2, R3 = 167.0, 140.0
ALTARE_DA = [CX, CY + 245, 190]                    # da dove si accendono quelle dell'altare: x, y, quanto vicino
ALTARE_CANDELE = [('candele_02', -124, 182), ('candele_04', 128, 184),                # le prime due, ai lati della bambola
                  ('candele_05', -206, 160), ('candele_03', 204, 158), ('candele_07', -300, -96), ('candele_06', 306, -92), ('candele_04', -224, -58), ('candele_02', 226, -56),
                  ('candele_02', -368, -124), ('candele_02', 372, -126), ('candele_03', -152, 78), ('candele_11', 156, 82), ('candele_08', -34, -276), ('candele_02', 30, -300),
                  ('candele_02', -74, 20), ('candele_01', 78, 22), ('candele_04', -128, -58), ('candele_03', 130, -60),
                  ('candele_03', -92, -150), ('candele_04', 92, -152), ('candele_11', -50, -96), ('candele_02', 54, -94)]
ALTARE_STATUE = [('statua_anelli', -262, -84), ('pezzi/casa/sotto/gabbia_bambola.png', 258, -80)]
C1, C2 = 'colonna', 'colonna_2'
COLONNE = [(C1, CORO[0] - 8, ALI + 8), (C2, CORO[0] + 62, SU + 20), (C1, CX - 174, SU + 20), (C2, ABS[0] + 20, ALI + 30), (C1, ABS[0] + 20, 800), (C2, ABS[0] + 20, GIU - 16),
           (C1, NAV[0] - 20, GIU - 16)] + [q for y in CAPPELLE for q in ((C1, NAV[0] - 6, y + 12), (C2, NAV[0] - 6, y + FONDA + 6))]
GIOCATTOLI = [('orso_grande', 470, 1112), ('bambola_blu', 962, 1098), ('coniglio', 1000, 1116), ('bambola_viola', 436, 1096), ('gatto_nero', 270, 720),
              ('orso_vecchio', 1196, 930), ('bambola_rossa', 236, 1020), ('orso_rosso', 1120, 1076),
              ('bambola_marinara', 360, 2540), ('orso_miele', 1076, 2536), ('bambola_ricci', 1090, 2024), ('orso_blu', 350, 2020),
              ('cagnolino', 600, 2110), ('bambola_fiocco', 858, 1800), ('orsetto', 862, 2380), ('bambola_oliva', 366, 1500)]
MOBILI = [('sedia_fondo_1', 440, 2532, 15, 8), ('pezzi/casa/sotto/gabbia_bambola.png', 1000, 2020, 24, 9), ('statua_anelli', 1040, 1506, 26, 10), ('pendolo', 420, 1992, 18, 8)]
CAPPELLE_CANDELE = [('candele_05', 400, 2572), ('candele_02', 470, 2580), ('candele_07', 1030, 2570), ('candele_03', 1096, 2578), ('candele_04', 392, 2056), ('candele_05', 462, 2048),
                    ('candele_08', 1060, 2056), ('candele_02', 986, 2052), ('candele_06', 400, 1546), ('candele_03', 466, 1538), ('candele_05', 1086, 1542), ('candele_04', 986, 1546)]
# il testo del gioco (data/vuoti/casa_gigante.json)
LETTERE = ['Lettere mai spedite, scritte dai genitori. Riesci a leggere solo alcune parole: «Alla mia piccola Lylloh...»',
           '«Se solo non avessimo preteso così tanto da te», dice una. Un\'altra si interrompe a metà frase.']
PORTA = ['Una porta enorme, sproporzionata perfino per questa casa, incassata nella roccia.',
         'Nessuna maniglia, solo un meccanismo circolare al centro, coperto di polvere e fermo da chissà quanto.']
USCITE = {'porta': {'rett': [CX - 32, H - 26, CX + 32, H - 8], 'entrata': [CX, FINE - 30], 'verso': [0, -1]}}
F_V, F_S, F_F, F_FA = 'cucito:vecchia', 'cucito:signore', 'cucito:fanciulla', 'cucito:famiglia'
FIN = 'finestra_viola'
CORO_COSE = [(F_V, 96, 110), (F_S, 750 - 96, 110)]
# le pareti di fronte dopo quella della porta: le due ali, poi le cappelle (sinistra, destra) dal basso: la carta e le cose (nome, x, riga)
PARETI = [('carta_damasco', [(FIN, 90, 36)]), ('carta_damasco', [(FIN, 90, 36)]),
          ('carta_damasco', [(F_F, 90, 14)]), ('carta_damasco', [(F_S, 90, 14)]),
          ('carta_cella', [(F_V, 90, 14)]), ('carta_cella', [(F_FA, 90, 14)]),
          ('carta_vecchia', [(F_S, 90, 14)]), ('carta_vecchia', [(F_F, 90, 14)])]
# le toppe cucite sulla scacchiera: x, y, quanti quadri, di che cosa, i quadri che mancano agli angoli
TOPPE = [(525, 2340, 3, 3, 'parquet', [(2, 0), (0, 2)]), (825, 2580, 3, 2, 'tappeto', [(0, 1)]), (825, 1800, 3, 4, 'parquet', [(0, 0), (2, 3), (0, 3)]), (525, 1740, 3, 3, 'lastre', [(0, 0), (2, 2)]),
         (525, 1290, 3, 3, 'tappeto', [(2, 0), (2, 2)]), (825, 1230, 3, 3, 'lastre', [(0, 0)]), (225, 840, 4, 4, 'parquet', [(0, 0), (3, 0), (3, 3)]), (1095, 570, 4, 3, 'tappeto', [(0, 2), (3, 0)]),
         (435, 360, 4, 3, 'lastre', [(3, 0), (3, 2), (0, 2)]), (1065, 990, 4, 4, 'parquet', [(0, 3), (3, 3), (0, 0)])]

if __name__ == '__main__':
    main()
