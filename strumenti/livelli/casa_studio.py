"""Sotto la grande casa: la stanza di studio (1 gennaio 2027; Bru: "la stanza piena di tavoli da studio libri e pannelli di
ricerca una lunga scala che si collega alla botola").

    /usr/bin/python3 -I strumenti/livelli/casa_studio.py [cartella_prove]      (8 s, dai pezzi della casa)

Si arriva dalla scala di pietra nella parete di fondo (casa_discesa.py) e si va avanti dal buco strappato nella parete a destra, che
qualcuno aveva ricucito col filo rosso (casa_tunnel.py). Dieci tavoli pieni di libri, fogli, solidi e bambole aperte; alla parete e
sui cavalletti i pannelli di sughero con le fotografie legate dal filo e le lavagne con la pianta dell'altare. I tavoli sono fatti
con le assi del tavolo della cucina di Bru (casa_pranzo.py); le cose piccole sono disegnate qui, a pixel, sulle tinte della casa."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_altare as al          # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_pranzo as cp          # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_studio'
W, H, MURO = 1240, 860, 224
SOTTO = 'pezzi/casa/sotto/'
T = {'c': (214, 196, 158), 'C': (184, 164, 126), 'D': (140, 120, 90), 'i': (74, 56, 48), 'g': (112, 88, 68), 'r': (150, 38, 44), 'R': (200, 66, 60),
     'k': (24, 17, 18), 'b': (78, 52, 36), 'B': (112, 77, 51), 'W': (146, 105, 70), 's': (112, 116, 124), 'S': (176, 180, 184), 't': (70, 74, 84),
     'u': (126, 96, 62), 'U': (108, 80, 52), 'h': (168, 178, 172), 'H': (210, 216, 206), 'n': (33, 45, 45), 'N': (41, 55, 54),
     '1': (44, 30, 26), '2': (84, 62, 48), '3': (122, 94, 70), '4': (160, 128, 94), '5': (198, 170, 130), 'y': (150, 112, 52), 'Y': (196, 158, 84)}


def tela(w, h):
    return np.zeros((h, w, 4), np.uint8)


def q(a, x0, y0, x1, y1, c):
    a[max(0, y0):y1, max(0, x0):x1] = T[c] + (255,)


def riga_(a, x0, y0, x1, y1, c):
    x, y = df._linea(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))
    ok = (x >= 0) & (y >= 0) & (x < a.shape[1]) & (y < a.shape[0])
    a[y[ok], x[ok]] = T[c] + (255,)


FOTO = [  # la ragazzina, la bambola, la casa, l'uomo, la famiglia: 12 x 12 in seppia
    "111111111111 111144441111 111445544111 114455554411 114515515411 114555555411 114455554411 144433334441 143355333341 133515533331 133555553331 133355533331",
    "222222222222 222555552222 225555555222 225115115222 225115115222 225555555222 222532352222 222255522222 225555555522 255255525552 222555552222 222552552222",
    "444444444444 444441444444 444411144444 444111114444 441111111444 411111111144 411511511144 411111111144 411511511144 411111111144 411115511144 222222222222",
    "222222222222 222211112222 222111111222 222144441222 222154514222 222144441222 222114411222 222244422222 221115511122 211115511112 211111111112 211111111112",
    "333333333333 333311333333 331133113333 314433144133 314433144133 331333313333 311133331113 111143341111 111144441111 111114411111 111111111111 111111111111"]


def foto(k):
    a = tela(14, 17); q(a, 0, 0, 14, 17, 'c'); q(a, 13, 1, 14, 17, 'D'); q(a, 0, 16, 14, 17, 'D')
    for y, r in enumerate(FOTO[k].split()):
        for x, c in enumerate(r):
            a[1 + y, 1 + x] = T[c] + (255,)
    return a


def foglio(w, h, storto, che, rng):
    """un foglio un poco girato: 'testo', 'giro' (la chiocciola), 'stella' (la pianta dell'altare), 'bambola', 'vuoto'"""
    m = abs(int(round(storto * h)))
    a = tela(w + m + 1, h + 1)
    d = [int(round(storto * y)) + (m if storto < 0 else 0) for y in range(h)]
    for y in range(h):
        q(a, d[y], y, d[y] + w, y + 1, 'c'); q(a, d[y] + w - 1, y, d[y] + w, y + 1, 'C')
    q(a, d[-1], h - 1, d[-1] + w, h, 'C'); q(a, d[-1] + 1, h, d[-1] + w, h + 1, 'D')
    if che == 'testo':
        for y in range(2, h - 2, 2):
            x = 2
            while x < w - 3:
                n = int(rng.integers(1, 5)); q(a, d[y] + x, y, d[y] + min(w - 2, x + n), y + 1, 'g' if rng.random() < 0.7 else 'i'); x += n + 1
    elif che == 'giro':
        t = np.linspace(0, 1, 90); r_ = (1 - t) * (min(w, h) / 2 - 2)
        for x, y in zip(w / 2 + r_ * np.cos(t * 14), h / 2 + r_ * np.sin(t * 14)):
            yy = int(np.clip(y, 0, h - 1)); q(a, d[yy] + int(x), yy, d[yy] + int(x) + 1, yy + 1, 'i')
    elif che == 'stella':
        for n, f, g in ((7, min(w, h) / 2 - 1.5, 0.2), (3, min(w, h) / 4 - 0.5, 0.9)):
            P = [(w / 2 + f * (1 if k % 2 else 0.6) * np.cos(g + np.pi * k / n), h / 2 + f * (1 if k % 2 else 0.6) * np.sin(g + np.pi * k / n)) for k in range(2 * n + 1)]
            for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
                riga_(a, x0 + d[int(np.clip(y0, 0, h - 1))], y0, x1 + d[int(np.clip(y1, 0, h - 1))], y1, 'i')
    elif che == 'bambola':
        x, y = w // 2 + d[h // 2], 2
        q(a, x - 2, y, x + 3, y + 4, 'g'); q(a, x - 1, y + 1, x, y + 2, 'c'); q(a, x + 1, y + 1, x + 2, y + 2, 'c')
        q(a, x - 1, y + 4, x + 2, y + 8, 'g'); q(a, x - 4, y + 5, x + 5, y + 6, 'g'); q(a, x - 2, y + 8, x - 1, y + 11, 'g'); q(a, x + 1, y + 8, x + 2, y + 11, 'g')
        q(a, x, y + 5, x + 1, y + 7, 'R')
    return a


def sopra(M, a, x, y):
    """a (RGBA) su M (RGB o RGBA)"""
    h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(M.shape[1], x + w), min(M.shape[0], y + h)
    b = a[y0 - y:y1 - y, x0 - x:x1 - x]; m = b[..., 3] > 127
    M[y0:y1, x0:x1][m] = b[m][:, :M.shape[2]]


def ombra(a, v=(38, 24, 18)):
    o = a.copy(); o[..., :3] = v
    return o


def cornice(a, x0, y0, x1, y1, s=4):
    """la cornice di legno: chiara in alto e a sinistra"""
    q(a, x0, y0, x1, y1, 'k'); q(a, x0 + 1, y0 + 1, x1 - 1, y1 - 1, 'B')
    q(a, x0 + 1, y0 + 1, x1 - 1, y0 + 2, 'W'); q(a, x0 + 1, y0 + 1, x0 + 2, y1 - 1, 'W')
    q(a, x0 + 2, y1 - 2, x1 - 1, y1 - 1, 'b'); q(a, x1 - 2, y0 + 2, x1 - 1, y1 - 1, 'b')
    q(a, x0 + s, y0 + s, x1 - s, y1 - s, 'k')


def filo(a, p, r):
    """il filo da una puntina all'altra, appena lento"""
    n = int(max(abs(r[0] - p[0]), abs(r[1] - p[1]), 1)) * 2
    t = np.linspace(0, 1, n)
    x = np.round(p[0] + (r[0] - p[0]) * t).astype(int); y = np.round(p[1] + (r[1] - p[1]) * t + 2.2 * np.sin(np.pi * t)).astype(int)
    for i, j in zip(x, y):
        if 0 <= j + 1 < a.shape[0] and 0 <= i < a.shape[1]:
            a[j + 1, i, :3] = (a[j + 1, i, :3] * 0.62).astype(np.uint8)
    for k, (i, j) in enumerate(zip(x, y)):
        if 0 <= j < a.shape[0] and 0 <= i < a.shape[1]:
            a[j, i] = (df.FILO['chiaro'] if k % 9 else df.FILO['medio']) + (255,)


def pannello(w, h, cose, legami, seme):
    """un pannello di sughero: 'cose' [(foto k | 'testo' | 'giro' | ..., x, y)], 'legami' le puntine da unire"""
    rng = np.random.default_rng(seme)
    a = tela(w, h); cornice(a, 0, 0, w, h); q(a, 5, 5, w - 5, h - 5, 'u')
    for _ in range(w * h // 420):                                 # qualche ammaccatura del sughero, due pixel
        x, y = int(rng.integers(7, w - 10)), int(rng.integers(7, h - 8)); q(a, x, y, x + 3, y + 1, 'U')
    q(a, 5, 5, w - 5, 7, 'U'); q(a, 5, 5, 7, h - 5, 'U')
    punte = []
    for che, x, y in cose:
        b = foto(che) if isinstance(che, int) else foglio(int(rng.integers(13, 17)), int(rng.integers(15, 20)), float(rng.choice([-0.12, 0, 0.1])), che, rng)
        sopra(a, ombra(b, T['U']), x + 1, y + 2); sopra(a, b, x, y)
        punte.append((x + b.shape[1] // 2, y + 1))
    for i, j in legami:
        filo(a, punte[i], punte[j])
    for x, y in punte:
        q(a, x - 1, y - 1, x + 2, y + 1, 'r'); a[y - 1, x - 1] = T['R'] + (255,); q(a, x, y + 1, x + 1, y + 2, 'k')
    return a


def lavagna(w, h, che, seme):
    """una lavagna col gesso: 'altare' la pianta dell'altare coi numeri, 'giro' la chiocciola, 'bambola' la bambola misurata"""
    rng = np.random.default_rng(seme)
    a = tela(w, h); cornice(a, 0, 0, w, h); q(a, 5, 5, w - 5, h - 5, 'n')
    for x0, y0, x1, y1 in ((0.10, 0.60, 0.44, 0.84), (0.60, 0.14, 0.92, 0.34)):           # dove e' stata cancellata col panno
        P = np.array([(x0 * w, y0 * h + 5), (x0 * w + 9, y0 * h), (x1 * w, y0 * h + 2), (x1 * w - 6, y1 * h), (x0 * w + 4, y1 * h - 2)], np.int32)
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [P], 1); m[:5] = m[-5:] = 0; m[:, :5] = m[:, -5:] = 0
        a[m > 0] = T['N'] + (255,)

    def scritte(x0, y0, x1, n):
        for k in range(n):
            x = x0
            while x < x1 - 2:
                l = int(rng.integers(1, 5)); q(a, x, y0 + 4 * k, min(x1, x + l), y0 + 4 * k + 1, 'h')
                if rng.random() < 0.4: q(a, x, y0 + 4 * k - 1, x + 1, y0 + 4 * k + 1, 'h')
                x += l + 2
    if che == 'altare':
        cx, cy, R = int(w * 0.42), h // 2, h / 2 - 10
        for n, f, g_, st_, c in ((7, R, 0.3, 0.68, 'h'), (5, R * 0.68, 0.9, 0.30, 'H'), (3, R * 0.44, 1.7, 0.66, 'H')):
            P = al.girandola(n, f, f * 0.64, np.rad2deg(g_), st_, 0, 0); P[:, 1] /= al.SCH; P = P + [cx, cy]
            for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
                riga_(a, x0, y0, x1, y1, c)
        q(a, cx, cy, cx + 1, cy + 1, 'R'); q(a, cx - 1, cy, cx + 2, cy + 1, 'R'); q(a, cx, cy - 1, cx + 1, cy + 2, 'R')
        riga_(a, cx - R - 4, h - 8, cx + R + 4, h - 8, 'h'); riga_(a, cx - R - 4, h - 10, cx - R - 4, h - 7, 'h'); riga_(a, cx + R + 4, h - 10, cx + R + 4, h - 7, 'h')
        scritte(int(cx + R + 10), 14, w - 9, (h - 30) // 4)
    elif che == 'giro':
        cx, cy, R = int(w * 0.60), h // 2, h / 2 - 9
        t = np.linspace(0, 1, 500); r_ = R * (1 - t) ** 0.9
        for x, y in zip(cx + r_ * np.cos(t * 17), cy + r_ * np.sin(t * 17)):
            a[int(y), int(x)] = T['H'] + (255,)
        for k in range(12):
            g_ = k * np.pi / 6; riga_(a, cx + (R + 1) * np.cos(g_), cy + (R + 1) * np.sin(g_), cx + (R + 3) * np.cos(g_), cy + (R + 3) * np.sin(g_), 'h')
        riga_(a, cx, cy, cx + R + 6, cy - R + 2, 'R')
        scritte(9, 13, int(cx - R - 7), (h - 26) // 4)
    else:
        cx = w // 2; y0 = 11
        for x0, y_, x1, y1 in ((-8, 0, 8, 14),):
            for s in ((x0, y_, x1, y_), (x1, y_, x1 + 2, y_ + 7), (x1 + 2, y_ + 7, x1 - 2, y1), (x1 - 2, y1, x0 + 2, y1), (x0 + 2, y1, x0 - 2, y_ + 7), (x0 - 2, y_ + 7, x0, y_)):
                riga_(a, cx + s[0], y0 + s[1], cx + s[2], y0 + s[3], 'H')
        for dx in (-5, 4):
            q(a, cx + dx, y0 + 5, cx + dx + 3, y0 + 8, 'H'); a[y0 + 6, cx + dx + 1] = T['n'] + (255,)
        riga_(a, cx - 4, y0 + 11, cx + 4, y0 + 11, 'h')
        for s in ((-5, 14, -7, 32), (5, 14, 7, 32), (-7, 32, 7, 32), (-6, 17, -20, 13), (-6, 21, -20, 17), (6, 17, 20, 13), (6, 21, 20, 17), (-6, 32, -11, 46), (-2, 32, -6, 47), (6, 32, 11, 46), (2, 32, 6, 47)):
            riga_(a, cx + s[0], y0 + s[1], cx + s[2], y0 + s[3], 'H')
        riga_(a, cx, y0 + 17, cx, y0 + 29, 'R')
        for k in range(4): riga_(a, cx - 2, y0 + 18 + 3 * k, cx + 2, y0 + 18 + 3 * k, 'R')
        scritte(9, 14, cx - 24, 9); scritte(cx + 26, 20, w - 9, 8)
    q(a, 9, h - 5, 30, h - 4, 'H'); q(a, 36, h - 6, 44, h - 4, 'C')                          # il gesso e il cancellino sul bordo
    return a


def sul_cavalletto(a):
    """un pannello in piedi sul suo cavalletto di legno"""
    h, w = a.shape[:2]
    o = tela(w + 8, h + 34)
    for x, s in ((8, -1), (w - 6, 1)):
        for y in range(h - 6, h + 34):
            d = int(round(s * (y - h) * 0.12)); q(o, x + d, y, x + d + 5, y + 1, 'k'); q(o, x + d + 1, y, x + d + 3, y + 1, 'B'); q(o, x + d + 1, y, x + d + 2, y + 1, 'W')
    q(o, 8, h + 14, w, h + 18, 'k'); q(o, 9, h + 15, w - 1, h + 17, 'b')
    sopra(o, a, 4, 0)
    return o


def diploma(k):
    rng = np.random.default_rng(40 + k)
    w, h = ((38, 30), (30, 36), (34, 28))[k % 3]
    a = tela(w, h)
    q(a, 0, 0, w, h, 'k'); q(a, 1, 1, w - 1, h - 1, 'y'); q(a, 1, 1, w - 1, 2, 'Y'); q(a, 1, 1, 2, h - 1, 'Y'); q(a, 3, 3, w - 3, h - 3, 'k'); q(a, 4, 4, w - 4, h - 4, 'c')
    q(a, w // 2 - 6, 7, w // 2 + 6, 8, 'i'); q(a, w // 2 - 4, 9, w // 2 + 4, 10, 'i')
    for y in range(12, h - 10, 2):
        x = 7
        while x < w - 8:
            n = int(rng.integers(2, 6)); q(a, x, y, min(w - 7, x + n), y + 1, 'g'); x += n + 1
    q(a, w - 13, h - 10, w - 8, h - 6, 'r'); q(a, w - 12, h - 9, w - 10, h - 8, 'R'); q(a, 7, h - 8, 15, h - 7, 'i')
    return a


def libro_aperto():
    a = tela(25, 14)
    q(a, 1, 11, 24, 13, 'r'); q(a, 1, 12, 24, 13, 'k')
    for x0 in (1, 13):
        q(a, x0, 1, x0 + 11, 11, 'c'); q(a, x0, 10, x0 + 11, 12, 'C')
        for k, y in enumerate((3, 5, 7, 9)):
            q(a, x0 + 2, y, x0 + (9, 7, 9, 6)[k], y + 1, 'g')
    q(a, 11, 1, 14, 2, 'C'); q(a, 12, 0, 13, 12, 'i'); q(a, 10, 2, 12, 11, 'C'); q(a, 0, 2, 1, 12, 'k'); q(a, 24, 2, 25, 12, 'k')
    return a


ROCCHETTO = ["..WWWWWW..", ".WBBBBBBb.", "..bbbbbb..", ".RRrRRrRr.", ".rRRrRRrr.", ".RrRRrRRr.", ".rRrRRrrr.", ".WWWWWWBb.", "..BBBBbb..", ".........."]
FORBICI = ["..SS......sss.", "..SSS....s..s.", "....SSS..s..s.", "......SSkssss.", "......ssks....", "....sss.ss.ss.", "..ssS...s....s", ".sS.....s....s", "........ss..ss", "..........sss."]
BARATTOLO = ["..bbbbbbb..", "..WWWWWBb..", "..bbbbbbb..", ".SsssssssS.", ".S.kk..RRs.", ".SkHk.kkRs.", ".S.kkRRk.s.", ".SRRkkHk.s.", ".SRkHkkkRs.", ".SkkkRRkks.", ".sSSsssssS.", "..ttttttt.."]
CALAMAIO = [".......H..", "......HS..", ".....HS...", ".....S....", "....s.....", "..tttt....", ".tkkkkt...", ".tttSttt..", ".ttttttt..", "..kkkkk..."]
APERTA = ["..........kkkkkkkkk..........", "........kk555555444kk........", ".......k55555555544433k......", ".......k5koook55koook3k......", "......k55korok55korok33k.....",
          "......k55koook54koook33k.....", "......k5555555554444333k.....", "......k55F5F5F4F4F4F433k.....", ".......k5FFFFFFFFFFFF3k......", ".......k44F4F4F4F4F3F2k......",
          "........kk4443333322kk.......", "....kkkk..kkkkkkkkk..kkkk....", "..kk5554kkk5544443kkk44433kk.", ".k5z55544445kkkkkk4333333z32k", ".kzZz5444444knffnnk33333zZz2k",
          ".k5z44433k44knFnfFk33k2222z2k", "..kk3333k.k4knnffnk32k.k222kk", "....kkkk..k4kfFnnFk32k..kkk..", "..........k4knnfnnk32k.......", "..........k33kkkkkk32k.......",
          "..........k3333222221k.......", ".........k4432kkkk3221k......", "........k4443k....k3322k.....", "........k443k......k322k.....", ".......k444k........k332k....",
          ".......k4z4k........k3z2k....", "......k5zZz4k......k3zZz2k...", "......k44z43k......k33z22k...", ".......kkkkk........kkkkk...."]


def mappa_(righe, toni):
    w = max(len(r) for r in righe)
    return sp.mappa('\n'.join(r.ljust(w, '.') for r in righe), toni)


def cose():
    B = dict(sp.STOFFA); B.update({'z': (120, 126, 136), 'Z': (222, 226, 230)})
    return {'libro': libro_aperto(), 'rocchetto': mappa_(ROCCHETTO, T), 'forbici': mappa_(FORBICI, T), 'barattolo': mappa_(BARATTOLO, T), 'calamaio': mappa_(CALAMAIO, T),
            'aperta': mappa_(APERTA, B), 'libri': so.pezzo('libri'), 'candelabro': cp.senza_fiamma(so.pezzo('candelabro'))}


def tavolo(w, assi, seme, alto=40):
    """un tavolo lungo w con le assi del tavolo della cucina: (RGBA, la riga del bordo in fondo); sopra, 'alto' righe per le cose"""
    rng = np.random.default_rng(seme)
    K = cp.mappa('casa_cucina')
    tratti = [K[cp.RIGHE_ASSI[p]:cp.RIGHE_ASSI[p] + 7, a:b] for p, a, b in cp.SANI]
    piano = 1 + 7 * assi
    A = tela(w, alto + piano + 31)
    sx = {0: 131, 1: 131, 2: 129, 3: 128}; dx = {0: 255, 1: 256, 2: 257, 3: 257}
    for k, p in enumerate([0] + [int(v) for v in rng.integers(0, 3, assi - 2) + 1] + [3]):
        y = cp.RIGHE_ASSI[p]
        pende = int(round((assi - 1 - k) * 7 * 0.12))
        r_ = cp.cuci(tratti, w - 2 * pende, rng, K[y:y + 7, sx[p]:sx[p] + 16], K[y:y + 7, dx[p] - 16:dx[p]])
        A[alto + 1 + 7 * k:alto + 8 + 7 * k, pende:w - pende, :3] = r_; A[alto + 1 + 7 * k:alto + 8 + 7 * k, pende:w - pende, 3] = 255
    p0 = int(round((assi - 1) * 7 * 0.12))
    A[alto, p0:w - p0] = np.append(K[311, 200], 255)
    y = alto + piano
    A[y:y + 5, :, :3] = cp.cuci([K[340:345, 140:189], K[340:345, 199:206]], w, rng); A[y:y + 5, :, 3] = 255
    A[y + 5:y + 11, 3:w - 3, :3] = cp.cuci([K[349:355, 201:244]], w - 6, rng); A[y + 5:y + 11, 3:w - 3, 3] = 255
    gamba = K[348:368, :][:, [131, 131, 132, 132, 132, 133, 133, 134, 134, 135, 135, 136, 136]]
    A[y + 17:y + 23, 6:w - 6, :3] = cp.cuci([K[349:355, 201:244]], w, rng)[:, 6:w - 6]; A[y + 17:y + 23, 6:w - 6, 3] = 255
    for x in (4, w - 17):
        A[y + 11:y + 31, x:x + 13, :3] = gamba; A[y + 11:y + 31, x:x + 13, 3] = 255; A[y + 11, x:x + 13, :3] = K[341, 150]
    return A, alto


def tavolo_pieno(w, assi, seme, roba, C):
    """il tavolo con la sua roba sopra: [(che, x, riga del piano dove si posa)]; torna anche le cime delle candele"""
    rng = np.random.default_rng(seme + 100)
    A, alto = tavolo(w, assi, seme)
    cime = []
    for che, x, r_ in roba:
        if isinstance(che, tuple):
            b = foglio(che[1], che[2], che[3], che[0], rng)
        elif che.startswith('solido'):
            b = so.pezzo('pezzi/vuoto/' + che)
        else:
            b = C[che]
        h_, w_ = b.shape[:2]
        x0, y0 = x - w_ // 2, alto + r_ - h_
        m = ombra(b); m[:max(0, h_ - 7)] = 0 if not isinstance(che, tuple) and che not in ('libro', 'aperta', 'forbici') else m[:max(0, h_ - 7)]
        dove_ = np.zeros(A.shape[:2], bool); dove_[max(0, y0 + 1):y0 + 1 + h_, max(0, x0 + 2):x0 + 2 + w_] = m[max(0, -y0 - 1):, max(0, -x0 - 2):][:A.shape[0] - max(0, y0 + 1), :A.shape[1] - max(0, x0 + 2), 3] > 0
        dove_ &= A[..., 3] > 0
        A[dove_, :3] = (A[dove_, :3] * 0.5).astype(np.uint8)                                     # l'ombra attaccata alla cosa
        sopra(A, b, x0, y0)
        if che == 'candelabro':
            cime += [[x0 + a, y0 + b_, 'grande'] for a, b_ in ((3, 7), (11, 0), (20, 7))]
    return A, cime


F_ = lambda che, w=15, h=12, s=0.1: (che, w, h, s)
TAVOLI = {  # nome: (lungo, assi, seme, roba)
    'tavolo_1': (152, 6, 1, [(F_('testo'), 30, 20), (F_('giro', 17, 15, -0.12), 48, 34), ('libro', 78, 30), ('candelabro', 126, 30), ('libri', 22, 42), ('calamaio', 100, 22), (F_('testo', 16, 11, -0.1), 104, 40)]),
    'tavolo_2': (172, 6, 2, [('aperta', 84, 37), (F_('bambola', 15, 16, 0.1), 42, 30), ('rocchetto', 116, 24), ('forbici', 120, 37), ('candelabro', 150, 30), (F_('testo'), 20, 24), ('barattolo', 24, 40)]),
    'tavolo_3': (140, 6, 3, [('libri', 24, 30), ('solido_3', 56, 22), ('solido_1', 78, 34), ('solido_2', 102, 20), (F_('stella', 19, 17, 0.08), 54, 40), (F_('testo', 15, 12, -0.1), 120, 36)]),
    'tavolo_4': (166, 6, 4, [('candelabro', 20, 30), ('libro', 56, 32), ('libri', 92, 26), (F_('testo', 16, 12, 0.1), 84, 40), ('libro', 122, 24), (F_('giro', 16, 15, 0.1), 148, 39)]),
    'tavolo_5': (128, 6, 5, [('barattolo', 20, 22), ('barattolo', 36, 28), ('aperta', 72, 36), ('rocchetto', 104, 22), ('rocchetto', 114, 32)]),
    'tavolo_6': (150, 6, 6, [(F_('stella', 21, 18, -0.08), 34, 32), (F_('testo', 15, 12, 0.1), 60, 20), ('solido_4', 62, 38), ('libro', 92, 34), ('candelabro', 130, 30)]),
    'tavolo_8': (164, 6, 8, [('barattolo', 18, 24), ('barattolo', 34, 20), (F_('bambola', 15, 17, -0.1), 52, 38), ('libro', 84, 26), ('aperta', 122, 38), ('candelabro', 150, 26), (F_('testo', 15, 12, 0.12), 88, 41)]),
    'tavolo_9': (146, 6, 9, [('libri', 20, 34), (F_('stella', 20, 17, 0.1), 50, 26), ('candelabro', 76, 30), (F_('giro', 17, 15, -0.1), 102, 36), ('solido_2', 126, 24), ('solido_3', 108, 20), (F_('testo', 16, 12, -0.12), 54, 42)]),
    'tavolo_7': (134, 6, 7, [('libri', 22, 40), ('libri', 48, 26), ('libri', 112, 34), ('calamaio', 72, 24), ('libro', 82, 40)])}


def pezzi_dello_studio():
    C = cose(); E = {}
    for n, b in C.items():
        if n in ('libro', 'rocchetto', 'aperta'): sp.scrivi('studio_' + n, b)
    for n, (w, assi, seme, roba) in TAVOLI.items():
        A, cime = tavolo_pieno(w, assi, seme, roba, C)
        sp.scrivi(n, A); E[n] = {'w': w, 'h': A.shape[0], 'assi': assi, 'cime': cime}
    P = {'pannello_1': pannello(156, 88, [(0, 12, 12), (1, 50, 30), ('testo', 88, 10), (4, 124, 16), ('stella', 14, 48), ('testo', 82, 52), (1, 116, 54), ('bambola', 32, 58)],
                                [(0, 1), (1, 2), (2, 3), (1, 4), (1, 6), (3, 6), (4, 7)], 5),
         'pannello_2': pannello(112, 82, [(2, 10, 10), (3, 46, 12), ('testo', 82, 10), (0, 30, 46), ('giro', 62, 44), (1, 88, 50)], [(0, 3), (1, 3), (1, 4), (2, 4), (3, 5)], 6),
         'pannello_3': pannello(104, 78, [(1, 10, 12), ('bambola', 34, 30), (1, 58, 10), ('testo', 82, 28), (1, 60, 48), ('testo', 12, 46)], [(0, 2), (0, 4), (2, 4), (4, 3), (0, 5)], 7),
         'lavagna_1': lavagna(138, 84, 'altare', 8), 'lavagna_2': lavagna(112, 78, 'bambola', 9), 'lavagna_3': lavagna(118, 78, 'giro', 10)}
    for n, a in P.items():
        sp.scrivi(n, a)
    for n in ('pannello_3', 'lavagna_2', 'lavagna_3', 'pannello_2'):
        sp.scrivi(n + '_piedi', sul_cavalletto(P[n]))
    for k in range(3):
        sp.scrivi('diploma_%d' % (k + 1), diploma(k))
    return E


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    E = pezzi_dello_studio()
    rng = np.random.default_rng(77)
    M = np.zeros((H, W, 3), np.uint8)
    st.pavimento(M, 'parquet', el, rng, MURO, 0.07)
    # il tappeto della vecchia, due volte
    for x, y in TAPPETI:
        t = so.pezzo('tappeto_vecchia'); h_, w_ = t.shape[:2]
        M[y + 2:y + h_ + 2, x + w_:x + w_ + 2] = (M[y + 2:y + h_ + 2, x + w_:x + w_ + 2] * 0.5).astype(np.uint8)
        M[y + h_:y + h_ + 2, x + 2:x + w_ + 2] = (M[y + h_:y + h_ + 2, x + 2:x + w_ + 2] * 0.5).astype(np.uint8)
        ci._metti(M, t, x, y)
    # i fogli per terra
    r2 = np.random.default_rng(15)
    for _ in range(46):
        x, y = int(r2.integers(70, W - 90)), int(r2.integers(MURO + 20, H - 84))
        b = foglio(int(r2.integers(12, 18)), int(r2.integers(11, 17)), float(r2.choice([-0.35, -0.15, 0.12, 0.3])), str(r2.choice(['testo', 'testo', 'giro', 'stella', 'bambola'])), r2)
        b[..., :3] = (b[..., :3] * 0.82).astype(np.uint8)
        om = np.zeros((H, W), bool); m = b[..., 3] > 0; om[y + 1:y + 1 + b.shape[0], x + 1:x + 1 + b.shape[1]] = m; M[om] = (M[om] * 0.5).astype(np.uint8)
        sopra(M, b, x, y)
    ok = np.zeros((H, W), bool); ok[MURO + 8:H - ci.MURI - 2, ci.MURI + 4:W - ci.MURI - 4] = True
    so.filo_per_terra(M, curva(FILO_ROSSO), ok)
    toni = st.parete(M, {'W': W, 'muro': MURO, 'lato': 20, 'carta': 'carta_vecchia', 'strappi': 5}, el, rng)
    # sulla parete: i pannelli, le lavagne, i diplomi
    for n, x, y in SUL_MURO:
        t = so.pezzo(SOTTO + n); h_, w_ = t.shape[:2]; x0 = x - w_ // 2
        M[y + 3:y + h_ + 3, x0 + 2:x0 + w_ + 3] = (M[y + 3:y + h_ + 3, x0 + 2:x0 + w_ + 3] * 0.5).astype(np.uint8)
        ci._metti(M, t, x0, y)
    # il filo passa da un pannello all'altro
    for (x0, y0), (x1, y1), cala in FILI_MURO:
        t = np.linspace(0, 1, 400)
        P = np.round(np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + cala * 4 * t * (1 - t)], 1)).astype(int)
        for x, y in P: M[y + 1, x] = (M[y + 1, x] * 0.5).astype(np.uint8)
        for k, (x, y) in enumerate(P): M[y, x] = df.FILO['chiaro'] if k % 7 else df.FILO['medio']
    ci.muri_carta(M, {}, el, 'carta_vecchia', toni)
    pezzi, candele = [], []
    # la scala di Bru, da cui si arriva: sopra i gradini il buio
    t = so.pezzo('scala_pietra').copy(); h, w = t.shape[:2]
    vuoto = (t[..., 3] == 0) & (np.arange(h)[:, None] < 46) & (np.arange(w)[None, :] > 15) & (np.arange(w)[None, :] < w - 15)
    t[vuoto] = (8, 9, 13, 255)
    sx, sy = SCALA - w // 2, MURO + 26 - h
    ci._metti(M, t, sx, sy)
    g = np.zeros((H, W), np.uint8)
    cv2.fillPoly(g, [np.array([(sx + a, sy + b) for a, b in ((24, 36), (57, 36), (66, 141), (15, 141))], np.int32)], 1)
    ok |= g > 0
    ok[MURO:MURO + 30, sx - 10:sx + 15] = False; ok[MURO:MURO + 30, sx + 67:sx + w + 10] = False
    # il buco nella parete: era cucito, lo hanno strappato
    buco(M, BUCO, rng)
    ok[MURO - 4:MURO + 9, BUCO - 26:BUCO + 26] = True

    def metti(f, x, y, osta=None, piede=None):
        b = so.pezzo(f); h_, w_ = b.shape[:2]
        pezzi.append([f if f.endswith('.png') else (f + '.png' if '/' in f else ci.CART + f + '.png'), int(x), int(y), *(piede or (w_ // 2, h_ - 1))])
        if osta:
            ok[max(0, y - osta[1]):y + 3, max(0, x - osta[0] // 2):x + osta[0] // 2] = False
    for n, x, y in LIBRERIE:
        metti(n, x, y, (58, 14))
    for n, x, y in TAVOLI_DOVE:
        if n == 'scrittoio':
            metti(n, x, y, (100, 40))
            b = so.pezzo(n); cime = [[x - 50 + a, y - 86 + c, 'grande'] for a, c in ((73, 18), (81, 12), (90, 19))]
        else:
            e = E[n]; metti(SOTTO + n, x, y, (e['w'], 7 * e['assi'] + 3))
            cime = [[x - e['w'] // 2 + a, y - e['h'] + 1 + c, f] for a, c, f in e['cime']]
        if cime:
            mx = sum(c[0] for c in cime) // 3
            candele.append({'x': int(mx), 'y': int(y - 34), 'piede': int(y), 'cime': [[int(v) if not isinstance(v, str) else v for v in c] for c in cime], 'r': 150, 'luce': [62, 0.62], 'accese': True})
    for n, x, y in IN_PIEDI:
        b = so.pezzo(n); metti(n, x, y, (b.shape[1] - 6, 12))
    for n, x, y in PICCOLE:
        b = so.pezzo(n); metti(n, x, y, (b.shape[1] + 2, 9))
    S_ = so.sotto_json()
    for n, x, y in CANDELE:
        p, g_ = so.gruppo_candele(S_, n, x, y, accese=True)
        pezzi.append(p); candele.append(g_); so.ellisse_chiusa(ok, x, y - 1, S_[n]['w'] / 2 + 6, 9)
    leggere = [{'x': TAVOLI_DOVE[0][1], 'y': TAVOLI_DOVE[0][2] + 6, 'r': 66, 'cosa': 'il fascicolo', 'testo': FASCICOLO},
               {'x': 596, 'y': MURO + 12, 'r': 60, 'cosa': 'il pannello', 'testo': ['Fotografie, appunti, filo rosso: tutto torna sempre alla stessa bambola.']},
               {'x': 762, 'y': MURO + 12, 'r': 56, 'cosa': 'la lavagna', 'testo': ['Tre figure girate una dentro l\'altra, coi numeri accanto. È la pianta di un altare.']}]
    M, ok = so.scrivi_zona(ZONA, 'La stanza di studio', M, ok, pezzi, USCITE, (SCALA, MURO + 60), (0, 1), prove, candele=candele, leggere=leggere)
    notte(M, pezzi, candele, prove)


def curva(P):
    """una curva morbida per i punti (Catmull-Rom)"""
    P = np.array([P[0]] + list(P) + [P[-1]], float); out = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, 160, endpoint=False)[:, None]
        a, b, c, d = P[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def buco(M, x, rng):
    """lo strappo nella parete: il nero, l'orlo della carta e del legno spezzato, i punti rotti del filo che lo chiudeva"""
    alto, mezzo = 128, 40
    sx, dx, y = [], [], MURO
    while y > MURO - alto:
        k = (MURO - y) / float(alto)
        l = mezzo * (1 - 0.72 * k ** 2.2)
        sx.append((x - l + rng.integers(-5, 6), y)); dx.append((x + l + rng.integers(-5, 6), y)); y -= int(rng.integers(9, 17))
    P = np.array(sx + [(x + 2, MURO - alto - 6)] + dx[::-1], np.int32)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [P], 1)
    o = (cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0) & ~(m > 0); o[MURO:] = False
    M[o] = (150, 122, 92); o2 = (cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & ~(m > 0); o2[MURO:] = False; M[o2] = (62, 42, 32)
    m = m > 0; m[MURO:] = False
    M[m] = so.NERO
    # si intravede appena la carta viola del corridoio
    c = np.asarray(Image.open(os.path.join(ART, ci.CART, 'carta_cella.png')).convert('RGB'))
    d = cv2.distanceTransform(np.pad(m.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    ys, xs = np.nonzero(d > 9)
    M[ys, xs] = (c[ys % c.shape[0], xs % c.shape[1]] * 0.26).astype(np.uint8)
    for lato, orlo in ((-1, sx), (1, dx)):                                     # i capi del filo strappato
        for i in range(1, len(orlo), 1):
            ox, oy = orlo[i]
            a, b = int(ox + lato * 9), int(oy + rng.integers(-2, 3))
            df.punto(M, (a, b), (int(ox - lato * 2), int(oy)))
            lx, ly = ox - lato * 2, oy
            for k in range(int(rng.integers(5, 15))):                          # pende dentro il buco
                lx -= lato * (0.55 if k < 5 else 0.1); ly += 0.35 + 0.1 * k
                if ly < MURO - 1: M[int(ly), int(lx)] = df.FILO['chiaro'] if k % 4 else df.FILO['medio']
    for n, a, b in (('sasso_2', -50, 9), ('sasso_4', 46, 12), ('trave_2', 62, 6)):
        t = so.pezzo('pezzi/casa/macerie/' + n); ci._metti(M, t, x + a - t.shape[1] // 2, MURO + b - t.shape[0] // 2)


def notte(M, pezzi, candele, prove):
    from scipy.ndimage import gaussian_filter
    yy = np.mgrid[0:H, 0:W][0].astype(float)
    livello = np.full((H, W), 0.68)
    livello[:MURO] = (0.63 + 0.16 * (yy / MURO))[:MURO]
    b = ci.MURI
    livello[H - b:] *= 0.72; livello[MURO:, :b] *= 0.72; livello[MURO:, W - b:] *= 0.72
    livello = gaussian_filter(livello, 10)
    base = so.scrivi_notte(ZONA, livello, prove)
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(560, 470))
        o.save(os.path.join(prove, 'stu_n.png'))


SCALA, BUCO = 356, 1096
USCITE = {'su': {'rett': [SCALA - 17, MURO - 79, SCALA + 17, MURO - 56], 'entrata': [SCALA, MURO + 54], 'verso': [0, 1]},
          'buco': {'rett': [BUCO - 26, MURO - 4, BUCO + 26, MURO + 9], 'entrata': [BUCO, MURO + 40], 'verso': [0, 1]}}
TAPPETI = [(470, 452), (470, 640)]
SUL_MURO = [('diploma_1', 446, 52), ('diploma_2', 446, 92), ('pannello_1', 596, 46), ('lavagna_1', 762, 48), ('diploma_3', 868, 56), ('diploma_1', 868, 94), ('pannello_2', 966, 50)]
FILI_MURO = [((666, 66), (696, 56), 8), ((826, 70), (914, 62), 16), ((470, 64), (524, 60), 12), ((1014, 64), (1064, 120), 14)]
FILO_ROSSO = [(356, 262), (380, 300), (470, 318), (560, 300), (632, 340), (640, 430), (700, 450), (820, 430), (900, 330), (1010, 300), (1080, 260), (1096, 228)]
LIBRERIE = [('libreria', 92, 236), ('libreria_2', 150, 236), ('libreria', 208, 236), ('libreria_2', 266, 236), ('libreria_vecchia', 1008, 240), ('libreria', 1160, 236)]
TAVOLI_DOVE = [('scrittoio', 196, 400), ('tavolo_1', 470, 400), ('tavolo_2', 772, 396), ('tavolo_3', 330, 552), ('tavolo_4', 610, 560), ('tavolo_5', 912, 552), ('tavolo_7', 156, 690),
               ('tavolo_6', 440, 716), ('tavolo_8', 742, 712), ('tavolo_9', 1036, 704)]
IN_PIEDI = [(SOTTO + 'lavagna_2_piedi', 1110, 430), (SOTTO + 'pannello_3_piedi', 1096, 566), (SOTTO + 'lavagna_3_piedi', 130, 540), (SOTTO + 'pannello_2_piedi', 608, 790),
            ('statua_anelli', 1150, 300), ('mappamondo', 92, 300)]
PICCOLE = [('sedia_spalle_1', 480, 424), ('sedia_spalle_2', 760, 420), ('sedia_spalle_1_specchio', 330, 578), ('sedia_spalle_2_specchio', 620, 586), ('sedia_spalle_1', 920, 578), ('sedia_spalle_2', 206, 430),
           ('sedia_spalle_1_specchio', 446, 742), ('sedia_spalle_2', 1040, 730), ('sedia_spalle_1', 170, 716),
           ('libri', 300, 268), ('libri', 84, 420), ('libri', 590, 268), ('libri', 690, 262), ('libri', 880, 300), ('libri', 232, 560), ('libri', 1000, 470), ('libri', 720, 560),
           ('libri', 80, 790), ('libri', 300, 794), ('libri', 330, 786), ('libri', 880, 790), ('libri', 1160, 640), ('libri', 1150, 780), ('libri', 560, 268), ('libri', 820, 620)]
CANDELE = [('candele_03', 250, 786), ('candele_05', 1000, 786), ('candele_02', 690, 470), ('candele_11', 540, 640), ('candele_02', 1030, 590), ('candele_04', 420, 262), ('candele_12', 906, 262)]
FASCICOLO = ['Un fascicolo lasciato aperto, come se qualcuno l\'avesse richiuso in fretta, tanti anni fa.',
             '«...sbalzi di umore frequenti, episodi depressivi persistenti. Livelli di disallineamento anomali per l\'età. Salute generale carente.» La firma in fondo è illeggibile.']

if __name__ == '__main__':
    main()
