# i pezzi ricalcati sulla tavolozza vera: k-medie (molti centri, poi uniti quelli quasi uguali in OKLab), ogni pixel
# al centro piu' vicino, i pixel soli di poco diversi dai vicini tolti (sono la sfocatura dell'immagine)
#   python3 -I pulisci.py cartella_ricalco cartella_uscita k
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

cart, out, K = sys.argv[1], sys.argv[2], int(sys.argv[3])
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def oklab(rgb):
    c = np.asarray(rgb, float) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(lin @ _M1.T) @ _M2.T


file = sorted(glob.glob(cart + '/pezzo_*_vero.png'), key=lambda f: int(f.split('_')[-2]))
imgs = [np.asarray(Image.open(f).convert('RGBA')) for f in file]
X = np.concatenate([a[a[..., 3] > 0][:, :3] for a in imgs]).astype(float)
Xl = oklab(X)
rng = np.random.default_rng(3)


def kmedie(Z, k):
    k = min(k, len(Z))
    C = [Z[rng.integers(len(Z))]]
    for _ in range(k - 1):
        d = np.min(((Z[:, None] - np.array(C)[None]) ** 2).sum(-1), 1)
        if d.sum() <= 0:
            break
        C.append(Z[rng.choice(len(Z), p=d / d.sum())])
    C = np.array(C)
    for it in range(80):
        lab = ((Z[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        nuovo = np.array([Z[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(len(C))])
        if np.abs(nuovo - C).max() < 1e-4:
            break
        C = nuovo
    while True:                      # i centri quasi uguali si uniscono, quelli con pochissimi pixel spariscono
        lab = ((Z[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        n = np.bincount(lab, minlength=len(C))
        d = np.sqrt(((C[:, None] - C[None]) ** 2).sum(-1)) + np.eye(len(C)) * 9
        i, j = np.unravel_index(d.argmin(), d.shape)
        piccolo = n.argmin()
        if len(C) > 1 and d[i, j] < 0.02:
            C[i] = (C[i] * n[i] + C[j] * n[j]) / max(1, n[i] + n[j])
            C = np.delete(C, j, 0)
        elif len(C) > 1 and n[piccolo] < 6:
            C = np.delete(C, piccolo, 0)
        else:
            return C


# i gruppi di tinta, ognuno con le sue k-medie (i fiori rossi e il giallo sono pochi pixel: con tutti insieme sparivano)
cr = np.hypot(Xl[:, 1], Xl[:, 2])
hh = np.degrees(np.arctan2(Xl[:, 2], Xl[:, 1])) % 360
rossi = (cr > 0.09) & ((hh < 45) | (hh > 330))
gialli = (cr > 0.08) & (hh >= 75) & (hh < 120) & ~rossi
resto = ~rossi & ~gialli
C = np.concatenate([kmedie(Xl[resto], K), kmedie(Xl[rossi], 5) if rossi.any() else np.zeros((0, 3)),
                    kmedie(Xl[gialli], 3) if gialli.any() else np.zeros((0, 3))])
lab = ((Xl[:, None] - C[None]) ** 2).sum(-1).argmin(1)
# il colore rgb di ogni centro: la media dei suoi pixel
P = np.array([X[lab == j].mean(0) for j in range(len(C))])
ordine = np.argsort(C[:, 0])
P, C = P[ordine], C[ordine]
print('tavolozza vera:', len(P), 'colori')
for j in range(len(P)):
    L, a, b = C[j]
    print('  %2d  %3d %3d %3d   L %.3f  C %.3f  h %5.1f' % (j, *np.round(P[j]).astype(int), L, np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360))
os.makedirs(out, exist_ok=True)
json.dump(dict(rgb=np.round(P).astype(int).tolist(), oklab=C.tolist()), open(out + '/tavolozza.json', 'w'))
for f, a in zip(file, imgs):
    h, w = a.shape[:2]
    op = a[..., 3] > 0
    idx = np.full((h, w), -1)
    idx[op] = ((oklab(a[op][:, :3].astype(float))[:, None] - C[None]) ** 2).sum(-1).argmin(1)
    # i pixel soli: se il colore dei vicini e' vicino al suo (sfocatura), prendono quello dei vicini
    for _ in range(2):
        p = np.pad(idx, 1, constant_values=-1)
        vic = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
        solo = (idx >= 0) & ~np.any(vic == idx[None], 0)
        for y, x in zip(*np.nonzero(solo)):
            v = [int(t) for t in vic[:, y, x] if t >= 0]
            if not v:
                continue
            m = max(set(v), key=v.count)
            if np.abs(C[m] - C[idx[y, x]]).sum() < 0.09:
                idx[y, x] = m
    # la frangia: le celle del bordo del colore del prato (la sfocatura fra il contorno scuro e il prato) vanno via
    for _ in range(2):
        p = np.pad(idx >= 0, 1)
        bordo = (idx >= 0) & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        simile = np.zeros_like(bordo)
        simile[bordo] = np.abs(a[bordo][:, :3].astype(float) - np.array([94, 150, 72])).sum(-1) < 55
        idx[simile] = -1
    op = idx >= 0
    np.save(out + '/' + os.path.basename(f).replace('_vero.png', '_indici.npy'), idx)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[op, :3] = np.round(P[idx[op]]).astype(np.uint8)
    rgba[..., 3] = op * 255
    Image.fromarray(rgba).save(out + '/' + os.path.basename(f).replace('_vero', '_pulito'))
