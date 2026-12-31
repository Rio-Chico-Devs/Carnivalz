#!/usr/bin/env python3
"""Le candele della grande casa (dicembre 2026; Bru: "le fiamme delle candele sono blu in tutta la casa effetto spettro").

    /usr/bin/python3 -I strumenti/livelli/fiamme_spettro.py [cartella_prove]

Scrive pezzi/casa/fiamma_spettro.png (la fiammella blu in N fotogrammi, riga sopra 'grande', riga sotto 'piccola') e
fiamme_spettro.json (le misure). Dove stanno le candele: PEZZI (nei pezzi, coordinate del pezzo) e MAPPE (disegnate
nelle mappe dei corridoi); notte.py da qui fa la luce blu di ogni candelabro (fonti) e scrive le fiammelle nella notte
della stanza; la pagina (modello.html, spettri) le anima, col loro alone e un'anima che ogni tanto sale e svanisce."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
FILE = 'pezzi/casa/fiamma_spettro.png'

# ------------------------------------------------------------------------------------------- la fiammella
# quattro toni piatti e il cuore quasi bianco, mai contorno: la coda blu scuro si arriccia, si stacca e sale
TONI = {1: (24, 58, 170), 2: (40, 112, 240), 3: (104, 190, 255), 4: (186, 234, 255), 5: (242, 253, 255)}
N, MS = 16, 90
# hw: mezza larghezza riga per riga dal basso; coda: quante righe di un pixel sopra (da, a); A, p, da: quanto ondeggia
FORME = {
    'grande': {'W': 13, 'H': 24, 'hw': [1.45, 2.2, 2.55, 2.6, 2.45, 2.15, 1.8, 1.45, 1.15, 0.9, 0.7, 0.55],
               'coda': (2, 5), 'A': 0.05, 'p': 1.5, 'da': 1.5, 'onda': 13.0, 'cuore': (1.5, 4.6)},
    'piccola': {'W': 9, 'H': 16, 'hw': [1.2, 1.5, 1.55, 1.4, 1.15, 0.85, 0.6], 'coda': (1, 3), 'A': 0.07, 'p': 1.45,
                'da': 0.8, 'onda': 9.0, 'cuore': (0.8, 2.6)}}


def fotogramma(k, Q):
    """un fotogramma in numeri di TONI (0 vuoto)"""
    W, H, hw = Q['W'], Q['H'], Q['hw']
    a = np.zeros((H, W), int)
    c, t = W / 2.0, k / N
    n0, n1 = Q['coda']
    lung = len(hw) + n0 + (n1 - n0) * (0.5 + 0.5 * math.sin(2 * math.pi * (t + 0.05)))

    def asse(h):
        return c + Q['A'] * max(0, h - Q['da']) ** Q['p'] * math.sin(2 * math.pi * (t - h / Q['onda']))
    for h in range(H):
        if h >= lung:
            break
        w = hw[h] if h < len(hw) else 0.45
        if 1 < h < len(hw):
            w *= 1 + 0.07 * math.sin(2 * math.pi * (t * 2 - h / 9.0))
        s, y = asse(h), H - 1 - h
        for x in range(W):
            q = abs(x + 0.5 - s)
            if q <= w:
                a[y, x] = 2 if w - q < 0.85 else 3 if w - q < 1.65 else 4
        if not a[y].any():
            a[y, int(s)] = 2
        if Q['cuore'][0] <= h <= Q['cuore'][1]:
            a[y, int(s)] = 5
        if h > lung - 2.4:
            a[y][a[y] > 0] = 1
        elif h >= len(hw) - 3:
            a[y][a[y] > 2] = 3
    s = (k - 6) % N                                  # il ricciolo che si stacca e si spegne salendo
    if s < 9:
        h = int(round(len(hw) + n0 + 1 + s * 0.95))
        x, y = int(c + (asse(h) - c) * 0.9), H - 1 - h
        if 0 <= y < H and 0 <= x < W and a[y, x] == 0:
            a[y, x] = 2 if s < 3 else 1
            x2 = int(c + (asse(h - 1) - c) * 0.9)
            if s < 5 and y + 1 < H and a[y + 1, x2] == 0:
                a[y + 1, x2] = 1
    return a


def striscia():
    """(l'immagine RGBA, le misure): una riga per forma"""
    larga = max(Q['W'] for Q in FORME.values()) * N
    im = np.zeros((sum(Q['H'] for Q in FORME.values()), larga, 4), np.uint8)
    misure, y = {}, 0
    for nome, Q in FORME.items():
        for k in range(N):
            a = fotogramma(k, Q)
            q = im[y:y + Q['H'], k * Q['W']:(k + 1) * Q['W']]
            for v, c in TONI.items():
                q[a == v] = c + (255,)
        misure[nome] = [Q['W'], Q['H'], y]
        y += Q['H']
    return im, misure


# ------------------------------------------------------------------------------------------- dove sono le candele
# ogni candelabro: le cime delle candele [x, y] (la riga piu' alta della cera), la forma della fiammella, 'avanti' (la
# riga del pavimento sotto le fiamme, dal piede del pezzo), quanta luce fa ('forza') e fin dove ('raggio' a meta')
CASA = 'pezzi/casa/interni/'
PEZZI = {
    CASA + 'camino.png': [{'cime': [(18, 26), (25, 21), (33, 25)], 'k': 'piccola', 'avanti': 10, 'forza': 0.8, 'raggio': 60}],
    # in piedi per terra (la cabina dell'ascensore); nella cantina la luce la fa casa_cantina.py
    CASA + 'candelabro.png': [{'cime': [(3, 7), (11, 0), (20, 7)], 'k': 'grande', 'avanti': 2, 'forza': 0.9, 'raggio': 62}],
    CASA + 'lampadario_2.png': [{'cime': [(3, 26), (35, 26)], 'k': 'piccola', 'avanti': 0, 'forza': 1.0, 'raggio': 110}],
    CASA + 'lampadario_catena.png': [{'cime': [(11, 185), (36, 185), (3, 189), (42, 189), (12, 194), (34, 194)],
                                      'k': 'piccola', 'avanti': 0, 'forza': 0.8, 'raggio': 120}],
    # quello della sala della rampa (casa_rampa.py): la catena 160 righe piu' lunga
    CASA + 'parti/lampadario_lungo.png': [{'cime': [(11, 345), (36, 345), (3, 349), (42, 349), (12, 354), (34, 354)],
                                           'k': 'piccola', 'avanti': 0, 'forza': 0.8, 'raggio': 120}],
    CASA + 'tavolata.png': [{'cime': [(148 + a, 28 + b) for a, b in ((3, 6), (11, 0), (20, 7))], 'k': 'grande', 'avanti': -33,
                             'forza': 1.15, 'raggio': 52},
                            {'cime': [(308 + a, 28 + b) for a, b in ((3, 6), (11, 0), (20, 7))], 'k': 'grande', 'avanti': -33,
                             'forza': 1.15, 'raggio': 52},
                            {'cime': [(468 + a, 28 + b) for a, b in ((3, 7), (12, 0), (20, 6))], 'k': 'grande', 'avanti': -33,
                             'forza': 1.15, 'raggio': 52}],
    CASA + 'credenza.png': [{'cime': [(37, 6), (45, 0), (54, 7)], 'k': 'grande', 'avanti': 0, 'forza': 0.7, 'raggio': 56}],
    CASA + 'credenza_specchio.png': [{'cime': [(6, 7), (15, 0), (23, 6)], 'k': 'grande', 'avanti': 0, 'forza': 0.7,
                                      'raggio': 56}],
    # la scrivania della vecchia (casa_vecchia.py)
    CASA + 'scrittoio.png': [{'cime': [(73, 18), (81, 12), (90, 19)], 'k': 'grande', 'avanti': 0, 'forza': 0.9, 'raggio': 58}],
}
# le candele disegnate nelle mappe: qui 'terra' e' la riga del pavimento sotto le fiamme e 'piede' chi sta davanti
MAPPE = {
    'casa_corridoio': [{'cime': [(381, 117), (392, 112), (403, 118)], 'k': 'piccola', 'terra': 264, 'forza': 0.45, 'raggio': 50},
                       {'cime': [(564, 117), (574, 112), (586, 118)], 'k': 'piccola', 'terra': 264, 'forza': 0.45, 'raggio': 50}],
    'casa_porta': [{'cime': [(859, 112), (869, 107), (880, 113)], 'k': 'piccola', 'terra': 264, 'forza': 0.45, 'raggio': 50},
                   {'cime': [(226, 193), (234, 186), (240, 193)], 'k': 'piccola', 'terra': 258, 'piede': 256, 'forza': 0.7,
                    'raggio': 60}],
    'casa_angolo': [{'cime': [(597, 112), (607, 107), (618, 113)], 'k': 'piccola', 'terra': 258, 'forza': 0.45, 'raggio': 50},
                    {'cime': [(446, 148), (454, 141), (461, 148)], 'k': 'piccola', 'terra': 214, 'piede': 214, 'forza': 0.7,
                     'raggio': 60}],
    'casa_macerie': [{'cime': [(326, 296), (333, 296)], 'k': 'piccola', 'terra': 366, 'x': 352, 'forza': 0.7, 'raggio': 60},
                     {'cime': [(613, 296), (621, 296)], 'k': 'piccola', 'terra': 366, 'x': 596, 'forza': 0.7, 'raggio': 60}],
}


def fonti(zona, pezzi):
    """i candelabri accesi di una stanza: [{'cime' [[x, y, forma]], 'x', 'terra', 'alto' (la fiamma sopra il pavimento),
    'forza', 'raggio', 'piede'}]"""
    out = []
    for f, x, y, px, py in pezzi:
        for q in PEZZI.get(f, []):
            out.append(dict(q, cime=[(x - px + a, y - py + b) for a, b in q['cime']], terra=y + q['avanti'], piede=y))
    out += [dict(q) for q in MAPPE.get(zona, [])]
    for q in out:
        ys = [b for _, b in q['cime']]
        q.setdefault('x', int(round(np.mean([a for a, _ in q['cime']]))))
        q.setdefault('piede', q['terra'])
        q['alto'] = q['terra'] - (sum(ys) / len(ys) - (4 if q['k'] == 'grande' else 2))
        q['cime'] = [[int(a), int(b), q['k']] for a, b in q['cime']]
    return out


def main():
    im, misure = striscia()
    Image.fromarray(im).save(os.path.join(ART, FILE), optimize=True)
    with open(os.path.join(ART, 'fiamme_spettro.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/fiamme_spettro.py: non toccare a mano.', 'file': FILE, 'n': N, 'ms': MS,
                   'forme': misure}, f)
    print('fiamma', im.shape, misure)
    if len(sys.argv) > 1:
        o = Image.new('RGBA', (im.shape[1], im.shape[0]), (30, 24, 40, 255)); o.alpha_composite(Image.fromarray(im))
        o.convert('RGB').resize((im.shape[1] * 8, im.shape[0] * 8), Image.NEAREST).save(os.path.join(sys.argv[1], 'fiamma.png'))


if __name__ == '__main__':
    main()
