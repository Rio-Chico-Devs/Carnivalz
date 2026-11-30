"""riduce un'immagine di pixel art ingrandita (fatta da un generatore, anche JPG) alla sua misura vera: il passo dei
quadretti dallo spettro dei salti di colore (per asse), poi rifinito col passo e l'inizio che ricostruiscono meglio
l'immagine; il colore di ogni quadretto e' la mediana dei pixel di mezzo; il fondo magenta diventa trasparente.
uso: riduci2.py immagine uscita.png [passo_min passo_max]   (min = max: quel passo, fisso)"""
import sys

import numpy as np
from PIL import Image


def magenta(a):
    return (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110)


def periodo(a, m, asse, pmin=4.0, pmax=30.0):
    if asse == 0:
        d = (np.abs(np.diff(a, axis=1)).sum(2) * (m[:, 1:] | m[:, :-1])).sum(0)
    else:
        d = (np.abs(np.diff(a, axis=0)).sum(2) * (m[1:] | m[:-1])).sum(1)
    d = d - d.mean()
    F = np.abs(np.fft.rfft(d))
    n = len(d)
    cand = [(F[k], n / k) for k in range(1, len(F)) if pmin <= n / k <= pmax]
    return max(cand)[1]


def errore(a, m, s, o, asse):
    n = a.shape[1] if asse == 0 else a.shape[0]
    idx = np.floor((np.arange(n) - o) / s)
    c = np.clip(np.rint(o + (idx + 0.5) * s).astype(int), 0, n - 1)
    r = a[:, c] if asse == 0 else a[c, :]
    return (np.abs(r - a).sum(2) * m).sum() / max(1, m.sum())


def rifinisci(a, m, p, asse, fisso=False):
    best = None
    for s in ([p] if fisso else np.arange(p - 0.6, p + 0.6, 0.02)):
        for o in np.arange(0, s, s / 12):
            e = errore(a, m, s, o, asse)
            if best is None or e < best[0]:
                best = (e, s, o)
    return best[1], best[2]


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    pmin, pmax = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (4.0, 30.0)
    a = np.asarray(Image.open(src).convert('RGB')).astype(float)
    fondo_m = magenta(a)
    m = ~fondo_m
    if pmin == pmax:          # il passo deciso da noi (per portare il pezzo alla misura che vogliamo)
        (sx, ox), (sy, oy) = rifinisci(a, m, pmin, 0, True), rifinisci(a, m, pmin, 1, True)
    else:
        (sx, ox), (sy, oy) = rifinisci(a, m, periodo(a, m, 0, pmin, pmax), 0), rifinisci(a, m, periodo(a, m, 1, pmin, pmax), 1)
    H, W = a.shape[:2]
    nx, ny = int((W - ox) / sx), int((H - oy) / sy)
    r = np.zeros((ny, nx, 3))
    fondo = np.zeros((ny, nx), bool)
    for j in range(ny):
        for i in range(nx):
            cx, cy = ox + (i + 0.5) * sx, oy + (j + 0.5) * sy
            x0, x1 = int(np.floor(cx - sx * 0.25)), int(np.ceil(cx + sx * 0.25))
            y0, y1 = int(np.floor(cy - sy * 0.25)), int(np.ceil(cy + sy * 0.25))
            blocco = a[max(0, y0):min(H, y1 + 1), max(0, x0):min(W, x1 + 1)].reshape(-1, 3)
            r[j, i] = np.median(blocco, axis=0)
            mb = fondo_m[max(0, y0):min(H, y1 + 1), max(0, x0):min(W, x1 + 1)]
            fondo[j, i] = mb.mean() > 0.5
    img = np.zeros((ny, nx, 4), np.uint8)
    img[..., :3] = np.clip(np.rint(r), 0, 255).astype(np.uint8)
    img[..., 3] = np.where(fondo, 0, 255)
    Image.fromarray(img, 'RGBA').save(out)
    ys, xs = np.nonzero(~fondo)
    print('%s: passo x %.2f (inizio %.1f), y %.2f (inizio %.1f); misura vera %dx%d; disegno %dx%d' % (
        src.split('/')[-1], sx, ox, sy, oy, nx, ny, xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))
