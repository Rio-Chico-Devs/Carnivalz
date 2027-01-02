"""Le lavagne della stanza di studio (v237, 1 gennaio 2027; Bru: "i disegni sulle lavagne devono essere piu' scientifici riguardo
l'helix fossil e golden ratio e altri disegni e tecniche di disegno geometrico").

    /usr/bin/python3 -I strumenti/livelli/casa_lavagne.py CARTELLA      (1 s: le lavagne ingrandite, per guardarle)

Ogni disegno e' la costruzione vera, coi suoi numeri, tirata col gesso largo un pixel: le rette e i cerchi di Bresenham, le curve
senza gomiti (curva()), i quadri del rettangolo aureo con le misure di Fibonacci giuste al pixel (89 x 55). Le scritte coi
caratteri 3x5 di TIPI. Le usa casa_studio.py."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

PHI = (1 + 5 ** .5) / 2
# la lavagna, due toni; il gesso bianco (pieno e consumato), rosso, giallo, azzurro
T = {'n': (33, 45, 45), 'N': (41, 55, 54), 'H': (222, 226, 214), 'h': (150, 162, 156), 'o': (92, 108, 104), 'R': (208, 78, 70), 'r': (136, 52, 50), 'Y': (222, 188, 104),
     'y': (150, 128, 76), 'A': (126, 172, 190), 'a': (80, 112, 124), 'k': (24, 17, 18), 'B': (112, 77, 51), 'W': (146, 105, 70), 'b': (78, 52, 36), 'C': (184, 164, 126)}
_RIGHE = """
0 ### #.# #.# #.# ###|1 .#. ##. .#. .#. ###|2 ### ..# ### #.. ###|3 ### ..# .## ..# ###|4 #.# #.# ### ..# ..#|5 ### #.. ### ..# ###|6 ### #.. ### #.# ###|7 ### ..# .#. .#. .#.
8 ### #.# ### #.# ###|9 ### #.# ### ..# ###|A .#. #.# ### #.# #.#|B ##. #.# ##. #.# ##.|C .## #.. #.. #.. .##|D ##. #.# #.# #.# ##.|E ### #.. ##. #.. ###|F ### #.. ##. #.. #..
G .## #.. #.# #.# .##|H #.# #.# ### #.# #.#|I ### .#. .#. .#. ###|L #.. #.. #.. #.. ###|M #.# ### ### #.# #.#|N ##. #.# #.# #.# #.#|O .#. #.# #.# #.# .#.|P ##. #.# ##. #.. #..
Q .#. #.# #.# .#. ..#|R ##. #.# ##. #.# #.#|S .## #.. .#. ..# ##.|T ### .#. .#. .#. .#.|U #.# #.# #.# #.# ###|V #.# #.# #.# #.# .#.|X #.# #.# .#. #.# #.#|Z ### ..# .#. #.. ###|W #.# #.# ### ### #.#
a ... .## #.# #.# .##|b #.. ##. #.# #.# ##.|c ... .## #.. #.. .##|d ..# .## #.# #.# .##|e ... .#. ### #.. .##|n ... ##. #.# #.# #.#|r ... #.# ##. #.. #..|s ... .## ##. ..# ##.|t .#. ### .#. .#. .##
i .#. ... .#. .#. .#.|o ... .#. #.# #.# .#.|x ... #.# .#. .#. #.#|h #.. ##. #.# #.# #.#|l .#. .#. .#. .#. .##|p ... ##. #.# ##. #..|u ... #.# #.# #.# .##|v ... #.# #.# #.# .#.|m ... ### ### #.# #.#|y ... #.# #.# .#. #..|z ... ### ..# #.. ###|= ... ### ... ### ...|+ ... .#. ### .#. ...|- ... ... ### ... ...|. ... ... ... ... .#.
, ... ... ... .#. #..|: ... .#. ... .#. ...|/ ..# ..# .#. #.. #..|( .#. #.. #.. #.. .#.|) .#. ..# ..# ..# .#.|~ .## #.# #.# #.# #.#|^ .#. #.# ... ... ...|* ... ... .#. ... ...|' .#. .#. ... ... ...
"""
TIPI = {}
for _v in _RIGHE.replace('\n', '|').split('|'):
    if _v.strip():
        _q = _v.split(' ')
        TIPI[_q[0]] = [[c == '#' for c in r] for r in _q[1:6]]
SPECIALI = {'φ': ["..#..", "..#..", ".###.", "#.#.#", "#.#.#", ".###.", "..#..", "..#.."], 'θ': [".#.", "#.#", "###", "#.#", ".#."], 'π': ["....", "####", ".#.#", ".#.#", "#..#"],
            '°': ["##", "##", "..", "..", ".."], '√': ["..##", "..#.", "#.#.", ".##.", ".#.."], '·': ["..", "..", "#.", "..", ".."], ' ': ["..", "..", "..", "..", ".."],
            '²': ["##", ".#", "#.", "##", ".."], '³': ["##", ".#", "##", ".#", "##"], '⁴': ["#.#", "###", "..#", "...", "..."]}
TIPI.update({k: [[c == '#' for c in r] for r in v] for k, v in SPECIALI.items()})
TIPI['.'] = [[False], [False], [False], [False], [True]]; TIPI[','] = [[False, False], [False, False], [False, False], [False, True], [True, False]]


class Lavagna:
    def __init__(self, w, h, seme, legno=True):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
        rng = np.random.default_rng(seme)
        a = self.a
        if legno:
            self._q(0, 0, w, h, 'k'); self._q(1, 1, w - 1, h - 1, 'B'); self._q(1, 1, w - 1, 2, 'W'); self._q(1, 1, 2, h - 1, 'W')
            self._q(2, h - 2, w - 1, h - 1, 'b'); self._q(w - 2, 2, w - 1, h - 1, 'b'); self._q(4, 4, w - 4, h - 4, 'k')
        self._q(5, 5, w - 5, h - 5, 'n')
        # dove e' stata cancellata col panno: due passate larghe, appena piu' chiare
        for _ in range(max(2, w * h // 7000)):
            x, y = int(rng.integers(8, w - 50)), int(rng.integers(10, h - 24)); l, s = int(rng.integers(30, 60)), int(rng.integers(8, 14))
            P = np.array([(x + 5, y), (x + l, y + 1), (x + l - 6, y + s), (x, y + s - 1)], np.int32)
            m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [P], 1); m[:5] = m[-5:] = 0; m[:, :5] = m[:, -5:] = 0
            a[m > 0] = T['N'] + (255,)
        self._q(9, h - 5, 30, h - 4, 'H'); self._q(36, h - 6, 44, h - 4, 'C')                     # il gesso e il cancellino sul bordo

    def _q(self, x0, y0, x1, y1, c):
        self.a[max(0, y0):y1, max(0, x0):x1] = T[c] + (255,)

    def _p(self, x, y, c):
        if 5 <= x < self.w - 5 and 5 <= y < self.h - 5: self.a[y, x] = T[c] + (255,)

    def curva(self, P, c, tratti=None):
        """la curva per i punti P, larga un pixel e senza gomiti; tratti (pieno, vuoto): a tratti"""
        q, prima = [], None
        for x, y in np.asarray(P, float):
            p = (int(math.floor(x + 0.5)), int(math.floor(y + 0.5)))
            if p == prima: continue
            if prima is not None and max(abs(p[0] - prima[0]), abs(p[1] - prima[1])) > 1:           # un salto: la retta fra i due
                n = max(abs(p[0] - prima[0]), abs(p[1] - prima[1]))
                q += [(int(math.floor(prima[0] + (p[0] - prima[0]) * k / n + 0.5)), int(math.floor(prima[1] + (p[1] - prima[1]) * k / n + 0.5))) for k in range(1, n)]
            q.append(p); prima = p
        i = 1
        while i < len(q) - 1:                                                                       # via i gomiti
            a, b, d = q[i - 1], q[i], q[i + 1]
            if (a[0] == b[0] or a[1] == b[1]) and (d[0] == b[0] or d[1] == b[1]) and a[0] != d[0] and a[1] != d[1]: q.pop(i); i = max(1, i - 1)
            else: i += 1
        for k, (x, y) in enumerate(q):
            if tratti is None or k % sum(tratti) < tratti[0]: self._p(x, y, c)

    def linea(self, x0, y0, x1, y1, c='H', tratti=None):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1)); t = np.arange(n + 1) / n
        self.curva(np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], 1), c, tratti)

    def arco(self, cx, cy, r, g0=0.0, g1=360.0, c='H', tratti=None, sch=1.0):
        t = np.radians(np.linspace(g0, g1, int(abs(g1 - g0) / 360.0 * 14 * abs(r)) + 8))
        self.curva(np.stack([cx + r * np.cos(t), cy + r * sch * np.sin(t)], 1), c, tratti)

    def poli(self, P, c='H', chiuso=True, tratti=None):
        for a, b in zip(P, list(P[1:]) + ([P[0]] if chiuso else [])): self.linea(*a, *b, c, tratti)

    def punto(self, x, y, c='H'):
        """un punto della costruzione: una crocetta piena"""
        x, y = int(round(x)), int(round(y))
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): self._p(x + dx, y + dy, c)

    def testo(self, x, y, s, c='H'):
        """scrive da (x, y), l'angolo in alto a sinistra delle cifre; '^' alza quello che segue fino allo spazio; torna la x dopo"""
        su = 0
        for ch in s:
            if ch == '^': su = -3; continue
            if ch == ' ': su = 0
            g = TIPI[ch]; dy = -1 if ch == 'φ' else 0
            for j, r in enumerate(g):
                for i, v in enumerate(r):
                    if v: self._p(x + i, y + j + dy + su, c)
            x += len(g[0]) + 1
        return x

    def lungo(self, s): return sum(len(TIPI[c][0]) + 1 for c in s if c != '^') - 1

    def misura(self, x0, y0, x1, y1, s='', c='h', dove=(0, 0)):
        """una quota: la riga fra due stanghette, e il numero"""
        self.linea(x0, y0, x1, y1, c)
        o = abs(x1 - x0) >= abs(y1 - y0)
        for x, y in ((x0, y0), (x1, y1)):
            self.linea(x - (0 if o else 2), y - (2 if o else 0), x + (0 if o else 2), y + (2 if o else 0), c)
        if s: self.testo(int((x0 + x1) / 2 - self.lungo(s) / 2 + dove[0]), int((y0 + y1) / 2 + dove[1]), s, c)


