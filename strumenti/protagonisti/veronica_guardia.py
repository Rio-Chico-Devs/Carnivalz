# Veronica in guardia (dicembre 2026). Bru, la loro striscia 56 (e la stessa in GIF 57, 8x): "ecco le altre animazioni
# da implementare per i personaggi quando restano troppo tempo fermi". La striscia e' gia' alla scala del gioco (16
# fotogrammi 48x76, alta come la sua posa ferma, 24 colori): si tiene cosi' com'e', il pezzo del gioco.
#
#   /usr/bin/python3 -I strumenti/protagonisti/veronica_guardia.py STRISCIA.png
#
# Scrive art/livelli/pezzi/personaggi/veronica_guardia.png e stampa il piede (il mezzo dei piedi, la riga piu' bassa)
# da mettere in costruisci.py (GUARDIA_VERONICA). La striscia non e' nel repository: e' di Bru.
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi', 'veronica_guardia.png')
FW, FH, N = 48, 76, 16


def main():
    a = np.asarray(Image.open(sys.argv[1]).convert('RGBA'))
    assert a.shape == (FH, FW * N, 4), a.shape
    a = a.copy()
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)         # pixel pieni o vuoti
    a[a[..., 3] == 0] = 0
    Image.fromarray(a).save(OUT)
    piedi = []
    for k in range(N):
        f = a[:, k * FW:(k + 1) * FW, 3] > 0
        ys, xs = np.nonzero(f)
        basso = ys.max()
        xb = np.nonzero(f[basso - 3:basso + 1].any(0))[0]   # le suole: le ultime quattro righe
        piedi.append(((xb.min() + xb.max()) / 2, basso))
    px = int(round(np.median([p[0] for p in piedi])))
    py = int(max(p[1] for p in piedi))
    colori = len(np.unique(a[a[..., 3] > 0][:, :3], axis=0))
    print('veronica_guardia', N, 'fotogrammi', FW, 'x', FH, 'colori', colori, 'piede', (px, py))


if __name__ == '__main__':
    main()
