"""La porta blindata fra lo studio e la chiocciola (v237, 1 gennaio 2027; Bru: "l'entrata verso il circolo non deve essere una crepa
sul muro ma una porta blindata").

    /usr/bin/python3 -I strumenti/livelli/casa_blindata.py [cartella_prove]      (1 s)

Acciaio nei toni della porta di ferro dello Squarcio (foglio di Bru), il volante in quelli della valvola. Si apre come le porte della
base quando Lei si avvicina (modello.html, disegnaPorte): il volante gira, i chiavistelli rientrano, l'anta pesante ruota in dentro.
Scrive pezzi/casa/porte/blindata.png (N fotogrammi) e casa_porte.json, che costruisci.py unisce a porte.json. casa_studio.py mette
il fotogramma 0 nella mappa con posa()."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
S = [(16, 18, 21), (25, 28, 32), (38, 43, 47), (49, 51, 55), (57, 60, 64), (63, 67, 71), (73, 78, 82), (84, 89, 95), (95, 101, 106), (105, 111, 117), (117, 123, 129), (150, 156, 160)]
R = [(36, 24, 22), (66, 42, 34), (94, 61, 50), (124, 84, 62), (158, 114, 84), (192, 152, 110)]
L, A = 124, 142                                       # il riquadro: la riga A e' il piede del muro
VX, VY, VL, VA = 22, 30, 80, 112                      # il vano (e l'anta)
N, MS = 16, 50


def _q(a, x0, y0, x1, y1, c):
    a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = tuple(c) + (255,)


def borchia(a, x, y, s=4):
    """una borchia tonda: la luce in alto a sinistra, l'ombra sotto"""
    if s == 4:
        _q(a, x + 1, y + 4, x + 4, y + 5, S[2]); _q(a, x + 4, y + 1, x + 5, y + 4, S[2])
        _q(a, x + 1, y, x + 3, y + 4, S[7]); _q(a, x, y + 1, x + 4, y + 3, S[7])
        _q(a, x + 1, y + 1, x + 2, y + 2, S[11]); _q(a, x + 1, y, x + 2, y + 1, S[9]); _q(a, x, y + 1, x + 1, y + 2, S[9]); _q(a, x + 3, y + 2, x + 4, y + 3, S[4]); _q(a, x + 2, y + 3, x + 3, y + 4, S[4])
    else:
        _q(a, x, y, x + 3, y + 3, S[7]); _q(a, x, y, x + 1, y + 1, S[10]); _q(a, x + 2, y + 2, x + 3, y + 3, S[3]); _q(a, x + 1, y + 3, x + 3, y + 4, S[2])


def telaio():
    """il telaio nel muro, col vano trasparente"""
    a = np.zeros((A, L, 4), np.uint8)
    _q(a, 2, 5, L - 2, A, S[0]); _q(a, 3, 6, L - 3, A, S[6])
    _q(a, 3, 6, L - 3, 8, S[10]); _q(a, 3, 8, L - 3, 9, S[8]); _q(a, 3, 6, 5, A, S[9]); _q(a, L - 5, 8, L - 3, A, S[3])
    _q(a, 5, 27, L - 5, 28, S[4])
    # lo smusso verso il vano: sopra e a sinistra in ombra, a destra in luce
    for k, (c_su, c_sx, c_dx) in enumerate(((S[7], S[7], S[9]), (S[3], S[3], S[8]), (S[2], S[2], S[7]), (S[1], S[1], S[5]))):
        d = 5 - k
        _q(a, VX - d, VY - d, VX + VL + d, VY - d + 1, c_su); _q(a, VX - d, VY - d + 1, VX - d + 1, A, c_sx); _q(a, VX + VL + d - 1, VY - d + 1, VX + VL + d, A, c_dx)
    _q(a, VX - 1, VY - 1, VX + VL + 1, A, S[0])
    for x in range(10, L - 10, 20): borchia(a, x, 15)
    for y in range(40, A - 10, 20):
        borchia(a, 8, y); borchia(a, L - 13, y)
    # i fori dei chiavistelli negli stipiti
    for y in (VY + 54,):
        _q(a, VX - 4, y, VX, y + 9, S[0]); _q(a, VX + VL, y, VX + VL + 4, y + 9, S[0])
    a[VY:, VX:VX + VL] = 0
    return a


def barra(a, x0, y0, x1, y1, giu):
    """un chiavistello tondo di 7 pixel: steso (giu=False) o in piedi"""
    for k, c in enumerate((S[1], S[8], S[10], S[7], S[6], S[3], S[1])):
        if giu: _q(a, x0 + k, y0, x0 + k + 1, y1, c)
        else: _q(a, x0, y0 + k, x1, y0 + k + 1, c)