# --------------------------------------------------------------------------------------------- i disegni
def ammonite(L, cx, cy, R, W=2.35, giri=3.2, coste=26, c='H', ombra='h', apre=8.0):
    """la conchiglia di profilo: la spirale logaritmica r = R W^(g/360), la bocca, le coste piegate in avanti giro per giro"""
    g = np.linspace(-360 * giri, 0, 2600)

    def raggio(a): return R * W ** (np.asarray(a, float) / 360.0)

    def xy(r, a):
        a = np.radians(np.asarray(a, float) + apre)
        return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], -1)
    for giro in range(int(giri)):                            # le coste: dalla sutura quasi all'orlo, a S, sempre piu' fitte verso il mezzo
        n = max(9, int(coste * (1 if giro == 0 else 0.86 ** giro)))
        for k in range(n):
            a = -360.0 * giro - 360.0 * (k + 0.5) / n
            r0, r1 = float(raggio(a - 360)) * 1.10, float(raggio(a)) * 0.93
            if r1 - r0 < 2.2: continue
            t = np.linspace(0, 1, 30)
            L.curva(xy(r0 + (r1 - r0) * t, a + 7.0 * np.sin(t * np.pi * 0.9) + 5.0 * t ** 2), ombra)
    L.curva(xy(raggio(g), g), c)
    t = np.linspace(0, 1, 60)
    r0, r1 = float(raggio(-360)), R
    L.curva(xy(r0 + (r1 - r0) * t, 7.0 * np.sin(t * np.pi)), c)                                  # la bocca
    return raggio, xy


