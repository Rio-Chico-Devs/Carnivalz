"""Sotto la grande casa: le visioni lungo la scala sotto la botola (gennaio 2027; Bru: "fai altre allucinazioni mentre scendi le scale
nel buio, tipo una mano che preme un bottone, un video sgranato a intermittenza nel quale ogni tanto raramente appare una silouette
nera, qualche occhio che ti guarda come nella discesa a chiocciola, dietro, una figura enorma che si muove nel buio molto indistinta").

    /usr/bin/python3 -I strumenti/livelli/casa_visioni.py [cartella_prove]      (3 s)

Scrive in pezzi/casa/sotto/: visione_mano (la mano e il bottone, 5 fotogrammi), visione_tv (il vecchio televisore appeso, lo schermo
bucato), visione_ombra (la sagoma nera, 2 fotogrammi), visione_occhio_1 e _2 (occhi senza finestra, 6 stadi come nella chiocciola),
figura_testa, figura_busto, figura_braccio (sfumati apposta, a un quarto: la figura enorme e' un buio piu' buio).
Dove e quando: VISIONI, che casa_discesa.py mette nel json; le muove la pagina (modello.html, VISIONI)."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_sotto_pezzi as sp     # noqa: E402
import deforma as df              # noqa: E402
import casa_tunnel as ct          # noqa: E402

PELLE = [(28, 22, 34), (64, 52, 66), (104, 88, 100), (150, 132, 138), (194, 178, 176), (224, 212, 204)]      # dal contorno alla luce
STOFFA = [(10, 10, 16), (20, 21, 30), (30, 32, 44), (42, 45, 60), (58, 62, 80)]
CAMICIA = [(44, 46, 62), (94, 98, 116), (142, 146, 160), (186, 188, 194), (214, 214, 212)]
LEGNO = [(18, 12, 10), (41, 30, 21), (58, 41, 27), (78, 55, 37), (94, 66, 46), (120, 87, 56), (144, 104, 73)]
FERRO = [(12, 13, 17), (30, 33, 39), (48, 52, 59), (70, 75, 82), (98, 104, 110), (134, 140, 144)]
ROSSO = [(38, 8, 14), (88, 16, 24), (138, 28, 34), (186, 46, 44), (222, 86, 68), (246, 150, 116)]


# ------------------------------------------------------------------------------------------------- la mano
class Foglio:
    """parti tonde disegnate una sull'altra: ognuna e' una catena di cerchi; la luce viene da in alto a sinistra, a tinte piatte,
    e attorno a ogni parte il suo contorno scuro"""
    def __init__(self, w, h, su=0):
        self.su = su; h += su                                                     # righe in piu' sopra
        self.rgb = np.zeros((h, w, 3), np.uint8); self.a = np.zeros((h, w), bool)
        self.yy, self.xx = np.mgrid[0:h, 0:w] + 0.5

    def parte(self, punti, toni, contorno=True, luce=(-0.55, -0.62), sposta=0.0, carne=False):
        """punti [(x, y, raggio)]: il tubo che ci passa; toni dal contorno alla luce"""
        punti = [(x, y + self.su, r_) for x, y, r_ in punti]
        d = np.full(self.a.shape, 1e9); N = np.zeros(self.a.shape + (2,)); lungo = np.zeros(self.a.shape)
        for i, ((x0, y0, r0), (x1, y1, r1)) in enumerate(zip(punti[:-1], punti[1:])):
            vx, vy = x1 - x0, y1 - y0; l2 = vx * vx + vy * vy + 1e-9
            k = np.clip(((self.xx - x0) * vx + (self.yy - y0) * vy) / l2, 0, 1)
            ax, ay = self.xx - x0 - k * vx, self.yy - y0 - k * vy
            r = r0 + (r1 - r0) * k; q = np.hypot(ax, ay) - r
            m = q < d; d[m] = q[m]; N[m] = np.stack([ax / r, ay / r], -1)[m]; lungo[m] = (i + k)[m]
        dentro = d <= 0
        z = np.sqrt(np.clip(1 - (N ** 2).sum(-1), 0, 1))
        L = N[..., 0] * luce[0] + N[..., 1] * luce[1] + z * 0.56 + sposta
        n = len(toni) - 1
        if carne:                                            # v239: poche tinte grandi, non strisce lungo il dito: l'ombra si
            L = L + 0.15 * np.cos(2 * np.pi * lungo) * (1 - z * 0.4) + 0.05 * np.sin(lungo * 9.1 + 1.3)      # allarga fra una nocca e l'altra
            t = np.select([L > 0.74, L > 0.24, L > -0.16], [5, 4, 3], 2)
            s = np.roll(dentro, (4, 3), (0, 1)) & self.a & ~dentro                    # e cade su quello che sta dietro
            for k in range(3, 6):
                m = s & (self.rgb == np.array(toni[k], np.uint8)).all(-1); self.rgb[m] = toni[k - 1]
        else:
            t = np.clip(((L + 0.42) / 1.36 * n).astype(int), 0, n - 1) + 1
        c = np.array(toni, np.uint8)[t]
        self.rgb[dentro] = c[dentro]
        if contorno: self.rgb[dentro & (d > -1.05)] = toni[0]
        self.a |= dentro
        return dentro

    def riga(self, punti, c):
        P = []
        for (x0, y0), (x1, y1) in zip(punti[:-1], punti[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            P += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
        for x, y in P:
            y += self.su
            if self.a[int(y), int(x)]: self.rgb[int(y), int(x)] = c


MANICA = 50


def mano():
    """la mano che scende dal buio con l'indice teso; l'indice finisce in (52, 151)"""
    f = Foglio(112, 156, MANICA)
    f.parte([(92, -90, 22), (86, -30, 21), (82, 20, 20), (77, 40, 19)], STOFFA)                                  # la manica
    for a, b in (((75, -50), (66, 34)), ((99, -50), (88, 26)), ((86, -30), (78, 38))): f.riga([a, b], STOFFA[1])
    f.parte([(77, 44, 18), (76, 52, 17.5)], CAMICIA)                                             # il polsino
    f.riga([(60, 46), (76, 50), (93, 44)], CAMICIA[1]); f.riga([(61, 54), (76, 58), (92, 53)], CAMICIA[1])
    f.parte([(66, 53, 2.2), (66.2, 53, 2.2)], FERRO[1:])                                          # il gemello
    f.parte([(75, 62, 13.5), (73, 74, 16), (70, 88, 17.5)], PELLE, carne=True)                                 # il dorso
    # mignolo, anulare, medio: piegati sotto, uno dietro l'altro
    f.parte([(86, 92, 6.2), (90, 104, 5.8), (84, 111, 5.2)], PELLE, sposta=-0.20, carne=True)
    f.parte([(80, 96, 7), (84, 111, 6.6), (77, 118, 5.8)], PELLE, sposta=-0.10, carne=True)
    f.parte([(71, 99, 7.4), (74, 116, 7), (66, 123, 6.2)], PELLE, carne=True)
    for a, b in (((87, 100), (92, 100)), ((80, 106), (88, 106)), ((70, 110), (78, 110))): f.riga([a, b], PELLE[2])
    # l'indice, teso: tre falangi
    f.parte([(60, 92, 8), (55, 116, 7), (53, 133, 6.2), (52, 146, 5.0)], PELLE, sposta=0.06, carne=True)
    for y, x0, x1 in ((115, 50, 60), (117, 51, 59), (132, 48, 58)): f.riga([(x0, y), (x1, y)], PELLE[2])
    f.parte([(51, 144.5, 2.9), (51, 149, 2.5)], [(36, 20, 30), (74, 44, 56), (116, 78, 84), (160, 120, 118)])    # l'unghia
    # il pollice, di traverso sul medio
    f.parte([(62, 76, 8), (50, 92, 7.4), (47, 106, 6.2)], PELLE, sposta=0.04, carne=True)
    f.riga([(43, 98), (53, 101)], PELLE[2]); f.parte([(45, 107, 2.6), (46, 110, 2.2)], [(36, 20, 30), (74, 44, 56), (116, 78, 84), (160, 120, 118)])
    for a, b in (((72, 72), (66, 90)), ((78, 74), (76, 92)), ((84, 74), (84, 88))): f.riga([a, b], PELLE[3])       # i tendini
    for x, y in ((62, 90), (72, 96), (81, 93)): f.riga([(x - 2, y), (x + 3, y - 1)], PELLE[2])                     # le nocche
    return np.dstack([f.rgb, np.where(f.a, 255, 0)]).astype(np.uint8)


def ell(a, cx, cy, rx, ry, c):
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]] + 0.5
    m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    a[m, :3] = c; a[m, 3] = 255
    return m


def bottone(giu):
    """la scatola di ferro col bottone rosso a fungo; 'giu' di quanti pixel e' premuto"""
    a = np.zeros((66, 96, 4), np.uint8)

    def rett(x0, y0, x1, y1, c): a[y0:y1, x0:x1, :3] = c; a[y0:y1, x0:x1, 3] = 255
    rett(8, 22, 88, 66, FERRO[0]); rett(9, 23, 87, 42, FERRO[3]); rett(9, 23, 87, 24, FERRO[5]); rett(9, 24, 10, 42, FERRO[4]); rett(86, 24, 87, 42, FERRO[2])
    rett(9, 42, 87, 43, FERRO[4]); rett(9, 43, 87, 65, FERRO[2]); rett(9, 43, 10, 65, FERRO[3]); rett(9, 62, 87, 65, FERRO[1])
    for x in (13, 80):
        for y in (27, 47, 57): rett(x, y, x + 3, y + 3, FERRO[1]); rett(x, y, x + 2, y + 2, FERRO[5])
    for k in range(5):                                                           # la targhetta a strisce
        x = 26 + k * 9; cv2.fillPoly(a, [np.array([(x, 58), (x + 5, 58), (x + 9, 48), (x + 4, 48)], np.int32)], (176, 142, 44, 255))
    rett(24, 47, 72, 48, FERRO[0]); rett(24, 59, 72, 60, FERRO[0])
    ell(a, 48, 32, 25, 10.5, FERRO[0]); ell(a, 48, 31, 24, 9.5, (150, 120, 42)); ell(a, 48, 32, 20, 7.5, (70, 52, 24)); ell(a, 48, 32.5, 18, 6.5, ROSSO[0])
    y = 20 + giu
    for v in range(y, 32): ell(a, 48, v + 0.5, 17, 6.5, ROSSO[1])
    acceso = giu > 3
    T = ROSSO if not acceso else [(110, 20, 24), (190, 40, 40), (236, 74, 60), (255, 120, 88), (255, 180, 140), (255, 226, 200)]
    ell(a, 48, y + 0.5, 17, 6.5, T[2]); ell(a, 47, y, 14.5, 5, T[3]); ell(a, 44, y - 1, 8, 2.6, T[4]); ell(a, 41.5, y - 1.7, 3, 1.1, T[5])
    return a


