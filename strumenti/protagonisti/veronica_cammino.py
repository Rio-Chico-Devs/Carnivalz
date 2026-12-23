# Veronica che cammina nelle quattro direzioni (dicembre 2026). Bru, il foglio 71 (e la stessa corsa in GIF 72, 4x, a
# 50 ms): "implementiamo i frame per i movimenti nelle 4 direzioni di veronica perfavore". Il foglio e' gia' alla scala
# del gioco (la testa larga 28 px come nella sua posa ferma; e' piu' bassa di 2-5 px perche' corre a ginocchia
# piegate): 4 righe di 12 fotogrammi 48x80, di fronte, di spalle, verso destra, verso sinistra. Si tiene cosi' com'e'.
#
#   /usr/bin/python3 -I strumenti/protagonisti/veronica_cammino.py FOGLIO.png
#
# Scrive art/livelli/pezzi/personaggi/veronica_giu.png, _su, _destra, _sinistra e stampa il piede di ognuna (il mezzo
# delle suole, mediana sui fotogrammi; la riga piu' bassa) per costruisci.py (GIRO_VERONICA). Il foglio non e' nel
# repository: e' di Bru.
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
FW, FH, N = 48, 80, 12
RIGHE = ['giu', 'su', 'destra', 'sinistra']


def main():
    a = np.asarray(Image.open(sys.argv[1]).convert('RGBA'))
    assert a.shape == (FH * len(RIGHE), FW * N, 4), a.shape
    for r, nome in enumerate(RIGHE):
        s = a[r * FH:(r + 1) * FH].copy()
        s[..., 3] = np.where(s[..., 3] > 127, 255, 0)      # pixel pieni o vuoti
        s[s[..., 3] == 0] = 0
        Image.fromarray(s).save(os.path.join(OUT, 'veronica_%s.png' % nome))
        piedi = []
        for k in range(N):
            f = s[:, k * FW:(k + 1) * FW, 3] > 0
            ys, xs = np.nonzero(f)
            basso = ys.max()
            xb = np.nonzero(f[basso - 3:basso + 1].any(0))[0]
            piedi.append(((xb.min() + xb.max()) / 2, basso))
        px = int(round(np.median([p[0] for p in piedi])))
        py = int(max(p[1] for p in piedi))
        colori = len(np.unique(s[s[..., 3] > 0][:, :3], axis=0))
        print('veronica_%s' % nome, N, 'fotogrammi', FW, 'x', FH, 'colori', colori, 'piede', (px, py))


if __name__ == '__main__':
    main()