def lavagna_ammonite():
    """236 x 118: l'ammonite misurata, il rettangolo aureo con la sua spirale"""
    L = Lavagna(236, 118, 8)
    cx, cy, R = 62, 60, 47
    raggio, xy = ammonite(L, cx, cy, R)
    L.linea(8, cy, 118, cy, 'r', (3, 2)); L.linea(cx, 9, cx, 108, 'r', (3, 2))                    # gli assi
    for a, s in ((-90, 'b'), (-180, 'c'), (-270, 'd')):                                          # i raggi misurati, un quarto di giro alla volta
        x, y = xy(float(raggio(a - 8)), a - 8); L.punto(x, y, 'R')
    L.testo(cx + 3, 9, 'b', 'R'); L.testo(10, cy - 8, 'c', 'R'); L.testo(cx + 3, 96, 'd', 'R'); L.testo(112, cy - 8, 'a', 'R')
    L.punto(cx, cy, 'Y')
    L.testo(9, 10, 'W=2,35', 'h'); L.testo(9, 18, 'D=0,43', 'h'); L.testo(9, 104, 'T=0', 'h')
    L.testo(84, 104, 'a/c=c/e', 'Y')
    # il rettangolo aureo: i quadrati di Fibonacci (55 34 21 13 8 5 3 2 1) e la spirale a quarti di cerchio
    x0, y0 = 136, 22
    L.poli([(x0, y0), (x0 + 89, y0), (x0 + 89, y0 + 55), (x0, y0 + 55)], 'H')
    a, b, c, d = x0, y0, x0 + 89, y0 + 55
    lati, k = [55, 34, 21, 13, 8, 5, 3, 2], 0
    for i, q in enumerate(lati):
        v = i % 4                                                                                # da che parte si toglie il quadrato
        if v == 0:
            L.linea(a + q, b, a + q, d, 'h'); L.arco(a + q, d, q, 180, 270, 'Y'); m = (a + q / 2, (b + d) / 2); a += q
        elif v == 1:
            L.linea(a, b + q, c, b + q, 'h'); L.arco(a, b + q, q, 270, 360, 'Y'); m = ((a + c) / 2, b + q / 2); b += q
        elif v == 2:
            L.linea(c - q, b, c - q, d, 'h'); L.arco(c - q, b, q, 0, 90, 'Y'); m = (c - q / 2, (b + d) / 2); c -= q
        else:
            L.linea(a, d - q, c, d - q, 'h'); L.arco(c, d - q, q, 90, 180, 'Y'); m = ((a + c) / 2, d - q / 2); d -= q
        if q >= 8: L.testo(int(m[0] - L.lungo(str(q)) / 2 + (6 if q == 55 else 2 if q > 13 else 0)), int(m[1] - 2 + (8 if q == 55 else 4 if q == 34 else 0)), str(q), 'A')
    L.misura(x0, y0 - 6, x0 + 89, y0 - 6, '89', 'h', (0, -7)); L.misura(x0 - 5, y0, x0 - 5, y0 + 55, '', 'h')
    L.testo(136, 86, 'r=a·e^bθ', 'H'); L.testo(184, 86, 'φ=1,618', 'Y')
    L.testo(136, 97, '1 1 2 3 5 8 13 21 34', 'h'); L.linea(150, 105, 196, 105, 'o')
    return L.a