def foglio_mano():
    """5 fotogrammi 132x200: la mano sospesa, scende, preme (il bottone si accende), resta, si rialza"""
    m = mano(); W, H = 132, 232; o = np.zeros((H, W * 5, 4), np.uint8)
    for i, (alza, giu) in enumerate(((16, 0), (7, 0), (-6, 7), (-5, 6), (3, 2))):
        q = np.zeros((H, W, 4), np.uint8)
        b = bottone(giu); q[H - 66:, 26:122] = b
        y = H - 66 + 20 - 151 - MANICA - alza + 1; x = 74 - 52
        h = m.shape[0]; s = max(0, -y); k = m[s:, :]; d = q[y + s:y + s + k.shape[0], x:x + 110]; k = k[:d.shape[0], :110]
        t = k[..., 3] > 0; d[t] = k[t]
        v = np.clip((np.arange(H) - 2) / 44.0, 0, 1); q[..., 3] = np.round(q[..., 3] * (v * v * (3 - 2 * v))[:, None])        # la manica esce dal buio
        o[:, i * W:(i + 1) * W] = q
    return o, W


# ------------------------------------------------------------------------------------------------- il televisore
FILI = 130
SCHERMO = (16, 17, 112, 84)                                                      # x, y, larghezza, altezza


def televisore():
    """un vecchio televisore di legno, 172x126, con lo schermo bucato e le antenne"""
    W, H, SU = 172, 158 + FILI, 32 + FILI
    a = np.zeros((H, W, 4), np.uint8)
    for x in (24, 147):                                                          # i fili rossi a cui sta appeso: salgono e spariscono
        for y in range(SU):
            a[y, x] = df.FILO['chiaro' if y % 5 else 'medio'] + (int(255 * min(1, y / float(FILI))),)

    def rett(x0, y0, x1, y1, c): a[y0 + SU:y1 + SU, x0:x1, :3] = c; a[y0 + SU:y1 + SU, x0:x1, 3] = 255
    for (x0, y0), (x1, y1) in (((78, SU - 1), (40, SU - 30)), ((90, SU - 1), (134, SU - 27))):         # le antenne
        cv2.line(a, (x0, y0), (x1, y1), FERRO[0] + (255,), 3); cv2.line(a, (x0, y0), (x1, y1), FERRO[4] + (255,), 1)
        a[y1 - 2:y1 + 2, x1 - 2:x1 + 2] = FERRO[5] + (255,)
    rett(70, -5, 100, 2, LEGNO[0]); rett(71, -4, 99, 1, FERRO[2]); rett(72, -4, 98, -3, FERRO[4])
    rett(0, 0, 172, 118, LEGNO[0]); rett(1, 1, 171, 117, LEGNO[4]); rett(1, 1, 171, 3, LEGNO[6]); rett(1, 3, 3, 117, LEGNO[5]); rett(168, 3, 171, 117, LEGNO[2]); rett(1, 113, 171, 117, LEGNO[2])
    for y, x0, x1 in ((8, 30, 92), (11, 100, 164), (110, 12, 70), (108, 88, 150), (58, 4, 10), (72, 5, 11)): rett(x0, y, x1, y + 1, LEGNO[3])
    for x in (18, 140): rett(x, 118, x + 14, 124, LEGNO[0]); rett(x + 1, 118, x + 13, 123, LEGNO[2])
    x, y, w, h = SCHERMO
    rett(x - 8, y - 8, x + w + 8, y + h + 8, LEGNO[0]); rett(x - 7, y - 7, x + w + 7, y + h + 7, FERRO[3]); rett(x - 7, y - 7, x + w + 7, y - 6, FERRO[5])
    rett(x - 5, y - 5, x + w + 5, y + h + 5, FERRO[1]); rett(x - 2, y - 2, x + w + 2, y + h + 2, FERRO[0])
    rett(140, 9, 164, 109, LEGNO[0]); rett(141, 10, 163, 108, FERRO[2]); rett(141, 10, 163, 11, FERRO[4])
    for cy in (24, 48):                                                          # le manopole
        ell(a, 152, cy + SU, 9, 9, FERRO[0]); ell(a, 152, cy + SU, 8, 8, LEGNO[3]); ell(a, 151, cy - 1 + SU, 6, 6, LEGNO[5]); rett(151, cy - 7, 153, cy, LEGNO[0])
    for v in range(66, 104, 4): rett(144, v, 160, v + 2, FERRO[0])                 # la griglia
    b = np.zeros((H, W), np.uint8)                                                # lo schermo, con gli angoli tondi
    cv2.rectangle(b, (x + 7, y + SU), (x + w - 8, y + h - 1 + SU), 1, -1); cv2.rectangle(b, (x, y + 7 + SU), (x + w - 1, y + h - 8 + SU), 1, -1)
    for cx, cy in ((x + 7, y + 7), (x + w - 8, y + 7), (x + 7, y + h - 8), (x + w - 8, y + h - 8)): cv2.circle(b, (cx, cy + SU), 7, 1, -1)
    a[b > 0] = 0
    return a, (x, y + SU, w, h)