def manicotto(a, x, y, w, h):
    _q(a, x, y, x + w, y + h, S[0]); _q(a, x + 1, y + 1, x + w - 1, y + h - 1, S[5]); _q(a, x + 1, y + 1, x + w - 1, y + 2, S[9]); _q(a, x + 1, y + 1, x + 2, y + h - 1, S[8])
    _q(a, x + 2, y + h - 2, x + w - 1, y + h - 1, S[2]); _q(a, x + w - 2, y + 2, x + w - 1, y + h - 1, S[3])


def volante(a, cx, cy, giro):
    """il volante: l'anello, cinque razze, il mozzo; visto di fronte, girato di 'giro' gradi"""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(float)
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    luce = -(dx * 0.6 + dy * 0.8) / np.maximum(r, 1e-6)
    # l'ombra sulla porta
    o = (np.abs(np.hypot(dx - 2, dy - 3) - 13.5) < 2.4)
    a[o, :3] = (a[o, :3] * 0.55).astype(np.uint8)
    for k in range(5):
        g = math.radians(giro + 72 * k - 90); ux, uy = math.cos(g), math.sin(g)
        d = dx * -uy + dy * ux; lungo = dx * ux + dy * uy
        m = (lungo > 2) & (lungo < 13)
        b = m & (np.abs(d) < 2.0); a[b] = R[0] + (255,)
        chiaro = (uy * 0.6 - ux * 0.8)                          # la parte della razza verso la luce
        i = m & (np.abs(d) < 1.1); a[i] = R[3] + (255,)
        j = m & (d * (1 if chiaro < 0 else -1) > 0) & (np.abs(d) < 1.1); a[j] = R[4] + (255,)
    m = np.abs(r - 13.5) < 3.0; a[m] = R[0] + (255,)
    m = np.abs(r - 13.5) < 2.1; a[m] = R[2] + (255,)
    a[m & (luce > 0.0)] = R[3] + (255,); a[m & (luce > 0.0) & (r > 13.5)] = R[4] + (255,); a[m & (luce > 0.72) & (r > 13.9)] = R[5] + (255,)
    a[m & (luce < -0.55) & (r > 13.5)] = R[1] + (255,)
    a[r < 5.4] = R[0] + (255,); a[r < 4.5] = R[3] + (255,); a[(r < 4.5) & (luce > 0.35) & (r > 2.0)] = R[5] + (255,); a[(r < 4.5) & (luce < -0.35) & (r > 2.0)] = R[2] + (255,); a[r < 1.6] = R[1] + (255,)


def anta(giro=0.0, dentro=0, ruota=True):
    """l'anta chiusa, vista di fronte; 'dentro': quanto sono rientrati i chiavistelli"""
    a = np.zeros((VA, VL, 4), np.uint8)
    _q(a, 0, 0, VL, VA, S[0]); _q(a, 1, 1, VL - 1, VA - 1, S[5])
    _q(a, 1, 1, VL - 1, 2, S[9]); _q(a, 1, 1, 2, VA - 1, S[8]); _q(a, 2, VA - 3, VL - 1, VA - 1, S[2]); _q(a, VL - 3, 2, VL - 1, VA - 1, S[2])
    # la fascia attorno, imbullonata
    for x in range(5, VL - 6, 11):
        borchia(a, x, 4, 3); borchia(a, x, VA - 9, 3)
    for y in range(15, VA - 14, 11):
        borchia(a, 4, y, 3); borchia(a, VL - 8, y, 3)
    # il pannello di mezzo, incassato
    _q(a, 11, 11, VL - 11, VA - 12, S[1]); _q(a, 12, 12, VL - 11, VA - 12, S[8]); _q(a, 12, 12, VL - 12, VA - 13, S[4])
    P = np.zeros((VA, VL), bool); P[12:VA - 13, 12:VL - 12] = True
    yy, xx = np.mgrid[0:VA, 0:VL]
    lume = P & ((xx + yy * 0.5) % 200 > 44) & ((xx + yy * 0.5) % 200 < 58); a[lume] = S[5] + (255,)           # un riflesso largo, di sbieco
    _q(a, 12, VA - 22, VL - 12, VA - 13, S[3])
    for k, (x, y, w) in enumerate(((16, VA - 17, 11), (46, VA - 19, 16), (52, 30, 8), (15, 74, 6))):           # la ruggine, a chiazze piatte
        _q(a, x, y, x + w, y + 2, (70, 62, 58)); _q(a, x + 2, y + 2, x + w - 2, y + 3, (80, 64, 54))
    # lo spioncino a fessura
    _q(a, 26, 17, 54, 27, S[0]); _q(a, 27, 18, 53, 26, S[7]); _q(a, 27, 18, 53, 19, S[10]); _q(a, 29, 20, 51, 24, S[0]); _q(a, 30, 21, 40, 22, (40, 60, 78)); _q(a, 43, 22, 48, 23, (40, 60, 78))
    cx, cy = VL // 2, 58
    barra(a, 2 + dentro, cy - 3, VL - 2 - dentro, cy + 4, False)
    barra(a, cx - 3, 29 + 0, cx + 4, VA - 3 - dentro, True)
    for x in (14, VL - 22): manicotto(a, x, cy - 6, 8, 13)
    manicotto(a, cx - 6, 32, 13, 8); manicotto(a, cx - 6, VA - 26, 13, 8)
    # la piastra del volante
    m = np.abs(xx - cx) + np.abs(yy - cy) < 27; m &= (np.abs(xx - cx) < 20) & (np.abs(yy - cy) < 20); a[m] = S[0] + (255,)
    m = (np.abs(xx - cx) + np.abs(yy - cy) < 25) & (np.abs(xx - cx) < 19) & (np.abs(yy - cy) < 19); a[m] = S[6] + (255,)
    a[m & ((yy - cy == -18) | (xx - cx == -18))] = S[9] + (255,); a[m & ((yy - cy == 18) | (xx - cx == 18))] = S[3] + (255,)
    if ruota: volante(a, cx, cy, giro)
    return a