def pentagono_(cx, cy, r, giro=-90.0):
    return [(cx + r * math.cos(math.radians(giro + 72 * k)), cy + r * math.sin(math.radians(giro + 72 * k))) for k in range(5)]


def stella_(cx, cy, r, giro=-90.0):
    P, Q = pentagono_(cx, cy, r, giro), pentagono_(cx, cy, r / PHI ** 2, giro + 36)
    return [v for c in zip(P, Q) for v in c]


def lavagna_altare():
    """200 x 118: pentagono, diagonali e angoli; poi la pianta a tre piani (stella, pentagono, stella) e il suo prospetto"""
    L = Lavagna(200, 118, 21)
    cx, cy, r = 60, 58, 44
    L.arco(cx, cy, r, c='o')
    P = pentagono_(cx, cy, r)
    L.poli(P, 'H'); L.poli([P[0], P[2], P[4], P[1], P[3]], 'Y')
    Q = pentagono_(cx, cy, r / PHI ** 2, 90)
    L.poli([Q[0], Q[2], Q[4], Q[1], Q[3]], 'y')
    for p in P: L.punto(*p, 'R')
    for s, (dx, dy) in zip('ABCDE', ((-1, -9), (5, -4), (4, 1), (-6, 1), (-8, -4))): L.testo(int(P['ABCDE'.index(s)][0] + dx), int(P['ABCDE'.index(s)][1] + dy), s, 'R')
    L.arco(*P[0], 11, 73, 107, 'A'); L.testo(cx + 19, 10, '36°', 'A')
    L.arco(*P[2], 10, 183, 250, 'A'); L.testo(cx + 37, 84, '72°', 'A')
    L.testo(9, 104, 'AC/AB=φ', 'Y')
    # la pianta: ogni piano sta all'altro come il pentagono alla sua stella
    cx2, cy2 = 148, 44
    for f, rr, c in ((stella_, 37, 'H'), (pentagono_, 13.8, 'h'), (stella_, 11.5, 'Y')): L.poli(f(cx2, cy2 + 2, rr), c)
    L.linea(cx2, 8, cx2, 82, 'r', (3, 2)); L.punto(cx2, cy2 + 2, 'R')
    L.testo(180, 52, '1', 'H'); L.testo(180, 61, 'φ', 'h'); L.testo(180, 72, 'φ²', 'Y')
    # il prospetto: tre piani e i gradini in mezzo
    y = 106
    for mezzo, alto, c in ((38, 7, 'H'), (23, 7, 'h'), (14, 7, 'Y')):
        L.poli([(cx2 - mezzo, y), (cx2 - mezzo, y - alto), (cx2 + mezzo, y - alto), (cx2 + mezzo, y)], c, False); y -= alto
    L.linea(cx2 - 44, 106, cx2 + 44, 106, 'H')
    for k in range(6): L.linea(cx2 - 5, 105 - 3 * k, cx2 + 5, 105 - 3 * k, 'o')
    L.misura(cx2 + 43, 85, cx2 + 43, 106, '', 'h')
    return L.a


