# La camminata di lato di Yhvina (Bru, dicembre 2026: "implementiamo la camminata verso sinistra di yhvina"): il loro
# GIF e' la pixel art vera ingrandita (blocchi uniformi di k pixel): qui torna a 1:1, tale e quale, in un foglio di
# fotogrammi in fila. Il disegno la mostra rivolta a destra; verso sinistra la pagina la specchia.
# Bru ("ingrandiscila tu"): era piu' piccola dell'attesa (testa larga 28 px contro 32, alta 62 contro 71): ingrandita di
# 8/7 come si fa con la pixel art (RotSprite): tre volte Scale2x (8x, i bordi lisci coi soli colori del disegno), poi
# un pixel ogni 7 (dal quarto). Niente colori nuovi, niente sfocature; i fotogrammi sono 49x79.
#
#   /usr/bin/python3 -I strumenti/protagonisti/yhvina_lato.py GIF
#   /usr/bin/python3 -I strumenti/protagonisti/yhvina_lato.py --posa GIF
#
# Scrive art/livelli/pezzi/personaggi/yhvina_lato.png (n fotogrammi fw x fh, la durata del GIF). Con --posa (Bru:
# "implementiamo la posa di yhvina quando rimane ferma per un po come abbiamo fatto per la protagonista", il GIF 46: e'
# gia' alla misura dell'attesa, testa larga 32) il foglio tale e quale, a 1:1: yhvina_posa.png.
import os
import sys

import numpy as np
from PIL import Image, ImageSequence

QUI = os.path.dirname(os.path.abspath(__file__))
PERS = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
OUT = os.path.join(PERS, 'yhvina_lato.png')


def blocco(a):
    """il lato dei blocchi: il massimo comun divisore delle corse di colore uguale"""
    r = a.astype(int)
    d = np.abs(np.diff(r, axis=1)).sum(-1) > 0
    pos = np.nonzero(d.any(0))[0] + 1
    return int(np.gcd.reduce(np.concatenate([pos, [a.shape[1]]])))


def scale2x(a):
    """EPX/Scale2x su un'immagine di chiavi (un intero per colore, trasparente compreso)"""
    P = np.pad(a, 1, mode='edge')
    A, B, C, D = P[:-2, 1:-1], P[1:-1, 2:], P[1:-1, :-2], P[2:, 1:-1]       # sopra, destra, sinistra, sotto
    c = a.copy()
    e1 = np.where((C == A) & (C != D) & (A != B), A, c)
    e2 = np.where((A == B) & (A != C) & (B != D), B, c)
    e3 = np.where((D == C) & (D != B) & (C != A), C, c)
    e4 = np.where((B == D) & (B != A) & (D != C), D, c)
    h, w = a.shape
    out = np.empty((2 * h, 2 * w), a.dtype)
    out[0::2, 0::2], out[0::2, 1::2], out[1::2, 0::2], out[1::2, 1::2] = e1, e2, e3, e4
    return out


def ingrandisci_8_7(f):
    """un fotogramma RGBA ingrandito di 8/7: 8x con Scale2x tre volte, poi un pixel ogni 7 (dal quarto)"""
    k = (f[..., 0].astype(np.int64) << 24) | (f[..., 1].astype(np.int64) << 16) | (f[..., 2].astype(np.int64) << 8) \
        | f[..., 3].astype(np.int64)
    k[f[..., 3] == 0] = 0
    for _ in range(3):
        k = scale2x(k)
    k = k[3::7, 3::7]
    out = np.stack([(k >> 24) & 255, (k >> 16) & 255, (k >> 8) & 255, k & 255], -1).astype(np.uint8)
    return out


def main():
    posa = sys.argv[1] == '--posa'
    out_f = os.path.join(PERS, 'yhvina_posa.png') if posa else OUT
    g = Image.open(sys.argv[2] if posa else sys.argv[1])
    fr = [np.asarray(f.convert('RGBA')) for f in ImageSequence.Iterator(g)]
    k = blocco(fr[0])
    H, W = fr[0].shape[:2]
    assert H % k == 0 and W % k == 0, (H, W, k)
    out = []
    for f in fr:
        b = f.reshape(H // k, k, W // k, k, 4)
        assert (b == b[:, :1, :, :1]).all(), 'blocchi non uniformi'
        n = f[k // 2::k, k // 2::k].copy()
        n[n[..., 3] < 128] = 0
        n[n[..., 3] >= 128, 3] = 255
        out.append(n if posa else ingrandisci_8_7(n))
    Image.fromarray(np.concatenate(out, 1)).save(out_f)
    cols = np.unique(np.concatenate([o[o[..., 3] > 0][:, :3] for o in out]), axis=0)
    print('blocco', k, 'fotogrammi', len(out), out[0].shape[1], 'x', out[0].shape[0], 'colori', len(cols),
          'durata', g.info.get('duration'), '->', os.path.relpath(out_f))


if __name__ == '__main__':
    main()
