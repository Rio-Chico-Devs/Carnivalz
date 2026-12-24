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
VAPORE = {'lato': 160, 'semi': [4242, 6161], 'ottave': [[3, 14, 0.5], [7, 28, 0.32], [14, 56, 0.18]],
          'quanto': [0.7, 0.45, 0.22], 'veli': [0.16, 0.27, 0.4], 'colore': [218, 242, 250], 'morbida': True,
          # i due veli scivolano via dai tubi, verso chi guarda e di lato: la nebbia esce dal fondo dei tubi e si perde
          'vento': [[6.0, 5.0], [-5.0, 3.5]],
          # e respira piano (piu' fitta, meno fitta), come se i tubi la buttassero fuori a ondate
          'respiro': [0.78, 1.0, 6.5]}
# ogni tubo butta fuori la nebbia dal suo fondo: un ventaglio che si allarga verso chi guarda e si perde (righe e
# colonne in px: quanto sale attorno al fondo, quanto scende prima di sparire a meta', quanto e' largo al fondo e quanto
# si allarga ogni riga)
VENTAGLIO = {'su': 26, 'giu': 72, 'largo': 50, 'allarga': 1.0}


def zone():
    out = []
    for f in sorted(glob.glob(os.path.join(ART, 'base_*.json'))):
        z = os.path.basename(f)[:-5]
        if os.path.exists(os.path.join(ART, z + '.png')) and os.path.exists(os.path.join(ART, z + '_passi.png')):
            out.append(z)
    return out


def vapore(z, m):
    """la maschera del vapore: da ogni tubo un ventaglio che parte dal suo fondo (sale un poco attorno al fondo, poi si
    allarga verso chi guarda e si perde), uniti senza somme dure; tenuta sul pavimento; tutto sfumato"""
    pezzi = json.load(open(os.path.join(ART, z + '_pezzi.json')))['pezzi']
    tubi = [q for q in pezzi if q[0] == TUBO]
    if not tubi:
        return None
    H, W = m.shape[:2]
    passi = np.asarray(Image.open(os.path.join(ART, z + '_passi.png')).convert('RGBA'))[..., 3] > 127
    w = Image.open(os.path.join(ART, TUBO)).width
    V = VENTAGLIO
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    vuoto = np.ones((H, W))
    liscio = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    for f, x, y, px, py in tubi:
        xc, yf = x - px + w / 2.0, float(y)
        dy = yy - yf
        sopra = liscio((dy + V['su']) / V['su'])                  # attorno al fondo: sale un poco
        sotto = np.where(dy > 0, np.exp(-np.maximum(dy, 0) / V['giu']), 1.0)
        largo = V['largo'] + V['allarga'] * np.maximum(dy, 0)
        lato = liscio(1 - np.abs(xx - xc) / largo)
        vuoto *= 1 - sopra * sotto * lato
    M = 1 - vuoto
    pav = gaussian_filter(passi.astype(float), 6)
    M = gaussian_filter(M * np.clip(pav * 1.6 + 0.35, 0, 1), 5)
    M = np.clip(M / max(1e-6, M.max()), 0, 1) ** 0.7          # piu' piena vicino ai tubi
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = np.round(M * 255).astype(np.uint8)
    im[..., :3] = 255
    Image.fromarray(im).save(os.path.join(ART, z + '_vapore.png'), optimize=True)
    a = np.round(M * 255).astype(int)
    print('  salto massimo fra pixel vicini della maschera:', int(max(np.abs(np.diff(a, axis=0)).max(), np.abs(np.diff(a, axis=1)).max())))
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