def lavagna_sezione():
    """128 x 92: dividere un segmento in parte aurea con riga e compasso"""
    L = Lavagna(128, 92, 31)
    ax, ay, l = 14, 70, 78
    bx = ax + l; cy = ay - l / 2.0
    ipo = math.hypot(l, l / 2.0); ux, uy = l / ipo, -(l / 2.0) / ipo                              # da A verso C
    dx, dy = bx - ux * l / 2.0, cy - uy * l / 2.0                                                # CD = CB
    ex = ax + math.hypot(dx - ax, dy - ay)
    L.linea(ax, ay, bx, ay, 'H'); L.linea(bx, ay, bx, cy, 'h'); L.linea(ax, ay, bx, cy, 'h')
    L.arco(bx, cy, l / 2.0, 80, 168, 'A', (3, 2))
    g = math.degrees(math.atan2(dy - ay, dx - ax))
    L.arco(ax, ay, ex - ax, g - 8, 9, 'Y', (3, 2))
    for x, y, s, a, b in ((ax, ay, 'A', -7, -2), (bx, ay, 'B', 4, 3), (bx, cy, 'C', 4, -6), (dx, dy, 'D', -9, -8), (ex, ay, 'E', 3, 3)):
        L.punto(x, y, 'R'); L.testo(int(round(x)) + a, int(round(y)) + b, s, 'R')
    L.poli([(bx - 4, ay), (bx - 4, ay - 4), (bx, ay - 4)], 'o', False)                             # l'angolo retto
    L.misura(ax, 83, ex, 83, 'φ', 'Y', (0, -10)); L.misura(ex, 83, bx, 83, '1', 'h', (2, -7))
    L.testo(9, 10, 'AE:EB=AB:AE', 'H'); L.testo(9, 19, 'x²-x-1=0', 'h')
    # il compasso, disegnato di fianco
    for s in (-1, 1): L.linea(112, 14, 112 + s * 5, 34, 'H')
    L.arco(112, 12, 2, c='H'); L.linea(109, 24, 115, 24, 'h'); L._p(107, 35, 'Y'); L._p(117, 35, 'Y')
    return L.a


def lavagna_bambola():
    """128 x 92: la bambola nel cerchio e nel quadrato, divisa in parti auree"""
    L = Lavagna(128, 92, 9)
    cx, y0, alto = 62, 12, 68                                     # la bambola: dalla testa ai piedi
    L.arco(cx, y0 + 37, 36, c='o'); L.poli([(cx - 34, y0), (cx + 34, y0), (cx + 34, y0 + alto), (cx - 34, y0 + alto)], 'o')
    L.poli([(cx - 9, 14), (cx + 9, 14), (cx + 12, 20), (cx + 11, 29), (cx + 6, 34), (cx - 6, 34), (cx - 11, 29), (cx - 12, 20)], 'H')
    for s in (-1, 1):
        x = cx + s * 5
        L.linea(x - 2, 21, x + 2, 25, 'R'); L.linea(x + 2, 21, x - 2, 25, 'R')                   # gli occhi
        L.poli([(cx + s * 7, 36), (cx + s * 33, 33), (cx + s * 34, 38), (cx + s * 8, 43)], 'H')
        L.poli([(cx + s * 9, 58), (cx + s * 12, 78), (cx + s * 4, 79), (cx + s * 1, 59)], 'H')
        L.poli([(cx + s * 7, 42), (cx + s * 28, 54), (cx + s * 25, 58), (cx + s * 8, 48)], 'o', True, (2, 2))     # le braccia, l'altra posa
    L.poli([(cx - 7, 35), (cx + 7, 35), (cx + 10, 58), (cx - 10, 58)], 'H')
    L.linea(cx - 5, 29, cx + 5, 29, 'h')
    for k in range(-2, 3): L.linea(cx + 2 * k, 28, cx + 2 * k, 30, 'h')
    L.linea(cx, 38, cx, 55, 'R')
    for k in range(5): L.linea(cx - 2, 39 + 4 * k, cx + 2, 39 + 4 * k, 'R')
    # le quote auree a sinistra: la testa, fino al cuore, fino ai piedi
    y = [y0, y0 + alto / PHI ** 3, y0 + alto / PHI ** 2, y0 + alto / PHI, y0 + alto]
    for v in y[1:4]: L.linea(20, v, cx + 34, v, 'y', (2, 2))
    L.misura(18, y[0], 18, y[1], '', 'Y'); L.misura(18, y[1], 18, y[2], '', 'Y'); L.misura(18, y[2], 18, y[3], '', 'Y'); L.misura(18, y[3], 18, y[4], '', 'Y')
    for k, s in enumerate(('φ', '1', 'φ', 'φ²')): L.testo(10, int((y[k] + y[k + 1]) / 2 - 2), s, 'Y')
    L.testo(102, 12, 'h=φ⁴', 'H')
    for k, s in enumerate((' 8', ' 5', ' 8', '13')): L.testo(105, 26 + 8 * k, s, 'h')
    L.linea(103, 58, 115, 58, 'h'); L.testo(105, 62, '34', 'H')
    return L.a


