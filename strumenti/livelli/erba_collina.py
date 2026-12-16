"""La nostra erba coi colori dell'erba della collina (Bru, dicembre 2026: "possiamo usare i colori dell'erba della
collina per la nostra erba?"). I cinque toni del prato (prato.TINTE['A']) diventano i toni dell'erba del disegno della
collina (le medie dei suoi gruppi di colore: piu' caldi, giallo-verdi); la trama resta uguale pixel per pixel.

Si cambiano: le mappe delle zone (e i *_fondo), l'atlante dell'apparizione, i pezzi col contorno fuso nell'ombra del
prato o l'erba ai piedi (non i cristalli della caverna, le ninfee sull'acqua e il cratere, ingresso di cratere_bru.py),
i fiori in piedi, il lago ricalcato, e i toni nel codice (prato.TINTE['A'], da cui la pagina prende la rampa; i
confronti di lago_albero.py; la chioma di piante.py). Nelle mappe del prato generato anche i mescolati dell'ombra fonda
su un tono (i contorni fusi), come in prato_alberi.py; nelle mappe ricalcate (pozze, pianura, salita) e nei pezzi solo
i cinque toni esatti. Si puo' rifare: i toni nuovi non sono tra i vecchi.

  /usr/bin/python3 strumenti/livelli/erba_collina.py [--prova]
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
ORDINE = ('profondo', 'scuro', 'medio', 'base', 'luce')
VECCHI = [(30, 84, 53), (59, 121, 67), (93, 155, 85), (133, 194, 100), (159, 228, 129)]
NUOVI = [(50, 90, 29), (76, 125, 45), (93, 146, 55), (127, 174, 69), (153, 196, 87)]
GENERATE = ('comparsa', 'guida', 'pasto', 'ruscello', 'albero', 'masso')     # il prato fatto da prato.py
FUORI = (os.sep + 'caverna' + os.sep, 'ninfee', os.path.join('pianure', 'cratere.png'))
CODICE = {'lago_albero.py': None, 'piante.py': None}                      # i toni scritti nel codice


def ricolora(a, mescolati=True):
    """RGB o RGBA: i cinque toni al loro posto; con mescolati, i colori tra l'ombra fonda e un tono (i contorni fusi a
    una certa trasparenza) mescolati allo stesso modo coi toni nuovi. Dipende solo dal colore del pixel."""
    rgb = a[..., :3]
    cols, inv = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
    V, N = np.array(VECCHI, float), np.array(NUOVI, float)
    nuovi = cols.astype(float).copy()
    for i, c in enumerate(cols.astype(float)):
        e = np.nonzero(np.all(V == c, 1))[0]
        if len(e):
            nuovi[i] = N[e[0]]
            continue
        if not mescolati:
            continue
        best = None
        for j in range(1, len(V)):
            d = V[0] - V[j]
            t = float(np.clip(np.dot(c - V[j], d) / np.dot(d, d), 0, 1))
            err = np.abs(V[j] + t * d - c).max()
            if 0.05 < t < 0.95 and (best is None or err < best[0]):
                best = (err, j, t)
        if best and best[0] <= 3.0:
            _, j, t = best
            nuovi[i] = N[j] + t * (N[0] - N[j])
    out = a.copy()
    out[..., :3] = np.rint(nuovi[inv.reshape(-1)]).astype(np.uint8).reshape(rgb.shape)
    return out


def file_da_cambiare():
    mappe = sorted(glob.glob(os.path.join(LIV, '*.png')) + glob.glob(os.path.join(LIV, '*.webp')))
    altri = sorted(glob.glob(os.path.join(LIV, 'pezzi', '**', '*.png'), recursive=True)
                   + [os.path.join(LIV, 'terreni', 'fiori.png'), os.path.join(LIV, 'terreni', 'lago_bru.png')])
    for f in mappe + altri:
        if any(x in f for x in FUORI):
            continue
        nome = os.path.basename(f).split('.')[0]
        zona = nome.split('_apparizione')[0]
        yield f, f in mappe and zona in GENERATE


def main(prova=False):
    V = np.array(VECCHI)
    for f, mescolati in file_da_cambiare():
        im = Image.open(f)
        a = np.asarray(im.convert('RGBA'))
        if not np.any(np.all(a[..., None, :3] == V, -1)):
            continue
        b = ricolora(a, mescolati)
        cambiati = int(np.any(a != b, -1).sum())
        print('%-46s %8d pixel%s' % (os.path.relpath(f, LIV), cambiati, ' (anche i mescolati)' if mescolati else ''))
        if prova or not cambiati:
            continue
        if f.endswith('.webp'):
            Image.fromarray(b[..., :3]).save(f, 'WEBP', lossless=True, quality=100, method=6)
            assert np.array_equal(np.asarray(Image.open(f).convert('RGB')), b[..., :3])
        elif im.mode == 'RGB':
            Image.fromarray(b[..., :3]).save(f)
        else:
            Image.fromarray(b).save(f)
    if prova:
        return
    # i toni nel codice
    p = os.path.join(QUI, 'prato.py')
    s = open(p, encoding='utf-8').read()
    for k, v, n in zip(ORDINE, VECCHI, NUOVI):
        s, c = re.subn(r"('%s': )\(%d, %d, %d\)" % ((k,) + v), r"\g<1>(%d, %d, %d)" % n, s, count=1)
        print('prato.py', k, 'cambiato' if c else "gia' nuovo")
    open(p, 'w', encoding='utf-8').write(s)
    for nome in CODICE:
        p = os.path.join(QUI, nome)
        s = open(p, encoding='utf-8').read()
        c = 0
        for v, n in zip(VECCHI, NUOVI):
            s, k = re.subn(r'\(%d, %d, %d\)' % v, '(%d, %d, %d)' % n, s)
            c += k
        open(p, 'w', encoding='utf-8').write(s)
        print(nome, c, 'toni cambiati')


if __name__ == '__main__':
    main('--prova' in sys.argv[1:])
