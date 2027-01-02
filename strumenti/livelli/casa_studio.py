"""Sotto la grande casa: la stanza di studio (1 gennaio 2027; Bru: "la stanza piena di tavoli da studio libri e pannelli di
ricerca una lunga scala che si collega alla botola").

    /usr/bin/python3 -I strumenti/livelli/casa_studio.py [cartella_prove]      (8 s, dai pezzi della casa)

Si arriva dalla scala di pietra, sotto l'arco nella parete di fondo (casa_discesa.py), e si va avanti dalla porta blindata a destra
(casa_blindata.py, v237) verso la chiocciola (casa_tunnel.py). Dieci tavoli pieni di libri, fogli, solidi, fossili, compassi e bambole
aperte; alla parete e sui cavalletti i pannelli di sughero con le fotografie legate dal filo e le lavagne con le costruzioni
geometriche (casa_lavagne.py, v237: l'ammonite, il rettangolo aureo, la pianta dell'altare). I tavoli sono fatti con le assi del
tavolo della cucina di Bru (casa_pranzo.py); le cose piccole sono disegnate qui, a pixel, sulle tinte della casa."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_blindata as bd        # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_lavagne as lv         # noqa: E402
import casa_pranzo as cp          # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_studio'
W, H, MURO = 1320, 860, 224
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
    """un foglio un poco girato: 'testo', 'vuoto' o un disegno di casa_lavagne.ICONE (ammonite, oro, stella, cerchi, bambola)"""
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
    elif che in lv.ICONE:
        I = lv.ICONE[che]; w_, h_ = max(len(r) for r in I), len(I)
        x0, y0 = (w - w_) // 2, max(1, (h - h_) // 2)
        for j, r in enumerate(I):
            if y0 + j >= h - 1: break
            for i, c in enumerate(r):
                if c != '.' and 0 < x0 + i < w - 1: q(a, d[y0 + j] + x0 + i, y0 + j, d[y0 + j] + x0 + i + 1, y0 + j + 1, {'i': 'i', 'r': 'R', 'g': 'g'}[c])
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
            'aperta': mappa_(APERTA, B), 'libri': so.pezzo('libri'), 'candelabro': cp.senza_fiamma(so.pezzo('candelabro')),
            'fossile_1': lv.fossile(7), 'fossile_2': lv.fossile(9, 'bruna'), 'fossile_3': lv.fossile(12, 'grigia', apre=200.0), 'fossile_4': lv.fossile(15, 'bruna', coste=20),
            'compasso': lv.da_righe(lv.COMPASSO), 'squadra': lv.da_righe(lv.SQUADRA), 'lente': lv.da_righe(lv.LENTE)}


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
        m = ombra(b); m[:max(0, h_ - 7)] = 0 if not isinstance(che, tuple) and che not in PIATTE and not che.startswith('fossile') else m[:max(0, h_ - 7)]
        dove_ = np.zeros(A.shape[:2], bool); dove_[max(0, y0 + 1):y0 + 1 + h_, max(0, x0 + 2):x0 + 2 + w_] = m[max(0, -y0 - 1):, max(0, -x0 - 2):][:A.shape[0] - max(0, y0 + 1), :A.shape[1] - max(0, x0 + 2), 3] > 0
        dove_ &= A[..., 3] > 0
        A[dove_, :3] = (A[dove_, :3] * 0.5).astype(np.uint8)                                     # l'ombra attaccata alla cosa
        sopra(A, b, x0, y0)
        if che == 'candelabro':
            cime += [[x0 + a, y0 + b_, 'grande'] for a, b_ in ((3, 7), (11, 0), (20, 7))]
    return A, cime


PIATTE = ('libro', 'aperta', 'forbici', 'compasso', 'squadra', 'lente')
F_ = lambda che, w=15, h=12, s=0.1: (che, w, h, s)
TAVOLI = {  # nome: (lungo, assi, seme, roba)
    'tavolo_1': (152, 6, 1, [(F_('testo'), 30, 20), (F_('ammonite', 17, 16, -0.12), 50, 33), ('fossile_2', 76, 22), ('libro', 84, 38), ('candelabro', 128, 30), ('libri', 20, 42), ('lente', 106, 24), (F_('testo', 16, 11, -0.1), 112, 41)]),
    'tavolo_2': (172, 6, 2, [('aperta', 84, 37), (F_('bambola', 15, 16, 0.1), 42, 30), ('rocchetto', 116, 24), ('forbici', 120, 37), ('candelabro', 150, 30), (F_('testo'), 20, 24), ('barattolo', 24, 40)]),
    'tavolo_3': (140, 6, 3, [('libri', 20, 28), ('solido_3', 50, 20), ('solido_1', 74, 32), ('solido_2', 98, 18), (F_('cerchi', 18, 14, 0.08), 46, 39), ('compasso', 104, 38), ('squadra', 124, 32)]),
    'tavolo_4': (166, 6, 4, [('candelabro', 18, 30), (F_('oro', 23, 15, 0.0), 54, 32), ('compasso', 78, 36), ('libri', 98, 24), ('squadra', 104, 41), ('fossile_3', 126, 30), (F_('ammonite', 16, 15, 0.1), 150, 39)]),
    'tavolo_5': (128, 6, 5, [('barattolo', 20, 22), ('barattolo', 36, 28), ('aperta', 72, 36), ('rocchetto', 104, 22), ('rocchetto', 114, 32)]),
    'tavolo_6': (150, 6, 6, [(F_('stella', 21, 17, -0.08), 34, 32), (F_('testo', 15, 12, 0.1), 60, 20), ('solido_4', 62, 38), ('squadra', 88, 27), ('libro', 98, 40), ('candelabro', 130, 30)]),
    'tavolo_8': (164, 6, 8, [('barattolo', 18, 24), ('barattolo', 34, 20), (F_('bambola', 15, 17, -0.1), 52, 38), ('libro', 84, 26), ('aperta', 122, 38), ('candelabro', 150, 26), (F_('testo', 15, 12, 0.12), 88, 41)]),
    'tavolo_9': (146, 6, 9, [('fossile_4', 24, 32), (F_('stella', 20, 17, 0.1), 54, 24), ('candelabro', 78, 30), (F_('oro', 23, 15, -0.1), 106, 34), ('solido_2', 132, 24), ('fossile_1', 112, 18), ('lente', 46, 40), (F_('testo', 16, 12, -0.12), 72, 42)]),
    'tavolo_7': (134, 6, 7, [('libri', 22, 40), ('libri', 48, 26), ('libri', 112, 34), ('calamaio', 72, 24), ('libro', 82, 40)])}


def pezzi_dello_studio():
    C = cose(); E = {}
    for n, b in C.items():
        if n in ('libro', 'rocchetto', 'aperta'): sp.scrivi('studio_' + n, b)
    for n, (w, assi, seme, roba) in TAVOLI.items():
        A, cime = tavolo_pieno(w, assi, seme, roba, C)
        sp.scrivi(n, A); E[n] = {'w': w, 'h': A.shape[0], 'assi': assi, 'cime': cime}
    P = {'pannello_1': pannello(156, 88, [(0, 12, 12), (1, 50, 30), ('testo', 88, 10), (4, 124, 16), ('ammonite', 14, 48), ('testo', 82, 52), (1, 116, 54), ('bambola', 34, 58)],
                                [(0, 1), (1, 2), (2, 3), (1, 4), (1, 6), (3, 6), (4, 7)], 5),
         'pannello_2': pannello(112, 82, [(2, 10, 10), (3, 46, 12), ('testo', 82, 10), (0, 30, 46), ('stella', 62, 44), (1, 88, 50)], [(0, 3), (1, 3), (1, 4), (2, 4), (3, 5)], 6),
         'pannello_3': pannello(104, 78, [(1, 10, 12), ('bambola', 34, 30), (1, 58, 10), ('testo', 82, 28), (1, 60, 48), ('cerchi', 12, 46)], [(0, 2), (0, 4), (2, 4), (4, 3), (0, 5)], 7)}
    for n, f in lv.TUTTE.items(): P[n] = f()
    for n, a in P.items():
        sp.scrivi(n, a)
    for n in ('pannello_2', 'pannello_3', 'lavagna_sezione', 'lavagna_bambola', 'lavagna_elica', 'lavagna_fillotassi'):
        sp.scrivi(n + '_piedi', sul_cavalletto(P[n]))
    for k in range(3):
        sp.scrivi('diploma_%d' % (k + 1), diploma(k))
    sp.scrivi('fossile_grande', fossile_grande())
    for n in ('lavagna_1', 'lavagna_2', 'lavagna_3', 'lavagna_2_piedi', 'lavagna_3_piedi'):             # quelle della v236
        f = os.path.join(ART, SOTTO + n + '.png')
        if os.path.exists(f): os.remove(f)
    return E


def fossile_grande():
    """l'ammonite grande sul suo piedistallo di pietra (casa_cantina)"""
    p = so.pezzo('pezzi/casa/cantina/piedistallo'); f = lv.fossile(25, 'bruna', coste=22, apre=14.0)
    f = f[:int(np.nonzero((f[..., 3] > 0).any(1))[0].max()) + 1]
    h, w = p.shape[:2]; fh, fw = f.shape[:2]
    o = tela(max(w, fw), h + fh - 14)
    sopra(o, p, (o.shape[1] - w) // 2, fh - 14)
    x = (o.shape[1] - fw) // 2
    m = ombra(f); giu = m[fh - 14:]; dove_ = giu[..., 3] > 0
    z = o[fh - 14 + 2:fh + 2, x + 2:x + 2 + fw]; k = dove_[:z.shape[0], :z.shape[1]] & (z[..., 3] > 0); z[k, :3] = (z[k, :3] * 0.5).astype(np.uint8)
    sopra(o, f, x, 0)
    return o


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
        b = foglio(int(r2.integers(13, 18)), int(r2.integers(13, 17)), float(r2.choice([-0.35, -0.15, 0.12, 0.3])), str(r2.choice(['testo', 'testo', 'ammonite', 'stella', 'cerchi', 'bambola'])), r2)
        b[..., :3] = (b[..., :3] * 0.82).astype(np.uint8)
        om = np.zeros((H, W), bool); m = b[..., 3] > 0; om[y + 1:y + 1 + b.shape[0], x + 1:x + 1 + b.shape[1]] = m; M[om] = (M[om] * 0.5).astype(np.uint8)
        sopra(M, b, x, y)
    ok = np.zeros((H, W), bool); ok[MURO + 8:H - ci.MURI - 2, ci.MURI + 4:W - ci.MURI - 4] = True
    so.filo_per_terra(M, curva(FILO_ROSSO), ok)
    toni = st.parete(M, {'W': W, 'muro': MURO, 'lato': 20, 'carta': 'carta_vecchia', 'strappi': 0}, el, rng)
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
    # la scala di Bru, da cui si arriva: sotto l'arco intero, e salendo si perde nel buio; l'arco e' un pezzo, Lei ci passa sotto
    arco = so.pezzo('arco'); ah, aw = arco.shape[:2]
    ax, ay = SCALA - aw // 2, MURO + 4 - ah
    vano = np.zeros((H, W), bool); dentro_ = (cv2.morphologyEx((arco[..., 3] > 127).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) == 0)
    dentro_[:30] = False; dentro_[:, :20] = dentro_[:, aw - 20:] = False
    vano[ay:ay + ah, ax:ax + aw] = dentro_; vano[MURO:] = False
    M[vano] = so.NERO
    t = so.pezzo('scala_pietra'); h, w = t.shape[:2]
    sx, sy = SCALA - w // 2, MURO + 2 - h
    for y in range(h):                                            # salendo il buio la mangia, a gradini come lei
        f = (1.0, 1.0, 0.92, 0.82, 0.70, 0.56, 0.42, 0.28, 0.16, 0.08, 0.0, 0.0, 0.0)[min(12, (h - 1 - y) // 11)]
        riga = t[y, :, 3] > 127; yy = sy + y
        if yy >= MURO: riga = riga & False
        q_ = np.zeros(W, bool); q_[sx:sx + w] = riga; q_ &= vano[yy] if yy < MURO else False
        c = np.zeros((W, 3)); c[sx:sx + w] = t[y, :, :3] * f + np.array(so.NERO) * (1 - f); M[yy, q_] = c[q_].astype(np.uint8)
    g = np.zeros((H, W), np.uint8)
    cv2.fillPoly(g, [np.array([(SCALA - 24, MURO + 8), (SCALA - 24, MURO - 20), (SCALA - 18, MURO - 62), (SCALA + 18, MURO - 62), (SCALA + 24, MURO - 20), (SCALA + 24, MURO + 8)], np.int32)], 1)
    ok |= g > 0
    ok[MURO:MURO + 14, ax:SCALA - 30] = False; ok[MURO:MURO + 14, SCALA + 30:ax + aw] = False
    pezzi.append([ci.CART + 'arco.png', SCALA, MURO + 3, aw // 2, ah - 1])
    # la porta blindata
    bd.posa(M, BLINDATA, MURO)
    ci._metti(M, so.pezzo('pezzi/squarcio/lampada_rossa'), *LAMPADA)
    ok[MURO - 4:MURO + 9, BLINDATA - 24:BLINDATA + 24] = True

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
    leggere = [{'x': TAVOLI_DOVE[0][1], 'y': TAVOLI_DOVE[0][2] + 6, 'r': 66, 'cosa': 'il fascicolo', 'testo': FASCICOLO}] + \
        [{'x': x, 'y': y, 'r': r_, 'cosa': cosa, 'testo': testo} for x, y, r_, cosa, testo in SCRITTI]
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


def notte(M, pezzi, candele, prove):
    from scipy.ndimage import gaussian_filter
    yy = np.mgrid[0:H, 0:W][0].astype(float)
    livello = np.full((H, W), 0.68)
    livello[:MURO] = (0.63 + 0.16 * (yy / MURO))[:MURO]
    b = ci.MURI
    livello[H - b:] *= 0.72; livello[MURO:, :b] *= 0.72; livello[MURO:, W - b:] *= 0.72
    livello = gaussian_filter(livello, 10)
    # le lavagne si devono leggere: la luna ci arriva un po' di piu', senza un bordo
    chiara = np.zeros((H, W))
    for n, x, y in SUL_MURO:
        b = so.pezzo(SOTTO + n); chiara[y:y + b.shape[0], x - b.shape[1] // 2:x + b.shape[1] // 2] = 1
    for n, x, y in IN_PIEDI:
        if '_piedi' in n: b = so.pezzo(n); chiara[y - b.shape[0]:y - 34, x - b.shape[1] // 2:x + b.shape[1] // 2] = 1
    livello = livello + 0.42 * gaussian_filter(chiara, 15)
    # la spia rossa sopra la porta blindata: il vetro acceso, poca luce attorno che muore piano
    base = so.scrivi_notte(ZONA, livello, prove, luci=bd.spia(H, W, *LAMPADA))
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(600, 480))
        o.save(os.path.join(prove, 'stu_n.png'))


SCALA, BLINDATA = 366, 1186
LAMPADA = (1170, 46)
USCITE = {'su': {'rett': [SCALA - 17, MURO - 62, SCALA + 17, MURO - 40], 'entrata': [SCALA, MURO + 40], 'verso': [0, 1]},
          'blindata': {'rett': [BLINDATA - 24, MURO - 4, BLINDATA + 24, MURO + 9], 'entrata': [BLINDATA, MURO + 42], 'verso': [0, 1]}}
TAPPETI = [(497, 456), (497, 644)]
SUL_MURO = [('pannello_2', 118, 48), ('lavagna_prospettiva', 240, 42), ('diploma_1', 452, 42), ('diploma_2', 452, 80), ('pannello_1', 564, 46), ('lavagna_ammonite', 778, 29), ('lavagna_altare', 1010, 29)]
FILI_MURO = [((168, 66), (182, 60), 4), ((472, 60), (492, 62), 6), ((634, 62), (664, 44), 9), ((890, 52), (914, 48), 7), ((1104, 70), (1128, 104), 8)]
FILO_ROSSO = [(366, 250), (390, 300), (470, 322), (560, 300), (650, 336), (646, 430), (700, 452), (830, 436), (930, 330), (1060, 300), (1150, 300), (1186, 244)]
LIBRERIE = [('libreria', 92, 236), ('libreria_2', 150, 236), ('libreria', 208, 236), ('libreria_2', 266, 236)]
TAVOLI_DOVE = [('scrittoio', 196, 400), ('tavolo_1', 486, 400), ('tavolo_2', 806, 396), ('tavolo_3', 330, 552), ('tavolo_4', 640, 560), ('tavolo_5', 962, 552), ('tavolo_7', 156, 690),
               ('tavolo_6', 450, 716), ('tavolo_8', 770, 712), ('tavolo_9', 1086, 704)]
IN_PIEDI = [(SOTTO + 'lavagna_sezione_piedi', 1182, 424), (SOTTO + 'lavagna_fillotassi_piedi', 1186, 580), (SOTTO + 'lavagna_elica_piedi', 138, 544), (SOTTO + 'pannello_3_piedi', 300, 800),
            (SOTTO + 'lavagna_bambola_piedi', 610, 798), (SOTTO + 'pannello_2_piedi', 930, 796),
            ('statua_anelli', 564, 262), ('mappamondo', 92, 300), (SOTTO + 'fossile_grande', 778, 274)]
PICCOLE = [('sedia_spalle_1', 496, 424), ('sedia_spalle_2', 794, 420), ('sedia_spalle_1_specchio', 330, 578), ('sedia_spalle_2_specchio', 650, 586), ('sedia_spalle_1', 970, 578), ('sedia_spalle_2', 206, 430),
           ('sedia_spalle_1_specchio', 456, 742), ('sedia_spalle_2', 1090, 730), ('sedia_spalle_1', 170, 716),
           ('libri', 300, 268), ('libri', 84, 420), ('libri', 620, 264), ('libri', 500, 262), ('libri', 900, 266), ('libri', 930, 272), ('libri', 232, 560), ('libri', 1060, 470), ('libri', 750, 566),
           ('libri', 80, 790), ('libri', 226, 796), ('libri', 380, 790), ('libri', 840, 796), ('libri', 1240, 660), ('libri', 1228, 788), ('libri', 1040, 262), ('libri', 860, 626)]
CANDELE = [('candele_03', 180, 790), ('candele_05', 1060, 790), ('candele_02', 716, 474), ('candele_11', 560, 644), ('candele_02', 1090, 596), ('candele_04', 446, 258), ('candele_12', 1094, 258)]
SCRITTI = [(564, MURO + 46, 58, 'il pannello', ['Fotografie, appunti, filo rosso: tutto torna sempre alla stessa bambola.']),
           (778, MURO + 64, 64, 'la lavagna', ['Un\'ammonite misurata giro per giro, e accanto il rettangolo aureo. Il guscio e i numeri fanno la stessa curva.',
                                              'Sotto, una riga cerchiata tre volte: «Il corridoio cresce allo stesso modo».']),
           (1010, MURO + 30, 58, 'la lavagna', ['La pianta di un altare: una stella, un pentagono, un\'altra stella. Ogni piano sta all\'altro in parte aurea.']),
           (1182, 436, 60, 'la lavagna', ['Come si divide un segmento in parte aurea, con riga e compasso. I buchi del compasso sono consumati: l\'ha rifatta centinaia di volte.']),
           (610, 808, 60, 'la lavagna', ['La bambola chiusa in un cerchio e in un quadrato. Testa, petto, gambe: 8, 5, 8, 13. Nessuna misura è a caso.'])]
FASCICOLO = ['Un fascicolo lasciato aperto, come se qualcuno l\'avesse richiuso in fretta, tanti anni fa.',
             '«...sbalzi di umore frequenti, episodi depressivi persistenti. Livelli di disallineamento anomali per l\'età. Salute generale carente.» La firma in fondo è illeggibile.']

if __name__ == '__main__':
    main()