def ombra():
    """la sagoma nera del video: alta, sottile, le braccia troppo lunghe; 2 fotogrammi 44x104, la testa che si piega"""
    o = np.zeros((104, 88, 4), np.uint8)
    for i, t in enumerate((0, 4)):
        f = Foglio(44, 104); N = [(4, 4, 7)] * 5
        f.parte([(22 + t, 11, 7.2), (22 + t * 0.9, 15, 6.4)], N); f.parte([(22 + t * 0.6, 20, 2.6), (22, 27, 2.8)], N)
        f.parte([(13, 31, 4), (22, 28, 5), (31, 31, 4)], N); f.parte([(22, 32, 9), (22, 52, 6.4), (22, 60, 7)], N)
        f.parte([(12.5, 32, 3), (9, 54, 2.3), (9 - t / 3, 76, 1.8)], N); f.parte([(31.5, 32, 3), (35, 54, 2.3), (35, 77, 1.8)], N)
        for x in (7, 9, 11): f.parte([(x - t / 3, 75, 1.0), (x - 1 - t / 3, 84, 0.8)], N)
        for x in (33, 35, 37): f.parte([(x, 76, 1.0), (x + 1, 85, 0.8)], N)
        f.parte([(18.5, 60, 4), (18, 82, 2.8), (17, 101, 2.4)], N); f.parte([(25.5, 60, 4), (26, 82, 2.8), (27, 101, 2.4)], N)
        o[:, i * 44:(i + 1) * 44] = np.dstack([f.rgb, np.where(f.a, 255, 0)])
    return o


