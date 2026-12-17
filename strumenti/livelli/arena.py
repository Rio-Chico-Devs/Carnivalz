"""L'arena del boss, ricalcata dal disegno di Bru (dicembre 2026: "ed ecco l'arena del boss").

  valle -> (in cima al sentiero) arena: la grande radura di terra battuta, con le crepe e i graffi, fra i terrazzi di
  pietra coi ceppi e gli alberi spezzati; in fondo le rocce ad arco e le montagne.

Il ricalco e' quello della valle (collina.py): il disegno ridotto per aree a 1280x720, il prato sui cinque toni del
nostro, il resto in una tavolozza dal disegno. Non ci sono nostre piante: i ceppi, i tronchi e gli alberi spezzati sono
del disegno. Si cammina sulla terra e sul prato, anche sui graffi e sulle crepe (sono per terra); le pareti di pietra,
i sassi, i ceppi e i tronchi no. Sul terrazzo in alto a sinistra si sale dalla scala di pietra, su quello in alto a
destra sul tronco dell'albero spezzato che pende sulla parete; gli altri due si raggiungono da dietro (la parete guarda
in giu').

  /usr/bin/python3 -I strumenti/livelli/arena.py DISEGNO [anteprime/]

Scrive art/livelli/arena.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json. Il disegno non va nel repo.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import collina                   # noqa: E402
import pozze as pz               # noqa: E402

W, H = 1280, 720
LUM = pz.LUM
RAMPA = pz.RAMPA
COLORI = 64

# le pareti di pietra (dal bordo d'erba in cima fino al piede)
PARETI = [
    # il terrazzo in alto a sinistra: a sinistra della scala, e il fianco a destra della scala
    [(0, 222), (50, 224), (100, 214), (150, 208), (200, 201), (236, 192), (240, 187), (252, 210), (267, 240),
     (283, 255), (290, 262), (253, 270), (233, 263), (217, 267), (200, 293), (143, 293), (100, 297), (50, 300),
     (0, 307)],
    [(293, 150), (333, 138), (367, 128), (400, 118), (413, 140), (430, 187), (430, 205), (400, 221), (367, 228),
     (348, 232), (338, 212), (327, 197), (310, 175)],
    # il terrazzo a sinistra, col tronco spezzato che pende sulla parete
    [(0, 458), (60, 462), (120, 460), (150, 455), (180, 420), (200, 383), (232, 368), (242, 378), (254, 413),
     (264, 440), (262, 468), (240, 480), (215, 490), (200, 510), (177, 520), (150, 540), (110, 545), (50, 557),
     (0, 562)],
    # il terrazzo in alto a destra (Bru: "resta raggiungibile, li' ci metteremo qualcosa dopo"): ci si sale sul tronco
    # dell'albero spezzato che pende sulla parete (TRONCO, fra le due pareti), le radici a sinistra del tronco no
    [(940, 100), (950, 100), (947, 128), (1000, 136), (993, 146), (986, 168), (980, 195), (972, 222), (968, 250),
     (950, 238), (923, 216), (918, 192), (925, 170), (935, 150)],
    [(912, 205), (925, 215), (950, 236), (968, 250), (968, 258), (940, 258), (915, 245), (905, 230)],
    [(1030, 142), (1012, 152), (1006, 172), (1000, 198), (994, 224), (992, 250), (1013, 252), (1047, 264), (1080, 280),
     (1147, 284), (1213, 290), (1280, 293), (1280, 217), (1213, 210), (1147, 194), (1120, 196), (1075, 195),
     (1040, 190), (1020, 172), (1010, 156)],
    # il terrazzo in basso a destra
    [(1043, 372), (1050, 352), (1075, 365), (1100, 400), (1103, 423), (1160, 440), (1210, 457), (1280, 460),
     (1280, 553), (1243, 550), (1193, 543), (1160, 530), (1127, 517), (1093, 503), (1060, 490), (1033, 470),
     (1017, 440), (1020, 410)],
]
# i ceppi, i tronchi e i cespugli secchi dove si cammina (tutta la sagoma: Lei non ci passa dietro)
LEGNI = [
    [(88, 76), (112, 76), (118, 118), (140, 150), (132, 162), (78, 162), (72, 150), (92, 118)],
    [(12, 160), (45, 150), (100, 168), (110, 190), (95, 205), (20, 200), (10, 185)],
    [(143, 168), (185, 165), (187, 186), (145, 187)],
    [(305, 65), (330, 66), (338, 100), (362, 118), (352, 127), (290, 127), (285, 115), (305, 100)],
    [(232, 70), (280, 70), (282, 100), (230, 100)],
    [(75, 290), (100, 290), (105, 330), (128, 360), (120, 368), (52, 368), (50, 355), (70, 330)],
    [(222, 248), (240, 248), (255, 285), (250, 295), (218, 295), (215, 280)],
    [(240, 305), (295, 290), (302, 300), (290, 320), (245, 325), (235, 318)],
    [(140, 380), (165, 372), (185, 385), (200, 410), (190, 430), (165, 420), (148, 400)],
    [(150, 480), (215, 470), (245, 490), (268, 512), (262, 540), (230, 550), (190, 548), (160, 540)],
    [(442, 138), (500, 140), (502, 175), (445, 176)],
    [(385, 205), (415, 205), (418, 230), (385, 232)],
    [(785, 176), (822, 175), (822, 192), (786, 192)],
    [(890, 142), (940, 140), (942, 176), (892, 177)],
    [(980, 285), (1030, 283), (1032, 310), (982, 312)],
    [(1080, 282), (1130, 280), (1132, 308), (1082, 310)],
    [(1155, 310), (1200, 292), (1280, 290), (1280, 330), (1170, 335)],
    [(1040, 460), (1090, 455), (1120, 470), (1118, 505), (1060, 500), (1040, 485)],
    [(1205, 350), (1235, 350), (1240, 390), (1262, 410), (1255, 420), (1188, 420), (1185, 410), (1205, 390)],
    [(1188, 85), (1212, 85), (1215, 130), (1240, 160), (1232, 170), (1172, 170), (1168, 160), (1190, 130)],
    [(1095, 92), (1147, 92), (1150, 137), (1097, 138)],
    [(885, 556), (905, 556), (940, 590), (935, 606), (872, 606), (868, 592)],
    [(935, 604), (985, 595), (987, 612), (940, 622)],
    [(975, 640), (1030, 610), (1060, 595), (1080, 600), (1080, 620), (1045, 650), (995, 667), (970, 660)],
    [(1070, 578), (1130, 575), (1132, 608), (1072, 610)],
    [(1145, 590), (1170, 568), (1230, 575), (1242, 600), (1235, 628), (1150, 625)],
]
# il tronco dell'albero spezzato: dalla radura sale al terrazzo in alto a destra
TRONCO = [(968, 258), (972, 222), (980, 195), (986, 168), (993, 146), (1003, 132), (1025, 130), (1030, 142),
          (1012, 152), (1006, 172), (1000, 198), (994, 224), (992, 258)]
# la scala di pietra fra la radura e il terrazzo in alto a sinistra
SCALA = [(240, 160), (293, 150), (310, 175), (327, 197), (338, 212), (348, 232), (352, 255), (345, 265), (293, 265),
         (283, 255), (267, 240), (252, 210), (240, 187), (233, 170)]

collina.SCENE['arena'] = {
    'script': 'arena.py',
    'misura': (W, H),
    'piante': [],
    'sentiero': [SCALA, TRONCO],
    'pareti': PARETI + LEGNI,
    'apri': [],
    'anello': 6,
    'sfondo': [],
    # il cielo, le montagne e le rocce ad arco lontane: sopra la linea non si cammina e non passano le ombre delle
    # nuvole (come il panorama della cima)
    'panorama': [(0, 114), (60, 108), (120, 100), (180, 92), (200, 80), (240, 70), (300, 64), (380, 66), (398, 120),
                 (410, 140), (480, 142), (560, 146), (640, 148), (700, 142), (760, 140), (800, 148), (900, 150),
                 (930, 140), (945, 102), (1000, 101), (1050, 98), (1100, 98), (1150, 101), (1210, 104), (1279, 106)],
    'pianta': {"nome": "L'arena", "partenza": [650, 690], "verso": [0, -1],
               "_nota": "L'arena del boss, ricalcata dal disegno di Bru da strumenti/livelli/arena.py: la radura di "
                        "terra battuta fra i terrazzi di pietra coi ceppi e gli alberi spezzati; dal fondo si torna "
                        "in cima al sentiero della valle.",
               "stanze": [{"nome": "L'arena", "rett": [0, 0, W, H]}]},
}


def ricalco(disegno):
    """come collina.ricalchi per un disegno solo, senza i fiori rosa (qui non ce ne sono)"""
    d = Image.open(disegno).convert('RGB')
    DW, DH = d.size
    a = np.asarray(d.filter(ImageFilter.GaussianBlur(pz.SFUMA))).astype(float)
    lum = a @ LUM
    dist = np.sqrt(((a[..., None, :] - RAMPA[None, None]) ** 2).sum(-1)).min(-1)
    verde = (dist < 30) & (a[..., 1] - a[..., 0] > 30) & (lum > 72)
    prato = verde & (pz._vicini(verde.astype(np.uint8), 4).mean(-1) > 0.55)
    soglie = (RAMPA[1:] @ LUM + RAMPA[:-1] @ LUM) / 2
    tono = np.searchsorted(soglie, lum)
    t = pz.moda(np.where(prato, tono, -1), 3)
    tono = np.where(prato & (t >= 0), t, tono)
    ys = ((np.arange(H) + 0.5) * DH / H).astype(int)
    xs = ((np.arange(W) + 0.5) * DW / W).astype(int)
    prato, tono = prato[np.ix_(ys, xs)], tono[np.ix_(ys, xs)]
    b = np.asarray(d.resize((W, H), Image.BOX).filter(ImageFilter.UnsharpMask(1, pz.NITIDO, 1))).astype(float)
    rng = np.random.default_rng(5)
    tav = pz.kmeans(b[~prato][rng.choice((~prato).sum(), 40000, replace=False)], COLORI)
    colori = np.concatenate([RAMPA, tav])
    q0 = pz.vicino(b, tav) + len(RAMPA)
    q0[prato] = tono[prato]
    return pz.moda(q0, 2, 1), prato, colori


def terra(q, colori):
    """dove si cammina oltre al prato: la terra, coi graffi e le crepe; non i sassi (grigi, coi loro orli scuri) ne' il
    cielo che si vede dietro i terrazzi"""
    c = colori.astype(int)
    lum_c = colori @ LUM
    grigio = (np.abs(c[:, 0] - c[:, 1]) <= 22) & (c[:, 0] - c[:, 2] <= 45) & (c[:, 2] <= c[:, 0] + 6) & (lum_c >= 88)
    grigio[:len(RAMPA)] = False
    sassi = pz.stringi(pz.gonfia(grigio[q], 1), 1)
    sassi &= ~pz.pezzetti(sassi, 160)                # i sassolini si calpestano (fino a 14x11 circa)
    cielo = (c[:, 2] > c[:, 0] + 12) & (c[:, 2] >= c[:, 1])
    cielo[:len(RAMPA)] = False
    return ~pz.gonfia(sassi, 2) & ~pz.gonfia(cielo[q], 1)


def main(disegno, anteprima=None):
    if anteprima:
        os.makedirs(anteprima, exist_ok=True)
    q, prato, colori = ricalco(disegno)
    if anteprima:
        Image.fromarray(np.clip(np.rint(colori[q]), 0, 255).astype(np.uint8)).save(
            os.path.join(anteprima, 'arena_ricalco.png'))
    collina.SCENE['arena']['sentiero_maschera'] = terra(q, colori)
    out, ok, pezzi = collina.scena('arena', q, prato, colori, anteprima)
    fondo = np.nonzero(ok[H - 20:].any(0))[0]
    print('arena: %d pixel dove si cammina, in fondo x %s-%s' % (
        ok.sum(), fondo.min() if len(fondo) else '-', fondo.max() if len(fondo) else '-'))


if __name__ == '__main__':
    main(*sys.argv[1:])
