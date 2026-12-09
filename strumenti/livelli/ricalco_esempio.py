"""Il ricalco della parete dalla scena "perfetta" di Bru (il lago dell'albero).

Bru: "ricalca esattamente l'esempio". Dalla scena col laghetto e la cascata si ricava, una volta, la mappa
art/livelli/terreni/parete_esempio.png: 64 righe della rupe della scena (sotto l'erba del ripiano), tre pezzi in fila
(la rupe bassa a sinistra, la rupe a sinistra della cascata, quella a destra); per ogni pixel il numero del suo colore
in COLORI_PARETE (i 14 colori della rupe, dal piu' scuro al piu' chiaro: le k-medie della rupe, una volta). La scena
non ha una griglia netta: ogni pixel prende il colore piu' vicino, poi la moda 3x3 toglie i pixel sparsi. La stende
sulla parete lago_albero.dipingi_rupe, coi colori della nostra scena. (Le rive dell'esempio, il foglio di tessere, le
ridisegna a pixel netti acque._riva_nitida, con le sue misure e i suoi colori: acque.ESEMPIO_ACQUA.)

    python3 strumenti/livelli/ricalco_esempio.py SCENA.png
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
TERRENI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'terreni')

# la scena: i pezzi di rupe (x0, x1, prima riga) messi in fila, 64 righe
PEZZI_PARETE = [(120, 214, 254), (380, 690, 146), (810, 938, 140)]
# i colori della rupe (le k-medie, 14, dal piu' scuro): la roccia e l'erba (verde) che pende dal ripiano; l'ultimo
# verde e' il prato del ripiano
COLORI_PARETE = [(59, 53, 53), (72, 66, 66), (71, 84, 50), (84, 78, 76), (95, 89, 85), (90, 108, 61), (106, 101, 94),
                 (117, 112, 103), (105, 128, 67), (131, 126, 115), (120, 144, 76), (146, 142, 125), (135, 159, 83),
                 (163, 159, 142)]


def parete(fp):
    im = np.asarray(Image.open(fp).convert('RGB')).astype(float)
    band = np.concatenate([im[y0:y0 + 64, a:b] for a, b, y0 in PEZZI_PARETE], 1)
    C = np.array(COLORI_PARETE, float)
    K = len(C)
    lab = ((band[..., None, :] - C[None, None]) ** 2).sum(-1).argmin(-1)
    h, w = lab.shape
    P = np.pad(lab, 1, mode='edge')
    vic = np.stack([P[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)], -1)
    cnt = np.stack([(vic == k).sum(-1) for k in range(K)], -1)
    lab = np.where(cnt.max(-1) >= 4, cnt.argmax(-1), lab)
    out = lab.astype(np.uint8)
    Image.fromarray(out, 'L').save(os.path.join(TERRENI, 'parete_esempio.png'))
    print('parete_esempio.png', out.shape)


if __name__ == '__main__':
    parete(sys.argv[1])
