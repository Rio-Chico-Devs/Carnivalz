"""La valle dopo la grotta della pozza della tartaruga, ricalcata dal disegno di Bru (dicembre 2026: "riesci a creare la
parte dopo l'uscita dal buco nella palude?", "ecco qua").

  palude_tartaruga -> (il buco in fondo alla pozza) valle: il sentiero di terra sale dal fondo fra i prati verso le
  montagne; ai lati i terrazzi di pietra coi nostri alberi, in basso le siepi.

Il ricalco e' quello della salita e della cima (collina.py): il disegno ridotto per aree a 1280x720 (come la palude,
1344x756 -> 1280x720), il prato sui cinque toni del nostro, il resto in una tavolozza dal disegno; le nostre piante
(piante138) sui tronchi e sui cespugli del disegno (non sono i nostri pezzi pari pari: posati a occhio, poi il
confronto in una finestra di 24 pixel), e sotto il disegno della pianta prende il terreno attorno.

  /usr/bin/python3 -I strumenti/livelli/valle.py DISEGNO.jpg [anteprime/]

Scrive art/livelli/valle.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json. Il disegno non va nel repo.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import collina                   # noqa: E402
import pozze as pz               # noqa: E402

W, H = 1280, 720
LUM = pz.LUM

collina.SCENE['valle'] = {
    'script': 'valle.py',
    'misura': (W, H),
    # l'angolo in alto a sinistra del nostro pezzo (1 se specchiato): gli alberi sui terrazzi e quello a sinistra, i
    # cespugli ai piedi delle pareti e accanto ai sassi
    'piante': [('albero_alto_138', 0, -64, 0), ('albero_alto_138', 230, -96, 1),
               ('albero_alto_138', -42, 149, 0), ('albero_alto_138', 850, -57, 0), ('albero_alto_138', 1078, -41, 0),
               ('cespuglio_138_8', 5, 104, 0), ('cespuglio_138_8', 374, 196, 0), ('cespuglio_138_4', 203, 253, 0),
               ('cespuglio_138_8', 790, 94, 0), ('cespuglio_138_8', 914, 258, 0), ('cespuglio_138_6', 1052, 270, 0),
               ('cespuglio_138_3', 1026, 440, 0)],
    # l'albero accanto al sentiero in cima a sinistra (Bru: "rimuovi quell'albero vicino alla strada verso il boss
    # siccome e' sovrapposto alla collinetta"): via, senza pezzo, e sotto il terreno attorno
    'via': [('albero_alto_138', 342, -71, 1)],
    'sentiero': [],
    # le siepi scure in basso (davanti, non ci si passa: il sentiero fra le due e' l'entrata dal buco della palude)
    'pareti': [[(0, 452), (30, 470), (62, 505), (66, 545), (52, 588), (100, 595), (150, 594), (250, 604), (300, 632),
                (350, 630), (400, 664), (450, 670), (500, 680), (548, 698), (560, 720), (0, 720)],
               [(735, 720), (765, 682), (840, 665), (890, 645), (940, 640), (990, 635), (1040, 615), (1065, 592),
                (1115, 580), (1165, 575), (1215, 545), (1232, 510), (1265, 475), (1280, 465), (1280, 720)],
               # i terrazzi coi nostri alberi: alti sulle pareti di pietra, non ci si sale (come ai lati della cima)
               [(0, 76), (482, 76), (482, 110), (470, 150), (458, 175), (455, 195), (425, 200), (380, 215),
                (340, 230), (300, 250), (270, 265), (210, 290), (145, 298), (60, 300), (0, 300)],
               [(895, 76), (1280, 76), (1280, 330), (1250, 300), (1200, 290), (1140, 280), (1065, 272), (1020, 270),
                (960, 262), (920, 255), (880, 245), (848, 230), (842, 200), (852, 170), (878, 155), (892, 130),
                (898, 100)]],
    'apri': [],
    'anello': 6,
    'sfondo': [],
    # in fondo le montagne nella foschia: sopra la linea niente ombre delle nuvole (come il panorama della cima)
    'panorama': [(0, 0), (585, 0), (600, 25), (620, 48), (640, 58), (680, 60), (700, 50), (740, 44), (770, 30),
                 (795, 5), (800, 0), (1279, 0)],
    'pianta': {"nome": "La valle", "partenza": [650, 690], "verso": [0, -1],
               # salendo l'ultimo tratto del sentiero verso l'arena Lei rimpicciolisce (da 1 a y0 fino a s1 a y1), come
               # nella pozza in fondo alle pozze (Bru: "lo stesso effetto di lontananza nella strada verso il boss")
               "prospettiva": {"y0": 260, "y1": 100, "s1": 0.5},
               "_nota": "La valle dopo la grotta della pozza della tartaruga, ricalcata dal disegno di Bru da "
                        "strumenti/livelli/valle.py: il sentiero di terra sale dal fondo fra i prati verso le montagne; "
                        "ai lati i terrazzi di pietra coi nostri alberi.",
               "stanze": [{"nome": "Il sentiero", "rett": [500, 0, 800, 720]},
                          {"nome": "La valle", "rett": [0, 0, W, H]}]},
}


def sentiero(q, colori):
    """il sentiero: la terra chiara (tan) attaccata al fondo, coi sassolini dentro"""
    c = colori.astype(int)
    lum_c = colori @ LUM
    tan = (lum_c >= 110) & (c[:, 0] > c[:, 1]) & (c[:, 1] > c[:, 2]) & (c[:, 0] - c[:, 2] >= 60)
    tan[:len(pz.RAMPA)] = False
    m = pz.stringi(pz.gonfia(tan[q], 2), 2)
    m[:60] = False                                  # le pareti lontane in cima non sono sentiero
    lab, _ = ndimage.label(m)
    fondo = set(np.unique(lab[-3:])) - {0}
    m = np.isin(lab, list(fondo))
    return pz.gonfia(ndimage.binary_fill_holes(m), 1)


def main(disegno, anteprima=None):
    if anteprima:
        os.makedirs(anteprima, exist_ok=True)
    mappe, colori = collina.ricalchi([disegno], [(W, H)])
    q, prato, _ = mappe[0]
    if anteprima:
        Image.fromarray(np.clip(np.rint(colori[q]), 0, 255).astype(np.uint8)).save(
            os.path.join(anteprima, 'valle_ricalco.png'))
    collina.SCENE['valle']['sentiero_maschera'] = sentiero(q, colori)
    out, ok, pezzi = collina.scena('valle', q, prato, colori, anteprima)
    fondo = np.nonzero(ok[H - 20:].any(0))[0]
    print('valle: %d pezzi, %d pixel dove si cammina, in fondo x %s-%s' % (
        len(pezzi), ok.sum(), fondo.min() if len(fondo) else '-', fondo.max() if len(fondo) else '-'))


if __name__ == '__main__':
    main(*sys.argv[1:])
