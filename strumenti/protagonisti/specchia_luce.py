"""un pezzo specchiato con la luce ancora da sinistra (v239: ribaltando i pixel si ribalta anche la luce, e il lato chiaro finiva
a destra). La forma, le foglie e le venature sono quelle ribaltate; le zone di chiaro e di scuro sono quelle del pezzo dritto.
  /usr/bin/python3 -I strumenti/protagonisti/specchia_luce.py DRITTO.png SPECCHIATO.png [mobile]
Serve scipy. Solo colori del pezzo."""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def lab(c):
    c = np.asarray(c, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / (0.9505, 1.0, 1.089)
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def media(v, m, s):
    """la media morbida di v dentro m"""
    p = ndi.gaussian_filter(m.astype(float), s)
    return ndi.gaussian_filter(np.where(m, v, 0.0), s) / np.maximum(p, 1e-6)


def toni_vicini(p, toni, colore=0.25):
    """a ogni colore (Lab) il tono del pezzo che gli somiglia di piu'"""
    T = lab(toni); d = np.empty((len(p), len(T)))
    for k, t in enumerate(T):
        d[:, k] = (p[:, 0] - t[0]) ** 2 + colore * ((p[:, 1] - t[1]) ** 2 + (p[:, 2] - t[2]) ** 2)
    return toni[d.argmin(1)]


def suoi_toni(a, m):
    t, n = np.unique(a[m][:, :3], axis=0, return_counts=True)
    return t[n > max(2, 0.002 * m.sum())]


def chioma(a, m, s=9.0):
    """le foglie: le zone di chiaro e di scuro della chioma dritta (toni caldi in luce, freddi in ombra) sotto le foglie ribaltate"""
    L = lab(a[..., :3]); oL = L[:, ::-1]; mo = m[:, ::-1]; v = oL.copy()
    i = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True)
    for k in range(3):
        zo = media(oL[..., k], mo, s); z = media(L[..., k], m, s); q = 1.0
        if k == 0:                                            # in luce le foglie staccano di piu' che in ombra
            c = np.sqrt(media((L[..., 0] - z) ** 2, m, s)); co = np.sqrt(media((oL[..., 0] - zo) ** 2, mo, s))
            q = np.clip(np.where(m, c, c[i[0], i[1]]) / np.maximum(co, 1), 0.75, 2.2)
        z = np.where(m, z, z[i[0], i[1]])
        v[..., k] = ndi.gaussian_filter(z, 2) + (oL[..., k] - zo) * q
    return mo, toni_vicini(v[mo], suoi_toni(a, m), 0.5)


def righe(m, buchi=10):
    """i tratti di riga pieni, saltando i buchi piccoli (rampicanti, traverse)"""
    for y in np.nonzero(m.any(1))[0]:
        x = np.nonzero(m[y])[0]; g = np.nonzero(np.diff(x) > buchi)[0]
        for a, b in zip(np.r_[x[0], x[g + 1]], np.r_[x[g], x[-1]]): yield y, a, b


def corpo(a, m, s=3.0, disteso=None):
    """il legno, la stoffa: in ogni riga la luce torna sul lato sinistro; disteso = (riga, lungo): sopra quella riga i tratti piu'
    lunghi di cosi' sono rami distesi, in luce dall'alto, e restano come sono"""
    oL = lab(a[:, ::-1, :3]); mo = m[:, ::-1]; v = oL.copy(); H, W = m.shape
    for k in range(3):
        zo = media(oL[..., k], mo, s); z = zo.copy(); f = np.zeros((H, W))
        for y, x0, x1 in righe(mo):
            q = 1.0 if disteso is None or y >= disteso[0] else float(np.clip((disteso[1] - (x1 - x0)) / 12.0, 0, 1))
            z[y, x0:x1 + 1] = zo[y, x0:x1 + 1][::-1]; f[y, x0:x1 + 1] = q
        p = ndi.gaussian_filter(mo.astype(float), (2.0, 0.6)); z = ndi.gaussian_filter(np.where(mo, z, 0), (2.0, 0.6)) / np.maximum(p, 1e-6)
        v[..., k] += (z - zo) * ndi.gaussian_filter(f, (3, 0))
    return mo, toni_vicini(v[mo], suoi_toni(a, m), 0.5)


def albero(a):
    """l'albero alto: la chioma, e il tronco storto"""
    op = a[..., 3] > 0; L = lab(a[..., :3]); o = a[:, ::-1].copy()
    verde = op & (L[..., 1] < -3); g, n = ndi.label(ndi.binary_closing(verde, np.ones((3, 3))) & op)
    c = np.zeros_like(op); c[:100] = verde[:100]
    for mo, t in (chioma(a, c), corpo(a, op & ~verde & (L[..., 1] < 32), 3.0, (192, 40))): o[mo, :3] = t
    return o


def mobile(a):
    """un mobile o una sedia: tutto il pezzo"""
    o = a[:, ::-1].copy(); mo, t = corpo(a, a[..., 3] > 0, 2.5); o[mo, :3] = t
    return o


def soli(a):
    """i pixel rimasti soli prendono il tono del vicino che gli somiglia di piu'"""
    L = lab(a[..., :3]); op = a[..., 3] > 0; H, W = op.shape; o = a.copy()
    N = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    D = np.full((8, H, W), 1e9)
    for k, (dy, dx) in enumerate(N):
        q = np.roll(L, (-dy, -dx), (0, 1)); w = np.roll(op, (-dy, -dx), (0, 1))
        D[k] = np.where(w & op, np.sqrt(((L - q) ** 2).sum(-1)), 1e9)
    k = D.argmin(0); solo = op & (D.min(0) > 1) & (D.min(0) < 60)
    for y, x in np.argwhere(solo):
        dy, dx = N[k[y, x]]
        if 0 <= y + dy < H and 0 <= x + dx < W: o[y, x, :3] = a[y + dy, x + dx, :3]
    return o


def fai(da, a, come=albero):
    o = soli(come(np.asarray(Image.open(da).convert('RGBA')))); Image.fromarray(o).save(a)
    return o


if __name__ == '__main__':
    fai(sys.argv[1], sys.argv[2], mobile if 'mobile' in sys.argv[3:] else albero)