def lavagna_elica():
    """128 x 92: l'elica cilindrica, pianta divisa in dodici e prospetto per punti"""
    L = Lavagna(128, 92, 10)
    cx, rp, cy = 34, 14, 71                                        # la pianta
    L.arco(cx, cy - 1, rp, c='H')
    alto, y0 = 36, 49                                              # un passo dell'elica: dodici livelli di 3
    for k in range(13):
        L.linea(12, y0 - 3 * k, 120, y0 - 3 * k, 'o', (1, 3) if k % 3 else (1, 1))
    for k in range(12):
        a = math.radians(30 * k); x, y = cx + rp * math.cos(a), cy - 1 - rp * math.sin(a)
        L._p(int(round(x)), int(round(y)), 'R')
        if k <= 6: L.linea(x, y - 2, x, y0 + 2, 'o', (1, 3))
    t = np.linspace(0, 1, 400)
    for x in (cx - rp, cx + rp): L.linea(x, y0, x, y0 - 37, 'h')
    L.arco(cx, y0 - 37, rp, c='h', sch=0.28)
    for a0, a1, c, tr in ((0, 0.5, 'Y', None), (0.5, 1.0, 'y', (2, 2))):                          # davanti piena, dietro a tratti
        q = t[(t >= a0) & (t <= a1)]
        L.curva(np.stack([cx + rp * np.cos(2 * np.pi * q), y0 - 36 * q], 1), c, tr)
    # lo sviluppo: la stessa curva distesa
    x0 = 62
    L.curva(np.stack([x0 + 54 * t, y0 - 18 - 15 * np.sin(2 * np.pi * t)], 1), 'H')
    L.linea(x0, y0 - 18, x0 + 54, y0 - 18, 'h', (3, 2))
    for k in range(13): L._p(int(round(x0 + 4.5 * k)), int(round(y0 - 18 - 15 * math.sin(2 * math.pi * k / 12))), 'R')
    L.misura(x0 + 60, y0 - 36, x0 + 60, y0, '', 'h')
    L.testo(62, 58, 'x=r·cos t', 'H'); L.testo(62, 66, 'y=r·sin t', 'H'); L.testo(62, 74, 'z=b·t', 'H')
    return L.a


def lavagna_fillotassi():
    """128 x 92: i semi a 137,5 gradi, e le spirali che si contano (8 e 13)"""
    L = Lavagna(128, 92, 13)
    cx, cy = 48, 46
    n = np.arange(1, 150); a = np.radians(137.508 * n); r = 3.05 * np.sqrt(n)
    P = [(int(round(cx + q * math.cos(b))), int(round(cy + q * math.sin(b)))) for q, b in zip(r, a)]
    for k, (x, y) in enumerate(P, 1):
        c = 'Y' if k % 13 == 5 else 'A' if k % 8 == 3 else 'h'
        L._p(x, y, c)
        if k > 20: L._p(x + 1, y, c); L._p(x, y + 1, c); L._p(x + 1, y + 1, c)
    L.arco(cx, cy, 39, c='o')
    L.linea(cx, cy, P[88][0], P[88][1], 'R'); L.linea(cx, cy, P[89][0], P[89][1], 'R')
    L.testo(92, 14, '137,5°', 'R'); L.testo(92, 28, '360/φ²', 'H')
    L.testo(92, 44, '8', 'A'); L.testo(98, 44, '/', 'h'); L.testo(104, 44, '13', 'Y'); L.testo(92, 54, '21/34', 'h'); L.testo(92, 64, '55/89', 'h')
    L.linea(91, 72, 116, 72, 'o'); L.testo(92, 76, 'φ', 'Y')
    return L.a


