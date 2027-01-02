"""La grande casa: via il rumore dalle mappe (v239; Bru: "possiamo risolvere questi difetti?": i pixel soli e le decine di colori che
non si distinguono, rimasti dai disegni ricalcati).
  /usr/bin/python3 -I strumenti/livelli/pulizia.py ZONA [ZONA ...]
  - i colori quasi uguali diventano uno solo, il piu' usato dei due;
  - un pixel solo (o due) su una superficie liscia prende il tono che ha attorno; chi stacca davvero (una scintilla, una borchia,
    un punto di cucitura) resta, e dove il disegno e' fitto (balaustri, ragnatele, fregi) non si tocca niente;
  - i pezzi tagliati dalla mappa (quelli che coprono Lei) seguono la mappa.
Le finestre animate dal vento non si toccano. Dopo aver rifatto una stanza col suo programma va rilanciato per quella stanza;
rilanciarlo su una mappa gia' pulita non cambia quasi niente. Non serve altro dopo: luci, passi e uscite restano."""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
UGUALI, SOLO, COPPIA = 2.6, 18.0, 11.0                          # quanto vicini i colori da fondere; quanto deve staccare un pixel per restare
LISCIA, PIATTA = 5, 7.5                                         # una superficie e' liscia se almeno 5 vicini su 8 sono dello stesso tono, piu' o meno
VIA8 = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def lab(c):
    c = np.asarray(c, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / (0.9505, 1.0, 1.089)
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 1.5 * 500 * (f[..., 0] - f[..., 1]), 1.5 * 200 * (f[..., 1] - f[..., 2])], -1)      # il colore conta piu' della luce


def indici(M):
    k = (M[..., 0].astype(np.int64) << 16) | (M[..., 1].astype(np.int64) << 8) | M[..., 2]
    u, i, n = np.unique(k, return_inverse=True, return_counts=True)
    return i.reshape(k.shape), np.stack([u >> 16, (u >> 8) & 255, u & 255], 1).astype(np.uint8), n


def fondi(T, n, soglia):
    """a quale tono va ogni tono: dal piu' usato in giu', chi e' vicino a uno gia' tenuto diventa quello"""
    L = lab(T); tenuti = []; va = np.arange(len(T))
    for k in np.argsort(-n):
        if tenuti:
            d = np.sqrt(((L[tenuti] - L[k]) ** 2).sum(1)); j = int(d.argmin())
            if d[j] < soglia: va[k] = tenuti[j]; continue
        tenuti.append(k)
    return va, len(tenuti)


def intorno(I):
    H, W = I.shape; p = np.pad(I, 1, mode='edge')
    return np.stack([p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy, dx in VIA8])


def isole(I, quanti):
    """i gruppetti di al massimo 'quanti' pixel dello stesso tono (contano anche le diagonali)"""
    H, W = I.shape
    N = intorno(I) == I
    soli = ~N.any(0)
    if quanti == 1: return soli
    uno = N.sum(0) == 1; q = np.zeros_like(soli)                    # due pixel: ognuno ha solo l'altro
    for k, (dy, dx) in enumerate(VIA8):
        m = uno & N[k]; ys, xs = np.nonzero(m); y2, x2 = np.clip(ys + dy, 0, H - 1), np.clip(xs + dx, 0, W - 1)
        v = uno[y2, x2]; q[ys[v], xs[v]] = True
    return soli | q


def spazza(I, L, ferma, giri=3):
    """i pixel soli e le coppie poco diverse prendono il tono piu' comune attorno (a parita', il piu' simile)"""
    tot = 0
    for g in range(giri):
        N = intorno(I); cambiati = 0
        for quanti, soglia in ((1, SOLO), (2, COPPIA)):
            ys, xs = np.nonzero(isole(I, quanti) & ~ferma)
            if not len(ys): continue
            v = N[:, ys, xs]; io = I[ys, xs]; n = np.arange(len(ys))
            D = np.sqrt(((L[v][:, None] - L[v][None]) ** 2).sum(-1))         # fra i vicini: quanti sono dello stesso tono, piu' o meno
            simili = (D < PIATTA).sum(0) + 0.1 * (v[:, None] == v[None]).sum(0)
            k = simili.argmax(0); nuovo = v[k, n]; d = np.sqrt(((L[nuovo] - L[io]) ** 2).sum(-1))
            ok = (simili[k, n] >= LISCIA) & (d < soglia) & (nuovo != io)
            I = I.copy(); I[ys[ok], xs[ok]] = nuovo[ok]; cambiati += int(ok.sum())
        tot += cambiati
        if cambiati < 30: break
    return I, tot


def misura(M):
    I, T, n = indici(M)
    return 100.0 * isole(I, 1).mean(), len(T)


def pulisci(M, ferma=None):
    ferma = np.zeros(M.shape[:2], bool) if ferma is None else ferma
    I, T, n = indici(M); va, k = fondi(T, n, UGUALI)
    J = np.where(ferma, I, va[I]); J, tot = spazza(J, lab(T), ferma)
    return T[J], tot


def finestre_mosse(zona, forma):
    """il riquadro delle foglie animate"""
    m = np.zeros(forma, bool); f = os.path.join(ART, zona + '_vento.json')
    if os.path.exists(f):
        v = json.load(open(f)); w, h = Image.open(os.path.join(ART, v['file'])).size; h //= 2      # due quadri, uno sotto l'altro
        m[max(0, v['y'] - 8):v['y'] + h + 2, v['x'] - 8:v['x'] + w + 8] = True
    return m


def fai(zona):
    f = os.path.join(ART, zona + '.png'); im = Image.open(f); M = np.asarray(im.convert('RGB'))
    N, tot = pulisci(M, finestre_mosse(zona, M.shape[:2]))
    a, b = misura(M), misura(N); seguono = 0
    pezzi = json.load(open(os.path.join(ART, zona + '_pezzi.json'), encoding='utf-8'))
    for file, x, y, px, py in {tuple(p[:5]) for p in (pezzi['pezzi'] if isinstance(pezzi, dict) else pezzi)}:
        g = os.path.join(ART, file); P = np.asarray(Image.open(g).convert('RGBA')).copy(); h, w = P.shape[:2]; x0, y0 = x - px, y - py
        sx, sy = max(0, -x0), max(0, -y0); ex, ey = min(w, M.shape[1] - x0), min(h, M.shape[0] - y0)
        if ex <= sx or ey <= sy: continue
        q = P[sy:ey, sx:ex]; r = (slice(y0 + sy, y0 + ey), slice(x0 + sx, x0 + ex)); op = q[..., 3] > 0
        u = op & (q[..., :3] == M[r]).all(-1)
        if u.sum() > 0.5 * max(1, op.sum()) and (M[r][u] != N[r][u]).any():
            q[u, :3] = N[r][u]; Image.fromarray(P).save(g); seguono += 1
    if (N != M).any(): Image.fromarray(N).save(f)
    print('%-26s pixel soli %4.1f%% -> %4.1f%%  colori %3d -> %3d  toccati %6d  pezzi %d' % (zona, a[0], b[0], a[1], b[1], int((N != M).any(-1).sum()), seguono))


if __name__ == '__main__':
    for z in sys.argv[1:]: fai(z)
