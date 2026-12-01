"""Il prato coi verdi degli alberi ricalcati dall'immagine 138 (Bru: "bene possiamo adattare l'erba agli alberi ora?").

I cinque colori del prato (prato.TINTE['A']: l'ombra piu' fonda, lo scuro, il medio, la base, la luce) sono quasi
tutta la mappa di ogni zona; i nuovi vengono dai verdi degli alberi (la loro tinta e intensita' a ogni luce, la tinta
girata un poco verso il verde come lo sfondo dell'immagine 138): un verde fresco, le ombre verde scuro invece del
blu-viola. Si cambiano nelle mappe delle zone col prato (anche dove l'ombra fonda dei contorni fusi dei sassi e delle
rovine si mescolava al prato), nei pezzi che hanno il contorno fuso nell'ombra del prato, nei gambi dei fiori in piedi
e in prato.TINTE['A'] (la pagina ne prende la rampa per l'erba ai passi e il vento). Le mappe non si rifanno.

  python3 strumenti/livelli/prato_alberi.py
"""
import glob
import os
import re

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
ORDINE = ('profondo', 'scuro', 'medio', 'base', 'luce')
VECCHIO = {'profondo': (53, 62, 78), 'scuro': (74, 109, 111), 'medio': (89, 160, 116), 'base': (161, 220, 110),
           'luce': (213, 252, 135)}
NUOVO = {'profondo': (30, 84, 53), 'scuro': (59, 121, 67), 'medio': (93, 155, 85), 'base': (133, 194, 100),
         'luce': (159, 228, 129)}
MAPPE = ('comparsa', 'guida', 'pasto', 'ruscello', 'albero', 'masso')


def ricolora_mappa(a):
    """i colori del prato al loro posto; i mescolati (l'ombra fonda dei contorni fusi su un colore del prato, a una
    certa trasparenza) mescolati allo stesso modo coi colori nuovi"""
    out = a.copy()
    V = np.array([VECCHIO[k] for k in ORDINE], float)
    N = np.array([NUOVO[k] for k in ORDINE], float)
    cols, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    nuovi = cols.astype(float).copy()
    for i, c in enumerate(cols.astype(float)):
        esatto = np.nonzero(np.all(V == c, 1))[0]
        if len(esatto):
            nuovi[i] = N[esatto[0]]
            continue
        # c ~ t * ombra + (1 - t) * X, con X un colore del prato
        best = None
        for j in range(len(V)):
            d = V[0] - V[j]
            if not d.any():
                continue
            t = float(np.clip(np.dot(c - V[j], d) / np.dot(d, d), 0, 1))
            err = np.abs(V[j] + t * d - c).max()
            if 0.05 < t < 0.95 and (best is None or err < best[0]):
                best = (err, j, t)
        if best and best[0] <= 3.0:
            _, j, t = best
            nuovi[i] = N[j] + t * (N[0] - N[j])
    return np.rint(nuovi[inv.reshape(-1)]).astype(np.uint8).reshape(a.shape)


def main():
    for z in MAPPE:
        f = os.path.join(LIV, z + '.png')
        a = np.asarray(Image.open(f).convert('RGB'))
        b = ricolora_mappa(a)
        Image.fromarray(b).save(f)
        print(z, 'pixel cambiati:', int(np.any(a != b, -1).sum()))
    # i pezzi col contorno fuso nell'ombra del prato (non quelli della caverna, che non sta sul prato)
    fusi = [f for f in glob.glob(os.path.join(LIV, 'pezzi', '**', '*.png'), recursive=True)
            if os.sep + 'caverna' + os.sep not in f]
    n = 0
    for f in fusi:
        a = np.asarray(Image.open(f).convert('RGBA')).copy()
        m = np.all(a[..., :3] == np.array(VECCHIO['profondo']), -1) & (a[..., 3] > 0)
        if m.any():
            a[m, :3] = NUOVO['profondo']
            Image.fromarray(a).save(f)
            n += 1
    print('pezzi col contorno fuso:', n)
    # i gambi e le foglie dei fiori in piedi
    f = os.path.join(LIV, 'terreni', 'fiori.png')
    a = np.asarray(Image.open(f).convert('RGBA')).copy()
    for k in ('scuro', 'medio'):
        a[np.all(a[..., :3] == np.array(VECCHIO[k]), -1) & (a[..., 3] > 0), :3] = NUOVO[k]
    Image.fromarray(a).save(f)
    # la rampa in prato.py
    p = os.path.join(QUI, 'prato.py')
    s = open(p, encoding='utf-8').read()
    for k in ORDINE:
        s, c = re.subn(r"('%s': )\(%d, %d, %d\)" % ((k,) + VECCHIO[k]), r"\g<1>(%d, %d, %d)" % NUOVO[k], s, count=1)
        print('prato.py', k, 'cambiato' if c else 'gia\' nuovo')
    open(p, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    main()
