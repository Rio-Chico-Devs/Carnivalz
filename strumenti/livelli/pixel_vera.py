"""Da un disegno con pixel finti (Gemini) a pixel art vera coi pixel di Lei (dicembre 2026, Bru: "le immagini hanno
noise ... non sono vera pixel art, mi da fastidio che ci siano tutti quei colori, sembra sfocata e non ben definita come
il personaggio, quello e' il nostro problema").

Un disegno di Gemini ha circa 672x378 quadretti, larghi 2 pixel su 1344: a 1:1 sono il doppio di quelli di Lei. Qui
ogni quadretto diventa un pixel, e tutto il resto (rumore, toni quasi uguali, bordi molli) sparisce:
  1. il rumore della compressione via (NLM), poi i materiali si staccano: linee scure piu' scure, creste piu' chiare;
  2. ogni bordo molle va da una parte o dall'altra (kuwahara 2x2): niente toni di mezzo;
  3. pochi toni, tutti lontani fra loro (tavolozza: i due piu' vicini si uniscono finche' distano 'passo');
  4. i colori di tutti i pixel scelti insieme pagando ogni confine (Potts, alfa-espansione): il rumore non conviene, le
     forme e le linee si'; dove il disegno ha un bordo vero il confine costa poco;
  5. le macchiette via.

  /usr/bin/python3 -I strumenti/livelli/pixel_vera.py DISEGNO USCITA.png [passo] [lam]      (15 s)
Serve: /usr/bin/python3 -m pip install --break-system-packages PyMaxflow
"""
import sys

import cv2
import maxflow
import numpy as np
from PIL import Image

LARGO, ALTO = 672, 378                     # i quadretti di un disegno 16:9: la mappa che ne esce
PESO = np.array([1., 1.5, 1.5], np.float32)       # il colore conta piu' della luce: la pietra non e' terra
VIC = [((0, 1), 1.), ((1, 0), 1.), ((1, 1), .7), ((1, -1), .7)]


def lab(a):
    return cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def rgb(L):
    return (cv2.cvtColor(L.astype(np.float32), cv2.COLOR_Lab2RGB).clip(0, 1) * 255).round().astype(np.uint8)


def kuwahara(L, giri=2):
    """ogni pixel prende la media del quadratino 2x2 piu' uniforme fra i quattro che lo contengono"""
    for _ in range(giri):
        P = np.pad(L, ((1, 1), (1, 1), (0, 0)), 'edge')
        q = (P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:]) / 4
        q2 = (P[:-1, :-1] ** 2 + P[1:, :-1] ** 2 + P[:-1, 1:] ** 2 + P[1:, 1:] ** 2) / 4
        var = (q2 - q ** 2).sum(-1)
        H, W = L.shape[:2]
        zone = [(slice(dy, dy + H), slice(dx, dx + W)) for dy in (0, 1) for dx in (0, 1)]
        i = np.argmin(np.stack([var[z] for z in zone]), 0)
        L = np.take_along_axis(np.stack([q[z] for z in zone]), i[None, ..., None], 0)[0]
    return L.astype(np.float32)


def prepara(im, h=4, luce=.35, scuro=.8, chiaro=.35, sat=1.15, forza=1.16):
    """il disegno senza rumore e coi materiali staccati (la luce media resta la sua); e quanto ogni pixel e' una linea"""
    dn = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(im), None, h, h + 3, 3, 13)
    L = lab(dn)
    l = L[..., 0]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    m = cv2.GaussianBlur(l, (0, 0), .8)
    bh = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k) - m
    th = m - cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    n = l + luce * (l - cv2.GaussianBlur(l, (0, 0), 14)) - scuro * np.maximum(bh - 2, 0) + chiaro * np.maximum(th - 2, 0)
    linea = np.maximum(bh, th)
    L[..., 0] = ((n - n.mean()) * forza + l.mean() + 1.5).clip(2, 97)
    L[..., 1:] *= sat
    return kuwahara(L), linea


def tavolozza(L, passo, K0=72, seme=1):
    """i toni delle masse: k-means sui pixel in zone piatte, poi i due piu' vicini si uniscono finche' tutti distano"""
    g = np.maximum(np.abs(np.diff(L, axis=1, append=L[:, -1:])).sum(-1), np.abs(np.diff(L, axis=0, append=L[-1:])).sum(-1))
    x = L[g < 6]
    x = x[np.random.default_rng(seme).choice(len(x), min(90000, len(x)), False)]
    cv2.setRNGSeed(seme)
    _, l, c = cv2.kmeans(x, K0, None, (3, 60, .1), 3, cv2.KMEANS_PP_CENTERS)
    n = np.bincount(l.ravel(), minlength=K0).astype(float)
    c = c.astype(float)
    while len(c) > 2:
        d = np.sqrt(((c[:, None] - c[None]) ** 2).sum(-1))
        np.fill_diagonal(d, 1e9)
        i, j = np.unravel_index(d.argmin(), d.shape)
        if d[i, j] >= passo:
            break
        c[i] = (c[i] * n[i] + c[j] * n[j]) / (n[i] + n[j])
        n[i] += n[j]
        c, n = np.delete(c, j, 0), np.delete(n, j)
    return c.astype(np.float32)


