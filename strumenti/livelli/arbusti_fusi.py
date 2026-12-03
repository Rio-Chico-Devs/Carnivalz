"""Gli arbusti ricalcati dall'immagine 138 fusi con la scena (Bru: "bisogna migliorare il blending degli arbusti con la
scena"). Prima avevano un contorno quasi nero tutt'intorno e la base dritta: sembravano adesivi sul prato.
  - il contorno verso la luce (in alto e a sinistra, docs/ambienti.md) prende il verde della foglia che ha dentro, un
    gradino piu' scuro: il bordo e' la foglia, non una linea (come le chiome degli alberi ricalcati);
  - il contorno all'ombra (in basso e a destra) diventa l'ombra del prato mezza trasparente, come i sassi
    (ruscello_radenna.fondi): sul prato e' prato scuro;
  - la base piantata nell'erba: a tratti di 2-5 colonne l'erba copre 0, 1 o 2 righe del fondo (niente riga dritta);
  - pochi fili d'erba davanti alla base: a sinistra con la punta chiara (al sole), a destra scuri (all'ombra del
    cespuglio).
Le linee di dentro (le foglie di Bru) restano. Gli originali sono quelli del commit e0ecc27: si rifa' sempre da li'.
Il piede non cambia (le zone restano come sono). Il contatto e l'ombra a terra li fa ombre_cose.py.

  python3 strumenti/livelli/arbusti_fusi.py
"""
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr      # noqa: E402
import sassi as _sassi             # noqa: E402

REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
PIANTE = os.path.join(rr.LIV, 'pezzi', 'piante138')
ORIGINALI_DA = 'e0ecc27'
N = 9
SCURISCI = 0.78            # il contorno verso la luce: il verde di dentro, scurito cosi' (e preso fra i verdi del pezzo)
ERBA = {k: np.asarray(v, float) for k, v in _sassi.ERBA.items()}
# i fili d'erba davanti alla base: (dx, dy) dal piede del filo in su
FILI = [[(0, 0), (0, -1)], [(0, 0), (0, -1), (0, -2)], [(0, 0), (1, -1)], [(0, 0), (0, -1), (-1, -2)], [(0, 0)]]


def originale(k):
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/pezzi/piante138/cespuglio_138_%d.png'
                        % (ORIGINALI_DA, k)], capture_output=True, check=True)
    return np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGBA')).astype(float)


def _lum(c):
    return c[..., 0] * 0.3 + c[..., 1] * 0.55 + c[..., 2] * 0.15


def contorno(a):
    """il contorno: verso la luce la foglia un gradino piu' scura, all'ombra l'ombra del prato mezza trasparente"""
    op = a[..., 3] >= 255
    tav = np.unique(a[op][:, :3], axis=0)
    H, W = op.shape
    p = np.pad(op, 1)
    anello = op & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])
    out = a.copy()
    for y, x in zip(*np.nonzero(anello)):
        nx = ny = 0                                   # da che parte e' il fuori
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if (dy or dx) and not (0 <= yy < H and 0 <= xx < W and op[yy, xx]):
                    nx += dx
                    ny += dy
        yi, xi = y - int(np.sign(ny)), x - int(np.sign(nx))     # la foglia subito dentro
        if not (0 <= yi < H and 0 <= xi < W and op[yi, xi]) or (nx == 0 and ny == 0):
            yi, xi = y, x
        dentro = a[yi, xi, :3]
        if nx + ny < 0 and _lum(dentro) >= 50:
            out[y, x, :3] = tav[np.argmin(((tav - dentro * SCURISCI) ** 2).sum(1))]
        elif _lum(a[y, x, :3]) < 70:
            out[y, x, :3] = rr.SCURO
            out[y, x, 3] = 255 * rr.ALFA_CONTORNO
    return out


def base(a, seme):
    """la base piantata nell'erba: a tratti di 2-5 colonne l'erba copre 0, 1 o 2 righe del fondo"""
    H, W = a.shape[:2]
    rng = np.random.default_rng(seme * 7 + 3)
    x = 0
    while x < W:
        n = int(rng.integers(2, 6))
        d = int(rng.choice([0, 1, 1, 2], p=[0.35, 0.3, 0.15, 0.2]))
        for xx in range(x, min(W, x + n)):
            ys = np.nonzero(a[:, xx, 3] > 0)[0]
            if len(ys) == 0:
                continue
            dd = d + (1 if d and rng.random() < 0.3 else 0)
            a[max(0, ys.max() - dd + 1):ys.max() + 1, xx, 3] = 0
        x += n
    return a


def fili(a, seme):
    """pochi fili d'erba davanti alla base: a sinistra con la punta chiara (al sole), a destra scuri (all'ombra)"""
    H, W = a.shape[:2]
    S = a[..., 3] > 0
    rng = np.random.default_rng(seme * 13 + 5)
    fondo = np.array([np.nonzero(S[:, x])[0].max() if S[:, x].any() else -1 for x in range(W)])
    xs = np.nonzero(fondo >= 0)[0]
    x = xs.min() + int(rng.integers(1, 4))
    while x <= xs.max():
        if rng.random() < 0.55 and fondo[x] >= 0:
            filo = FILI[int(rng.integers(len(FILI)))]
            sole = x < xs.min() + 0.45 * (xs.max() - xs.min())
            for j, (dx, dy) in enumerate(filo):
                xx, y = x + dx, fondo[x] + dy
                if not (0 <= xx < W) or y < 0 or not S[y, xx]:
                    break
                if j == len(filo) - 1 and len(filo) > 1:
                    col = ERBA['base'] if sole else ERBA['medio']
                else:
                    col = ERBA['medio'] if sole else ERBA['scuro']
                a[y, xx, :3] = col
                a[y, xx, 3] = 255
        x += int(rng.integers(3, 8))
    return a


def fondi(a, seme):
    return fili(base(contorno(a), seme), seme)


if __name__ == '__main__':
    for k in range(N):
        a = fondi(originale(k), k + 1)
        Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), 'RGBA').save(
            os.path.join(PIANTE, 'cespuglio_138_%d.png' % k))
        print('cespuglio_138_%d' % k, a.shape[1], 'x', a.shape[0])