def lavagna_prospettiva():
    """128 x 92: il pavimento a quadri in prospettiva centrale, col punto di fuga e i punti di distanza"""
    L = Lavagna(128, 92, 17)
    vx, vy, yb = 64, 30, 80
    L.linea(6, vy, 122, vy, 'r', (3, 2))                            # l'orizzonte
    px = [vx + 13 * k for k in range(-4, 5)]
    D = 58.0                                                        # il punto di distanza, sull'orizzonte
    livelli = []
    for k in range(0, 9):
        q = 13.0 * k / (13.0 * k + D)                               # dove la diagonale taglia le rette verso il fuoco
        y = yb + (vy - yb) * q; m = 52 * (1 - q); livelli.append((y, m))
        L.linea(vx - m, y, vx + m, y, 'H' if k == 0 else 'h')
    for x in px: L.linea(x, yb, vx + (x - vx) * livelli[8][1] / 52.0, livelli[8][0], 'h')
    for k in range(0, 6):                                           # i quadri neri: pieni di gesso
        (y0, m0), (y1, m1) = livelli[k], livelli[k + 1]
        for i in range(-4, 4):
            if (i + k) % 2: continue
            for y in range(int(math.ceil(y1)) + 1, int(math.floor(y0))):
                f = (y - y0) / (y1 - y0); m = (m0 + (m1 - m0) * f) / 52.0
                a, b = vx + 13 * i * m, vx + 13 * (i + 1) * m
                if (y + i) % 2 == 0: L.linea(math.ceil(a) + 1, y, math.floor(b) - 1, y, 'o')
    L.linea(vx - 52, yb, vx + 58 * 1.0, vy, 'A', (3, 2)); L.punto(vx + 58, vy, 'A')             # la diagonale
    L.punto(vx, vy, 'R'); L.testo(vx - 1, vy - 9, 'V', 'R'); L.testo(vx + 53, vy - 9, 'D', 'A')
    # la porta in fondo
    (y, m) = livelli[8]
    y = int(round(y)); L._q(vx - 5, y - 17, vx + 6, y, 'n')
    L.poli([(vx - 5, y), (vx - 5, y - 17), (vx + 5, y - 17), (vx + 5, y)], 'Y', False); L.arco(vx, y - 9, 3, c='Y')
    L.testo(9, 10, 'VD=d', 'h')
    return L.a


TUTTE = {'lavagna_ammonite': lavagna_ammonite, 'lavagna_altare': lavagna_altare, 'lavagna_sezione': lavagna_sezione, 'lavagna_bambola': lavagna_bambola,
         'lavagna_elica': lavagna_elica, 'lavagna_fillotassi': lavagna_fillotassi, 'lavagna_prospettiva': lavagna_prospettiva}


# --------------------------------------------------------------------------------------------- i fossili e gli strumenti sui tavoli
PIETRE = {'grigia': [(38, 34, 36), (70, 64, 64), (104, 96, 92), (142, 132, 122), (180, 170, 154), (212, 204, 186)],
          'bruna': [(40, 26, 20), (78, 52, 36), (116, 82, 54), (154, 114, 76), (190, 150, 104), (222, 188, 142)]}


def fossile(R, pietra='grigia', W=2.5, coste=18, apre=20.0):
    """un'ammonite di pietra vista di piatto, grande 2R+3: giro per giro la sutura scura, le coste a due toni, la luce da in alto a
    sinistra; 6 tinte piatte"""
    n = 2 * R + 3
    yy, xx = np.mgrid[0:n, 0:n].astype(float); c = (n - 1) / 2.0
    dx, dy = xx - c, yy - c
    r, a = np.hypot(dx, dy), (np.degrees(np.arctan2(dy, dx)) - apre) % 360
    o = np.zeros((n, n, 4), np.uint8); S = PIETRE[pietra]
    giro = np.zeros((n, n), int) - 1; t = np.zeros((n, n))
    for k in range(6):
        fuori = R * W ** ((a - 360 * (k + 1)) / 360.0); dentro = fuori / W
        m = (giro < 0) & (r <= fuori) & (r > dentro)
        giro[m] = k; t[m] = ((r - dentro) / np.maximum(fuori - dentro, 1e-6))[m]
    luce = (-(dx * 0.55 + dy * 0.83)) / np.maximum(r, 1e-6)                                      # +1 in alto a sinistra
    v = 2.6 + 1.1 * luce * np.clip((t - 0.35) * 1.8, -1, 1) + np.where(np.abs(t - 0.5) < 0.25, 0.5, 0)
    fase = (a + 360 * giro + 26 * t) / 360.0 * coste
    v += np.where((np.floor(fase * 2) % 2 == 0) & (giro < 3), 0.75, -0.55)
    v = np.where(t < 0.16, 0.6, v); v = np.where((t > 0.90) & (giro == 0), np.where(luce > 0.1, 3.0, 0.8), v)
    for k in range(6):
        o[(np.clip(np.round(v), 1, 5) == k) & (giro >= 0)] = S[k] + (255,)
    o[(giro >= 0) & (t < 0.10)] = S[0] + (255,); o[r < 1.2] = S[0] + (255,)
    m = o[..., 3] > 0
    bordo = m & ~(cv2.erode(np.pad(m.astype(np.uint8), 1), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3)))[1:-1, 1:-1] > 0)
    o[bordo] = S[0] + (255,)
    o[bordo & (luce > 0.55)] = S[1] + (255,)
    return o