def costo(L, C, lato, linea=None, T=24.):
    """quanto ogni tono va male su ogni quadretto, col tetto T: un bordo sta da una parte, non a meta'; le linee
    sottili contano di piu' (gli steli)"""
    d = np.minimum(((L[:, :, None] - C[None, None]) ** 2).sum(-1), T * T)
    if linea is not None:
        d = d * (1 + np.minimum(np.maximum(linea - 3, 0), 12) / 8)[..., None]
    H, W, K = d.shape
    return d.reshape(H // lato, lato, W // lato, lato, K).mean((1, 3))


def potts(D, lam, G, giri=3):
    """alfa-espansione: tutti i pixel insieme, pagando ogni confine (meno dove il disegno G ha un bordo vero)"""
    H, W, K = D.shape
    l = D.argmin(-1)
    coppie = []
    for (dy, dx), w in VIC:
        sp = (slice(0, H - dy), slice(max(0, -dx), W - max(0, dx)))
        sq = (slice(dy, H), slice(max(0, dx), W + min(0, dx)))
        s = np.zeros((3, 3))
        s[1 + dy, 1 + dx] = 1
        coppie.append((sp, sq, w * lam * (.3 + .7 * np.exp(-((G[sp] - G[sq]) ** 2).sum(-1) / 90.)), s))
    for _ in range(giri):
        cambiati = 0
        for a in np.argsort(-np.bincount(l.ravel(), minlength=K)):
            g = maxflow.Graph[float](H * W, 4 * H * W)
            nn = g.add_grid_nodes((H, W))
            u1 = D[..., a].astype(float).copy()
            u0 = np.take_along_axis(D, l[..., None], -1)[..., 0].astype(float)
            for sp, sq, w, s in coppie:
                A, B, C = w * (l[sp] != l[sq]), w * (l[sp] != a), w * (l[sq] != a)
                u1[sp] += C - A
                u1[sq] += -C
                cap = np.zeros((H, W))
                cap[sp] = B + C - A
                g.add_grid_edges(nn, cap, s, symmetric=False)
            g.add_grid_tedges(nn, u1, u0)
            g.maxflow()
            x = g.get_grid_segments(nn)
            cambiati += int((x & (l != a)).sum())
            l = np.where(x, a, l)
        if cambiati < H * W * .0005:
            break
    return l


def macchiette(l, C, minimo=4, salva=24., tenui=10, soglia=11.):
    """via le macchiette: sotto 'minimo' pixel, e sotto 'tenui' se si staccano poco; restano i segni forti di 3 pixel"""
    for _ in range(4):
        H, W = l.shape
        fatto = 0
        for k in np.unique(l):
            n, lb, st, _ = cv2.connectedComponentsWithStats((l == k).astype(np.uint8), connectivity=8)
            for i in np.where(st[:, 4] < tenui)[0]:
                if i == 0:
                    continue
                x, y, w, h, ar = st[i]
                q = (slice(max(0, y - 1), min(H, y + h + 1)), slice(max(0, x - 1), min(W, x + w + 1)))
                m = lb[q] == i
                b = cv2.dilate(m.astype(np.uint8), np.ones((3, 3))).astype(bool) & ~m
                v, c = np.unique(l[q][b], return_counts=True)
                d = np.sqrt(((C[v] - C[k]) ** 2).sum(-1))
                if ar >= minimo and (d * c).sum() / c.sum() > soglia:
                    continue
                if ar >= 3 and d.min() > salva:
                    continue
                l[q][m] = v[(c / (5. + d)).argmax()]
                fatto += 1
        if not fatto:
            break
    return l


def converti(im, passo=8.5, lam=16.):
    """il disegno (RGB, 16:9, di qualunque misura) -> la mappa 672x378, i numeri dei toni e i toni (RGB)"""
    lato = max(2, min(4, round(im.shape[1] / LARGO)))
    if im.shape[:2] != (ALTO * lato, LARGO * lato):
        im = cv2.resize(im, (LARGO * lato, ALTO * lato), interpolation=cv2.INTER_AREA)
    L, linea = prepara(im)
    L = L * PESO
    C = tavolozza(L, passo)
    G = L.reshape(ALTO, lato, LARGO, lato, 3).mean((1, 3))
    l = macchiette(potts(costo(L, C, lato, linea), lam, G), C)
    usati, l = np.unique(l, return_inverse=True)
    l = l.reshape(ALTO, LARGO)
    toni = rgb((C[usati] / PESO)[None])[0]
    return toni[l], l, toni


if __name__ == '__main__':
    im = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
    a, l, toni = converti(im, *[float(v) for v in sys.argv[3:5]])
    Image.fromarray(a).save(sys.argv[2])
    fin = [len(np.unique(l[y:y + 74, x:x + 40])) for y in range(0, 300, 37) for x in range(0, 630, 40)]
    print('toni', len(toni), 'in un riquadro grande come Lei', int(np.median(fin)), '(lei 22)')