# ------------------------------------------------------------------------------------------------- gli occhi senza finestra
def occhio(largo, alto, apre, guarda):
    """un occhio che si apre nel buio: solo lui e l'orlo delle palpebre; lo stesso occhio della chiocciola"""
    W, H = largo + 14, alto + 18
    a = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    cx, cy, r = W / 2.0, H / 2.0 + 1, largo / 2.0
    c = np.sqrt(np.clip(1 - ((xx - cx) / r) ** 2, 0, 1)); c = c ** 1.35                       # a mandorla
    su, giu = cy - alto * 0.56 * apre * c, cy + alto * 0.44 * apre * c
    k = alto / 48.0
    pal = (np.abs(xx - cx) < r + 4) & (yy > su - 5 - 3 * apre * c) & (yy < giu + 4)
    c2 = np.sqrt(np.clip(1 - ((xx - cx) / (r + 5)) ** 2, 0, 1))
    pal &= (yy > cy - (alto * 0.56 * apre + 9) * c2) & (yy < cy + (alto * 0.44 * apre + 6) * c2)
    a[pal, :3] = ct.PELLE[0]; a[pal, 3] = 255
    m = pal & (yy > su - 3) & (yy < su); a[m, :3] = ct.PELLE[2]
    m = pal & (yy > giu) & (yy < giu + 2); a[m, :3] = ct.PELLE[1]
    dentro = (yy >= su) & (yy <= giu) & (np.abs(xx - cx) < r) & (apre > 0.02)
    a[dentro, 3] = 255
    a[dentro, :3] = ct.BIANCO[2]
    a[dentro & (np.abs(xx - cx) > r * 0.66), :3] = ct.BIANCO[1]
    a[dentro & (yy < su + 3.6 * k + 1), :3] = ct.BIANCO[0]
    for x0, v, s in ((-0.94, 2, 0.5), (-0.9, -3, -0.3), (0.93, 1, -0.5), (0.9, -4, 0.35)):       # le vene
        for j in range(int(r * 0.34)):
            x, y = int(cx + x0 * r - np.sign(x0) * j), int(cy + v + s * j * 0.5 + (j // 3) % 2)
            if dentro[y, x]: a[y, x, :3] = (150, 74, 78)
    q = 13.2 * k
    d = np.hypot(xx - cx - guarda * k, (yy - cy + 1) / 1.04)
    for raggio, col in ((1.0, ct.IRIDE[0]), (0.89, ct.IRIDE[1])): a[dentro & (d < q * raggio), :3] = col
    g = np.arctan2(yy - cy + 1, xx - cx - guarda * k)
    a[dentro & (d < q * 0.85) & (d > q * 0.45) & ((np.floor((g + np.pi) / (2 * np.pi) * (22 if k > 0.8 else 16)) % 2) == 0), :3] = ct.IRIDE[2]
    a[dentro & (d < q * 0.64) & (d > q * 0.47), :3] = ct.IRIDE[3]
    a[dentro & (d < q * 0.47), :3] = (7, 4, 8)
    s = max(1.0, 2 * k); a[dentro & (np.abs(xx - cx - guarda * k + 5 * k) < s) & (np.abs(yy - cy + 7 * k) < s), :3] = (232, 230, 226)
    m = pal & (yy >= su - 1) & (yy < su + 1) & (np.abs(xx - cx) < r); a[m, :3] = (16, 10, 16)
    return a


def foglio_occhio(largo, alto):
    F = [occhio(largo, alto, *q) for q in ((0.0, 0), (0.28, -6), (0.64, -6), (1, -9), (1, 0), (1, 9))]
    F[0][:] = 0                                                                   # chiuso: niente
    return np.concatenate(F, 1), F[0].shape[1]


# ------------------------------------------------------------------------------------------------- la figura enorme
def sfuma(m, s):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


def figura():
    """la testa (coi due fiocchi), il busto e un braccio, a un quarto: solo quanto coprono, con gli orli che si perdono"""
    def tela(w, h): return np.zeros((h, w), np.uint8)

    def salva(nome, m, s, orlo=None):
        a = sfuma(m, s)
        if orlo is not None: a = a * orlo
        o = np.zeros(m.shape + (4,), np.uint8); o[..., 3] = np.round(np.clip(a, 0, 1) * 255); sp.scrivi(nome, o)
        return o
    t = tela(132, 118)                                                            # 528x472 sullo schermo
    cv2.ellipse(t, (66, 62), (29, 35), 0, 0, 360, 1, -1)
    cv2.ellipse(t, (66, 46), (36, 30), 0, 180, 360, 1, -1)
    for x, g in ((34, 24), (98, -24)):                                            # i fiocchi: due ali e il nodo
        for d in (-1, 1): cv2.ellipse(t, (x + d * 10, 20 + (g > 0) * (d > 0) * 3 + (g < 0) * (d < 0) * 3), (11, 8), g + d * 22, 0, 360, 1, -1)
        cv2.circle(t, (x, 21), 5, 1, -1)
    for x, d in ((33, -1), (99, 1)):                                              # i boccoli
        for k in range(6): cv2.ellipse(t, (x + d * (k % 2) * 3, 52 + k * 10), (9 - k // 2, 8), 0, 0, 360, 1, -1)
    yy, xx = np.mgrid[0:118, 0:132]
    salva('figura_testa', t, 2.8, np.clip((118 - yy) / 26.0, 0, 1))
    b = tela(240, 190)                                                            # 960x760
    cv2.fillPoly(b, [np.array([(104, 0), (136, 0), (142, 22), (182, 38), (206, 62), (212, 190), (28, 190), (34, 62), (58, 38), (98, 22)], np.int32)], 1)
    yy, xx = np.mgrid[0:190, 0:240]
    salva('figura_busto', b, 5.0, np.clip((190 - yy) / 120.0, 0, 1))
    r = tela(70, 210)                                                             # 280x840: la spalla in alto (35, 16), la mano in fondo
    for (x0, y0, r0), (x1, y1, r1) in (((35, 16, 13), (26, 92, 9)), ((26, 92, 9), (38, 160, 6))):
        for k in range(60): cv2.circle(r, (int(x0 + (x1 - x0) * k / 59.0), int(y0 + (y1 - y0) * k / 59.0)), int(r0 + (r1 - r0) * k / 59.0), 1, -1)
    cv2.ellipse(r, (39, 168), (9, 11), 0, 0, 360, 1, -1)
    for x, d, l in ((31, -9, 26), (35, -3, 33), (40, 2, 35), (45, 7, 31), (48, 13, 20)):
        cv2.line(r, (x, 172), (x + d, 172 + l), 1, 4)
    salva('figura_braccio', r, 2.5)


# dove e quando. 'mani': l'angolo del fotogramma, specchiata o no, fra che altezze di Lei c'e' e quale televisore accende; 'video': l'angolo
# del foglio (coi fili), fra che altezze di Lei; 'occhi': il centro, quale foglio, da quanto lontano si apre. Lei passa sui pianerottoli a
# sinistra a y 620-726 (+470 per i seguenti), a destra a 855-960: le visioni stanno li' accanto, dalla parte del vuoto
MANI = [(278, 540, True, 470, 800, 0), (990, 1246, False, 1205, 1500, 1)]
VIDEO = [(996, 708 - FILI, 470, 1100), (236, 1412 - FILI, 1205, 1840)]
OCCHI = [(1090, 452, 0, 300), (1186, 392, 1, 320), (912, 717, 1, 200), (150, 660, 0, 360), (200, 742, 1, 340), (1290, 968, 0, 380), (488, 952, 1, 200), (186, 984, 0, 330), (276, 1052, 1, 290),
         (114, 1078, 1, 380), (1060, 1196, 1, 270), (912, 1187, 1, 200), (1276, 1214, 0, 370), (330, 1360, 1, 270), (488, 1422, 1, 200), (912, 1657, 1, 200), (1090, 1716, 0, 300), (1190, 1784, 1, 330),
         (1064, 1806, 1, 280), (470, 1972, 0, 480), (1120, 1960, 1, 380)]
SOTTO = 'pezzi/casa/sotto/'


def dati(vuoto):
    """la voce 'visioni' del json della zona; vuoto: il file che dice dove non c'e' niente davanti"""
    w = lambda n: Image.open(os.path.join(sp.ART, SOTTO + n + '.png')).size
    m, t, o1, o2 = w('visione_mano'), w('visione_tv'), w('visione_occhio_1'), w('visione_occhio_2')
    return {'vuoto': vuoto, 'mano': {'file': SOTTO + 'visione_mano.png', 'n': 5, 'w': m[0] // 5, 'h': m[1]}, 'tv': {'file': SOTTO + 'visione_tv.png', 'w': t[0], 'h': t[1], 'schermo': [SCHERMO[0], SCHERMO[1] + 32 + FILI, SCHERMO[2], SCHERMO[3]]},
            'ombra': {'file': SOTTO + 'visione_ombra.png', 'n': 2, 'w': 44, 'h': 104}, 'fogli': [{'file': SOTTO + 'visione_occhio_%d.png' % k, 'w': q[0] // 6, 'h': q[1]} for k, q in ((1, o1), (2, o2))],
            'figura': {k: SOTTO + 'figura_%s.png' % k for k in ('testa', 'busto', 'braccio')},
            'mani': [{'x': x, 'y': y, 'specchio': s, 'da': a, 'a': b, 'video': v} for x, y, s, a, b, v in MANI], 'video': [{'x': x, 'y': y, 'da': a, 'a': b} for x, y, a, b in VIDEO], 'occhi': [[x, y, k, int(r * 1.28)] for x, y, k, r in OCCHI]}


def quanto_si_vede(V):
    """ogni visione sta davvero nel vuoto: V quanto copre la scala (0-1); la parte che resta scoperta"""
    def parte(x0, y0, w, h):
        return 1 - float(V[max(0, y0):y0 + h, max(0, x0):x0 + w].mean())
    q = [('mano', i, parte(x + 20, y + 20, 100, 190)) for i, (x, y, *_) in enumerate(MANI)] + [('video', i, parte(x, y + FILI + 32, 172, 126)) for i, (x, y, *_) in enumerate(VIDEO)]
    q += [('occhio', i, parte(x - (36, 22)[k], y - (24, 15)[k], (72, 44)[k], (48, 30)[k])) for i, (x, y, k, r) in enumerate(OCCHI)]
    print('visioni scoperte:', ' '.join('%s%d %.2f' % v for v in q if v[2] < 0.97) or 'tutte')
    for n, i, v in q: assert v > 0.72, ('coperta', n, i, v)


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    d = os.path.join(sp.ART, 'pezzi/casa/sotto')
    for f in os.listdir(d):
        if f.startswith(('visione_', 'figura_')): os.remove(os.path.join(d, f))
    m, w = foglio_mano(); sp.scrivi('visione_mano', m)
    tv, sch = televisore(); sp.scrivi('visione_tv', tv)
    om = ombra(); sp.scrivi('visione_ombra', om)
    o1, w1 = foglio_occhio(74, 50); sp.scrivi('visione_occhio_1', o1)
    o2, w2 = foglio_occhio(44, 30); sp.scrivi('visione_occhio_2', o2)
    figura()
    print('mano', m.shape, w, 'tv', tv.shape, sch, 'occhi', o1.shape, w1, o2.shape, w2)
    if prove:
        o = Image.new('RGBA', (900, 560), (9, 14, 25, 255)); y = 4
        for a, x, y in ((m, 4, 4), (tv, 700, 4), (om, 704, 300), (o1, 4, 240), (o2, 4, 320)): o.alpha_composite(Image.fromarray(a), (x, y))
        o.convert('RGB').resize((1800, 1120), 0).save(os.path.join(prove, 'visioni.png'))


if __name__ == '__main__':
    main()