_S = {'k': (26, 20, 24), 's': (92, 96, 106), 'S': (150, 154, 162), 'Z': (210, 212, 214), 'y': (124, 90, 42), 'Y': (184, 144, 74), 'w': (226, 200, 132), 'b': (74, 46, 30), 'B': (118, 78, 48),
      'W': (160, 114, 72), 'i': (46, 30, 28), 'g': (60, 78, 84), 'G': (112, 142, 146), 'L': (176, 202, 200)}
COMPASSO = ["......YY......", ".....YwwY.....", ".....yYYy.....", "......kk......", ".....SkkS.....", ".....S..s.....", "....S....s....", "....S....s....", "...SkYYYYks...", "...S......s...",
            "..S........s..", "..S........s..", ".S..........s.", ".s..........k.", "s............k"]
SQUADRA = ["b.................", "BB................", "BWB...............", "BWWB..............", "BWBWB.............", "BWB.WB............", "BWB..WB...........", "BWB...WB..........", "BWB....WB.........",
           "BWBBBBBBWB........", "BWWWWWWWWWB.......", "bbbbbbbbbbbb......"]
LENTE = ["...kkkk.......", "..kGLLGk......", ".kGLLgggk.....", ".kLLgggGk.....", ".kLggggGk.....", ".kGgggGGk.....", "..kGGGGk......", "...kkkkyk.....", ".......kYyk...", "........kyYk..", ".........kyYk.", "..........kkk."]


def da_righe(righe, toni=_S):
    w = max(len(r) for r in righe); o = np.zeros((len(righe), w, 4), np.uint8)
    for j, r in enumerate(righe):
        for i, c in enumerate(r):
            if c != '.': o[j, i] = toni[c] + (255,)
    return o


# i disegni a inchiostro sui fogli: 11 x 11 e 15 x 11 (i: inchiostro, r: rosso, g: piu' chiaro)
ICONE = {'ammonite': ["...iiiii...", "..i.g.g.i..", ".i.g.g.g.i.", "i.gii.iig.i", "ig.i.g.i.gi", "i.gi.i.ig.i", "ig.ii..i.gi", "i.g.iiii.gi", ".i.g.g.g.i.", "..i.g.g.ii.", "...iiiiii.."],
         'oro': ["iiiiiiiiiiiiiii", "i....rrig.....i", "i..rr..i..rr..i", "i.r....i....r.i", "ir.....i.....ri", "ir.....iiiiiiri", "r......i.r.i.ri", "r......i.riir.i", "r......ir..i..i", "iiiiiiiiiiiiiii"],
         'stella': [".....i.....", ".....i.....", "....i.i....", "iiiii.iiiii", ".ii.....ii.", "..i..r..i..", "..i.....i..", ".i...i...i.", ".i.ii.ii.i.", "ii.......ii"],
         'cerchi': ["..iii.iii..", ".i...i...i.", "i...i.i...i", "i...i.i...i", "i...i.i...i", ".i...i...i.", "..iii.iii..", ".....r.....", "rrrrrrrrrrr"],
         'bambola': ["...iiiii...", "..i.....i..", "..i.r.r.i..", "..i.....i..", "...iiiii...", "iiii...iiii", "...i.r.i...", "...i.r.i...", "...iiiii...", "...i.i.i...", "..ii...ii.."]}


def main():
    d = sys.argv[1]; x = y = 0; alto = 0
    o = np.zeros((1500, 1900, 4), np.uint8); o[:] = (70, 78, 92, 255)
    k = 4
    for n, f in TUTTE.items():
        a = f(); a = a.repeat(k, 0).repeat(k, 1)
        if x + a.shape[1] > 1900: x, y = 0, y + alto + 8; alto = 0
        if y + a.shape[0] > 1500: break
        o[y:y + a.shape[0], x:x + a.shape[1]] = a; x += a.shape[1] + 8; alto = max(alto, a.shape[0])
    Image.fromarray(o[..., :3]).save(os.path.join(d, 'lavagne.png'))
    o = np.zeros((420, 1500, 4), np.uint8); o[:] = (96, 72, 54, 255); x = 8
    for a in [fossile(7), fossile(9, 'bruna'), fossile(13), fossile(17, 'bruna', coste=22), da_righe(COMPASSO), da_righe(SQUADRA), da_righe(LENTE)]:
        a = a.repeat(6, 0).repeat(6, 1); m = a[..., 3] > 0
        o[20:20 + a.shape[0], x:x + a.shape[1]][m] = a[m]; x += a.shape[1] + 18
    Image.fromarray(o[..., :3]).save(os.path.join(d, 'strumenti.png'))


if __name__ == '__main__':
    main()
