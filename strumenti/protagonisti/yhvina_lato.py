# La camminata di lato di Yhvina (Bru, dicembre 2026: "implementiamo la camminata verso sinistra di yhvina"): il loro
# GIF e' la pixel art vera ingrandita (blocchi uniformi di k pixel): qui torna a 1:1, tale e quale, in un foglio di
# fotogrammi in fila. Il disegno la mostra rivolta a destra; verso sinistra la pagina la specchia.
#
#   /usr/bin/python3 -I strumenti/protagonisti/yhvina_lato.py GIF
#
# Scrive art/livelli/pezzi/personaggi/yhvina_lato.png (n fotogrammi fw x fh, la durata del GIF).
import os
import sys

import numpy as np
from PIL import Image, ImageSequence

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi', 'yhvina_lato.png')


def blocco(a):
    """il lato dei blocchi: il massimo comun divisore delle corse di colore uguale"""
    r = a.astype(int)
    d = np.abs(np.diff(r, axis=1)).sum(-1) > 0
    pos = np.nonzero(d.any(0))[0] + 1
    return int(np.gcd.reduce(np.concatenate([pos, [a.shape[1]]])))


def main():
    g = Image.open(sys.argv[1])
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
        out.append(n)
    Image.fromarray(np.concatenate(out, 1)).save(OUT)
    cols = np.unique(np.concatenate([o[o[..., 3] > 0][:, :3] for o in out]), axis=0)
    print('blocco', k, 'fotogrammi', len(out), out[0].shape[1], 'x', out[0].shape[0], 'colori', len(cols),
          'durata', g.info.get('duration'), '->', os.path.relpath(OUT))


if __name__ == '__main__':
    main()