def cerniere(a):
    for y in (VY + 14, VY + 80):
        _q(a, VX - 7, y, VX + 6, y + 20, S[0])
        for k, c in enumerate((S[4], S[8], S[10], S[9], S[7], S[6], S[6], S[5], S[4], S[3], S[2])): _q(a, VX - 6 + k, y + 1, VX - 5 + k, y + 19, c)
        for z in (6, 13): _q(a, VX - 6, y + z, VX + 5, y + z + 1, S[1])


def dietro():
    """di la': il pavimento di legno del vestibolo che si perde nel buio, a gradini"""
    a = np.zeros((VA, VL, 4), np.uint8); _q(a, 0, 0, VL, VA, (0, 2, 3))
    p = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/interni/parquet.png')).convert('RGB'))[:, :36]
    for j in range(2):
        for i in range(3):
            x0, y0 = i * 36 - 14, VA - 36 * (j + 1)
            for y in range(36):
                f = (0.50, 0.38, 0.27, 0.17, 0.09, 0.04)[min(5, (VA - 1 - (y0 + y)) // 12)]
                for x in range(36):
                    if 0 <= x0 + x < VL: a[y0 + y, x0 + x, :3] = (p[y, x] * f).astype(np.uint8)
    return a


def girata(gradi):
    """l'anta che ruota in dentro sul cardine di sinistra: le colonne si stringono, l'altro lato sale (e' piu' lontano)"""
    f = math.radians(gradi)
    w, su = max(8, int(round(VL * math.cos(f)))), int(round(VL * math.sin(f) * 0.46))
    if gradi >= 76: w, su = 18, 36
    src = anta(144, 10, ruota=gradi < 60)
    if gradi >= 60: src[..., :3] = anta_semplice()[..., :3]
    o = np.zeros((VA, VL, 4), np.uint8)
    buio = 1.0 - 0.45 * math.sin(f)
    for x in range(w):
        u = min(VL - 1, int((x + 0.5) * VL / w)); s = int((x + 0.5) * su / w)
        o[0:VA - s, x] = src[s:VA, u]
    o[..., :3] = (o[..., :3] * buio).astype(np.uint8)
    t = int(round(9 * math.sin(f)))                                # lo spessore, dalla parte del cardine
    if t > 1:
        o2 = np.zeros_like(o); o2[:, t:] = o[:, :-t]; o = o2
        _q(o, 0, 0, t, VA, S[6]); _q(o, 0, 0, 1, VA, S[9]); _q(o, t - 1, 0, t, VA, S[1])
        for y in range(8, VA - 8, 24): _q(o, 2, y, max(3, t - 2), y + 3, S[3])
    return o


def anta_semplice():
    """l'anta quasi di taglio: niente borchie ne' volante, le righe lunghe e basta"""
    a = anta(0, 10, False)
    _q(a, 1, 1, VL - 1, VA - 1, S[4]); _q(a, 1, 1, VL - 1, 3, S[8]); _q(a, 11, 12, VL - 11, VA - 14, S[2]); _q(a, 15, 15, VL - 13, VA - 15, S[3]); _q(a, 12, 53, VL - 12, 63, S[6]); _q(a, 12, 61, VL - 12, 63, S[1]); _q(a, 30, 36, 50, 80, S[5])
    return a


def fotogrammi():
    T, D = telaio(), dietro()
    out = []
    for k in range(N):
        a = np.zeros((A, L, 4), np.uint8)
        a[VY:, VX:VX + VL] = D
        if k < 7:
            v = anta((0, 20, 48, 84, 116, 136, 144)[k], (0, 0, 0, 3, 6, 9, 10)[k])
        else:
            v = girata((9, 20, 33, 46, 57, 66, 73, 78, 78)[k - 7])
        m = v[..., 3] > 0; a[VY:, VX:VX + VL][m] = v[m]
        m = T[..., 3] > 0; a[m] = T[m]
        cerniere(a)
        out.append(a)
    return out


def posa(M, x, y):
    """la porta chiusa nella mappa col piede in (x, y): la porta, la soglia a strisce sul pavimento, la spia rossa sopra"""
    a = fotogrammi()[0]; x0, y0 = x - L // 2, y - A
    m = a[..., 3] > 0; M[y0:y, x0:x0 + L][m] = a[m][:, :3]
    p = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/pericolo.png')).convert('RGB'))[2:12, 3:42]            # due strisce: si ripete ogni 39
    s = np.zeros((14, VL + 8, 3), np.uint8); s[:] = S[6]; s[0] = S[9]; s[-1] = S[1]; s[:, 0] = S[8]; s[:, -1] = S[2]
    w = VL + 4; s[2:12, 2:2 + w] = np.concatenate([p, p, p], 1)[:, :w]; s[1, 2:2 + w] = S[2]; s[12, 2:2 + w] = S[8]
    M[y:y + 14, x - s.shape[1] // 2:x - s.shape[1] // 2 + s.shape[1]] = s
    M[y + 14, x - s.shape[1] // 2 + 1:x + s.shape[1] // 2 + 1] = (M[y + 14, x - s.shape[1] // 2 + 1:x + s.shape[1] // 2 + 1] * 0.5).astype(np.uint8)
    return x0, y0


def spia(H, W, x, y):
    """la spia rossa col pezzo (lampada_rossa) in (x, y): il vetro acceso e poca luce attorno che muore piano; per so.scrivi_notte"""
    from scipy.ndimage import gaussian_filter
    lam = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/lampada_rossa.png')).convert('RGBA'))
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    alone = 0.62 * np.clip(1 - np.hypot(xx - x - 9, (yy - y - 22) * 0.9) / 96.0, 0, 1) ** 2.2
    vetro = np.zeros((H, W)); h, w = lam.shape[:2]
    vetro[y:y + h, x:x + w] = (lam[..., 3] > 127) & (lam[..., 0].astype(int) - lam[..., 1] > 50)
    return [(alone, (1.0, 0.34, 0.30)), (gaussian_filter(vetro, 0.8), (1.0, 0.92, 0.9))]


def main(prove=None):
    F = fotogrammi()
    d = os.path.join(ART, 'pezzi/casa/porte'); os.makedirs(d, exist_ok=True)
    Image.fromarray(np.concatenate(F, 1)).save(os.path.join(d, 'blindata.png'), optimize=True)
    import casa_studio as cs
    import casa_tunnel as ct
    dove = {'casa_studio': ('studio', cs.BLINDATA, cs.MURO), 'casa_tunnel': ('chiocciola',) + ct.PORTA}
    with open(os.path.join(ART, 'casa_porte.json'), 'w', encoding='utf-8') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa_blindata.py: non toccare a mano.',
                   'porte': {z: [{'nome': n + '_blindata', 'n': N, 'ms': MS, 'x': x - L // 2, 'y': y - A, 'vicino': [x - 46, y - 8, x + 46, y + 92],
                                  'file': 'pezzi/casa/porte/blindata.png'}] for z, (n, x, y) in dove.items()}}, f, indent=1)
    if prove:
        k = 3; o = Image.new('RGB', (8 * (L + 6) * k // 1, 2 * (A + 6) * k), (60, 44, 60))
        for i, a in enumerate(F):
            z = Image.fromarray(a).resize((L * k, A * k), 0); o.paste(z, ((i % 8) * (L + 6) * k, (i // 8) * (A + 6) * k), z)
        o.save(os.path.join(prove, 'blindata.png'))


if __name__ == '__main__':
    sys.path.insert(0, QUI)
    main(sys.argv[1] if len(sys.argv) > 1 else None)
