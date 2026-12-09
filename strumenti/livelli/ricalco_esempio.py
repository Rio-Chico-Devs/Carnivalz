"""Il ricalco degli esempi "perfetti" di Bru (le rive e la parete del lago dell'albero).

Bru: "ricalca esattamente l'esempio". Da due immagini (il foglio di tessere delle rive e la scena col laghetto e la
cascata) si ricavano, una volta, due mappe di ruoli che stanno in art/livelli/terreni:

- riva_esempio.png: le quattro tessere dritte delle rive (terra sopra, sotto, a sinistra, a destra), 46x38
  ciascuna, una sotto l'altra (N S W E). I pixel veri si leggono da sotto l'ingrandimento del foglio (una griglia di
  3.6 pixel, fase 1.61, 2.80: per ogni cella la mediana del suo mezzo); ogni pixel e' il numero del suo colore in
  COLORI_TESSERE (i 24 colori del foglio, ognuno col suo ruolo: l'erba e la sua frangia, i sassi, la terra, l'acqua
  aperta, le righe chiare, il filo, il ripiano, i sassi sommersi). Le disegna lungo le rive acque._riva_ricalco.
- parete_esempio.png: 64 righe della rupe della scena (sotto l'erba del ripiano), tre pezzi in fila (la rupe
  bassa a sinistra, la rupe a sinistra della cascata, quella a destra): per ogni pixel il numero del suo colore in
  COLORI_PARETE (i 14 colori della rupe, dal piu' scuro al piu' chiaro: le k-medie della rupe, una volta). La scena
  non ha una griglia netta: ogni pixel prende il colore piu' vicino, poi la moda 3x3 toglie i pixel sparsi. La stende
  sulla parete lago_albero.dipingi_rupe.

I colori sono sempre quelli della nostra scena (Bru: "liberta' sui colori per far blendare il tutto con la scena").

    python3 strumenti/livelli/ricalco_esempio.py SCENA.png TESSERE.png
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
TERRENI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'terreni')

# il foglio delle tessere: la griglia e i quattro riquadri (nei pixel veri)
GRIGLIA = (3.6, 1.61, 2.80)
TESSERE = {'N': (16, 7, 64, 47), 'S': (96, 7, 144, 47), 'W': (176, 7, 224, 47), 'E': (240, 7, 288, 47)}
# i colori delle tessere (k-medie) e il loro ruolo: 0 l'erba (il prato del posto), 1 un gradino piu' chiara, 2 uno
# piu' scura, 3 due; 4 5 6 il sasso (luce, corpo, ombra); 7 8 la terra (e la piu' buia); 9 l'acqua aperta, 10 un
# poco piu' chiara, 11 la riga chiara tenue, 12 la riga chiara, 13 il filo; 14 15 il ripiano (e il piu' buio); 16 17 18
# i sassi sommersi (ombra, corpo, luce)
COLORI_TESSERE = [((56, 56, 63), 8), ((69, 71, 72), 7), ((74, 94, 63), 3), ((85, 89, 85), 6), ((92, 117, 68), 2),
                  ((55, 106, 119), 15), ((105, 109, 97), 5), ((62, 120, 132), 15), ((109, 135, 71), 2),
                  ((78, 126, 132), 16), ((123, 149, 78), 0), ((72, 137, 150), 14), ((135, 158, 79), 0),
                  ((92, 140, 140), 17), ((132, 137, 114), 4), ((82, 154, 166), 9), ((67, 161, 177), 9),
                  ((100, 151, 156), 18), ((78, 166, 182), 10), ((161, 180, 107), 1), ((88, 176, 191), 11),
                  ((108, 169, 179), 11), ((104, 185, 199), 12), ((133, 196, 206), 13)]
# la scena: i pezzi di rupe (x0, x1, prima riga) messi in fila, 64 righe
PEZZI_PARETE = [(120, 214, 254), (380, 690, 146), (810, 938, 140)]
# i colori della rupe (le k-medie, 14, dal piu' scuro): la roccia e l'erba (verde) che pende dal ripiano; l'ultimo
# verde e' il prato del ripiano
COLORI_PARETE = [(59, 53, 53), (72, 66, 66), (71, 84, 50), (84, 78, 76), (95, 89, 85), (90, 108, 61), (106, 101, 94),
                 (117, 112, 103), (105, 128, 67), (131, 126, 115), (120, 144, 76), (146, 142, 125), (135, 159, 83),
                 (163, 159, 142)]


def _nativo(im, P, fx, fy):
    """per ogni cella della griglia il colore (mediana) del suo mezzo"""
    H, W = im.shape[:2]
    nx, ny = int((W - fx) // P), int((H - fy) // P)
    res = np.zeros((ny, nx, 3))
    for j in range(ny):
        y0 = fy + j * P
        ya, yb = int(round(y0 + P * 0.25)), int(round(y0 + P * 0.75))
        for i in range(nx):
            x0 = fx + i * P
            xa, xb = int(round(x0 + P * 0.25)), int(round(x0 + P * 0.75))
            res[j, i] = np.median(im[ya:max(yb, ya + 1), xa:max(xb, xa + 1)].reshape(-1, 3), 0)
    return res


def riva(fp):
    im = np.asarray(Image.open(fp).convert('RGB')).astype(float)
    nat = _nativo(im, *GRIGLIA)
    C = np.array([c for c, _ in COLORI_TESSERE], float)
    fogli = []
    for k in 'NSWE':
        x0, y0, x1, y1 = TESSERE[k]
        t = nat[y0:y1, x0:x1][1:-1, 1:-1]                 # via il pixel del bordo (lo sfondo a scacchi)
        lab = ((t[..., None, :] - C[None, None]) ** 2).sum(-1).argmin(-1)
        fogli.append(lab.astype(np.uint8))
    out = np.concatenate(fogli, 0)
    Image.fromarray(out, 'L').save(os.path.join(TERRENI, 'riva_esempio.png'))
    print('riva_esempio.png', out.shape)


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
    scena, tessere = sys.argv[1], sys.argv[2]
    riva(tessere)
    parete(scena)
