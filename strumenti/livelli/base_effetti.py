# Il vapore freddo ai piedi dei tubi criogenici della base (dicembre 2026). Bru: "secondo te possiamo applicare qualche
# effetto scenico alla base? ... Ma per la base ci vorrebbe altro", poi, dei quattro proposti: "Di effetti proviamo la
# crio nebbia ai piedi del tubo, quell'effetto sul pavimento la base non puo avere elementi difettosi se non in una
# particolare zona che faremo dopo" (niente luci che tremolano, niente difetti: solo questo).
#
#   /usr/bin/python3 -I strumenti/livelli/base_effetti.py      (dalle mappe e dai pezzi, 2 s)
#
# Per le zone coi tubi criogenici la maschera del vapore: il pavimento davanti ai tubi, sfumata (prende la forma della
# fila dei tubi e del pavimento, non un ovale): <zona>_vapore.png; e art/livelli/base_effetti.json (zona -> vapore: i
# veli morbidi della nebbiolina, freddi, bassi, che scivolano piano). La pagina li disegna sopra tutto, tenuti dalla
# maschera (modello.html, vapore). Rifallo dopo base_stanze.py e degenza.py.
import glob
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
TUBO = 'pezzi/base/capsula_crio.png'
# il vapore freddo: i veli morbidi della nebbiolina (come in notte.py), freddi, bassi, che scivolano piano
VAPORE = {'lato': 192, 'semi': [4242, 6161], 'ottave': [[3, 12, 0.55], [6, 24, 0.3], [12, 48, 0.15]],
          'quanto': [0.55, 0.32, 0.15], 'veli': [0.08, 0.13, 0.2], 'colore': [214, 236, 246], 'morbida': True,
          'vento': [[7.0, 1.2], [-5.0, 0.8]]}


def zone():
    out = []
    for f in sorted(glob.glob(os.path.join(ART, 'base_*.json'))):
        z = os.path.basename(f)[:-5]
        if os.path.exists(os.path.join(ART, z + '.png')) and os.path.exists(os.path.join(ART, z + '_passi.png')):
            out.append(z)
    return out


def vapore(z, m):
    """la maschera del vapore: il pavimento davanti ai tubi (dal piede in su di 26 righe, in giu' di 30), sfumata"""
    pezzi = json.load(open(os.path.join(ART, z + '_pezzi.json')))['pezzi']
    tubi = [q for q in pezzi if q[0] == TUBO]
    if not tubi:
        return None
    H, W = m.shape[:2]
    passi = np.asarray(Image.open(os.path.join(ART, z + '_passi.png')).convert('RGBA'))[..., 3] > 127
    M = np.zeros((H, W))
    w = Image.open(os.path.join(ART, TUBO)).width
    for f, x, y, px, py in tubi:
        x0 = x - px
        M[max(0, y - 26):min(H, y + 30), max(0, x0 - 16):min(W, x0 + w + 16)] = 1
    pav = gaussian_filter(passi.astype(float), 6)
    M = gaussian_filter(M, 14) * np.clip(pav * 1.6 + 0.25, 0, 1)
    M = np.clip(M / max(1e-6, M.max()), 0, 1)
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = np.round(M * 255).astype(np.uint8)
    im[..., :3] = 255
    Image.fromarray(im).save(os.path.join(ART, z + '_vapore.png'), optimize=True)
    return z + '_vapore.png'


def main():
    dati = {}
    for z in zone():
        m = np.asarray(Image.open(os.path.join(ART, z + '.png')).convert('RGB'))
        v = vapore(z, m)
        if v:
            dati[z] = {'vapore': dict(VAPORE, file=v)}
            print(z, 'vapore', v)
    with open(os.path.join(ART, 'base_effetti.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/base_effetti.py: non toccare a mano.', 'zone': dati}, f)


if __name__ == '__main__':
    main()
