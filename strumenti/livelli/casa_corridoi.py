# La grande casa: i corridoi a sinistra dell'atrio (dicembre 2026, Bru, disegni 67-70, non nel repository: "togli le
# scale per adesso, se vai verso sinistra trovi il corridoio che ti mando poi sempre piu verso sinistra la porta e
# infine l'angolo che poi porta alle macerie").
#
#   /usr/bin/python3 -I strumenti/livelli/casa_corridoi.py CORRIDOIO PORTA ANGOLO MACERIE [cartella_anteprime]
#
# I disegni sono a 1,39 volte la scala di Lei (l'orologio alto 137 px contro i 97 del nostro pendolo, la boiserie 100
# contro 72, le piastrelle 57 contro 41): ognuno a 0,72 (968x544, BOX, come la stanza della protagonista), poi i
# quattro uno sopra l'altro ricalcati insieme (base.ricalca, una tavolozza sola), poi ognuno la sua mappa. Sono gia' di
# notte (il marmo blu, le finestre accese): niente strato di notte sopra. Dove si cammina: poligoni sulle coordinate
# del disegno (scalate); i mobili stanno contro il muro, Lei sempre davanti, quindi niente pezzi.
# Da destra a sinistra: l'atrio (aperto a sinistra), casa_corridoio, casa_porta (la porta in fondo chiusa, per ora),
# casa_angolo (il corridoio gira in su), casa_macerie (il soffitto crollato chiude il corridoio).
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                 # noqa: E402

ART = bs.ART
SCALA = 0.72
DW, DH = 1344, 756
W, H = round(DW * SCALA), round(DH * SCALA)
STACCO = 24                       # fra un disegno e l'altro sulla tela del ricalco (i bordi ripetuti)
NOTA = 'Scritto da strumenti/livelli/casa_corridoi.py: non toccare a mano.'

# per ogni zona: il disegno (l'ordine degli argomenti), dove si cammina (poligoni nel disegno), dove no (rettangoli nel
# disegno: i mobili che sporgono, l'orologio e il tavolino contro i muri dei lati), la partenza e il verso
SCENE = {
    'casa_corridoio': {'disegno': 0, 'nome': 'Il corridoio della grande casa',
                       'pavimento': [[(0, 366), (1344, 366), (1344, 756), (0, 756)]], 'via': [],
                       'partenza': (672, 560), 'verso': (-1, 0)},
    'casa_porta': {'disegno': 1, 'nome': 'La porta del corridoio',
                   'pavimento': [[(0, 366), (1344, 366), (1344, 756), (0, 756)],
                                 [(560, 348), (785, 348), (785, 370), (560, 370)]], 'via': [],
                   'partenza': (672, 560), 'verso': (-1, 0)},
    'casa_angolo': {'disegno': 2, 'nome': "L'angolo del corridoio",
                    'pavimento': [[(324, 0), (650, 0), (650, 366), (1344, 366), (1344, 612), (324, 612)]],
                    'via': [(596, 180, 662, 310)],
                    'partenza': (900, 500), 'verso': (-1, 0)},
    'casa_macerie': {'disegno': 3, 'nome': 'Le macerie',
                     'pavimento': [[(494, 392), (824, 392), (824, 756), (494, 756)],
                                   [(600, 338), (734, 338), (734, 396), (600, 396)]],
                     'via': [(470, 440, 542, 594)],
                     'partenza': (660, 640), 'verso': (0, -1)},
}


def _s(v):
    return int(round(v * SCALA))


def ricalca(files):
    """i quattro disegni a 0,72, uno sopra l'altro (fra loro STACCO righe dei bordi ripetuti), ricalcati insieme"""
    parti = []
    for f in files:
        D = np.asarray(Image.open(f).convert('RGB'))
        assert D.shape[:2] == (DH, DW), (f, D.shape)
        parti.append(np.asarray(Image.fromarray(D).resize((W, H), Image.BOX)))
    righe = []
    for i, p in enumerate(parti):
        righe.append(p)
        if i < len(parti) - 1:
            righe.append(np.repeat(p[-1:], STACCO // 2, 0))
            righe.append(np.repeat(parti[i + 1][:1], STACCO - STACCO // 2, 0))
    tela = np.concatenate(righe, 0)
    bs.W, bs.H = W, tela.shape[0]
    R, n = bs.ricalca(tela, 'casa_corridoi')
    print('ricalco: colori', n, 'tela', tela.shape)
    return [R[i * (H + STACCO):i * (H + STACCO) + H] for i in range(len(parti))], parti


def passi(sc):
    ok = np.zeros((H, W), np.uint8)
    for pol in sc['pavimento']:
        cv2.fillPoly(ok, [np.array([(_s(x), _s(y)) for x, y in pol], np.int32)], 1)
    for x0, y0, x1, y1 in sc['via']:
        ok[_s(y0):_s(y1), _s(x0):_s(x1)] = 0
    return ok.astype(bool)


def scrivi(nome, sc, mappa, prove=None):
    Image.fromarray(mappa).save(os.path.join(ART, nome + '.png'))
    ok = passi(sc)
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': []}, f)
    px, py = sc['partenza']
    meta = {'_nota': NOTA + " Dal disegno di Bru a 0,72.", 'nome': sc['nome'], 'mappa': nome + '.png', 'scala': 1,
            'pixel': 1, 'ingrandimento': 2, 'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png',
            'prato': nome + '_prato.png', 'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H],
            'partenza': [_s(px), _s(py)], 'verso': list(sc['verso']), 'nuvole': False, 'grotta': True,
            'stanze': [{'nome': sc['nome'], 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    colori = len(np.unique(mappa.reshape(-1, 3), axis=0))
    assert colori <= 254, (nome, colori)      # l'editor tiene 254 colori per scena
    print(nome, (W, H), 'colori', colori, 'passi', int(ok.sum()))
    if prove:
        v = mappa.copy()
        v[~ok] = (v[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, nome + '_passi.png'))


def main():
    files = sys.argv[1:5]
    prove = sys.argv[5] if len(sys.argv) > 5 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    mappe, prima = ricalca(files)
    for nome, sc in SCENE.items():
        scrivi(nome, sc, mappe[sc['disegno']], prove)
        if prove:
            Image.fromarray(prima[sc['disegno']]).save(os.path.join(prove, nome + '_box.png'))


if __name__ == '__main__':
    main()
