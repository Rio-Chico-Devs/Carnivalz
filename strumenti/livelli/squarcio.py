"""Lo Squarcio Industriale (data/vuoti/squarcio_industriale.json). Dicembre 2026, Bru: "Cominciamo a creare anche il
complesso industriale e il livello finale". Le 14 stanze della mappa del gioco (mappa_dungeon.stanze) coi suoi
collegamenti (mappa_dungeon.connessioni), come la griglia di docs/mappe.md: dal varco in basso su per i corridoi
stretti e la sala vetrata al corridoio dei tubi (a sinistra i corridoi infiniti e la stanza degli schermi, a destra il
deposito), su la sala delle valvole e la sala informatica col vecchio centro di controllo, poi il nastro trasportatore,
il cuore del complesso, fuori la grande discarica e il Padiglione col portello sigillato.
"E' un impianto: scatole e tubi" (docs/mappa.md): dentro, lamiera striata, griglie, cemento con l'olio, pareti di
lamiera coi tubi arrugginiti, a toni piatti; al buio, la luce rossa d'emergenza ("Un tetro colore rosso pervade la
stanza") e qualche luce bianca che va e viene; i corridoi stretti sono stretti, i corridoi infiniti lunghi, il nastro
lungo e stretto, il cuore e la sala informatica alti (la parete piu' alta). Fuori la discarica: terra rossa di ruggine
sotto il sole rosso, a cumuli. Le macchine, i mobili e il resto sono segnaposto numerati (casa_stanze.blocco): 117-148,
la lista in squarcio_segnaposto.json. La pianta in pixel e' nostra (Bru non l'ha data).
Scrive per ogni stanza la mappa, _passi, _prato, _fiori.json, _pezzi.json, _luce (dentro), il .json; le uscite in
squarcio_collegamenti.json (costruisci.py le aggiunge). vuoto_ardente.py usa lo stesso costruttore (`costruisci`).

  /usr/bin/python3 -I strumenti/livelli/squarcio.py [cartella_anteprime]       (20 s)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_stanze as cs                         # noqa: E402
import meridia as md                             # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
NOTA = 'Scritto da strumenti/livelli/squarcio.py: non toccare a mano.'

SEGNAPOSTO = {
    117: ('Lo squarcio', 'il varco: lo squarcio che si richiude con un sospiro di vapore', 64, 96, 'in_piedi'),
    118: ('Robo-pattuglia', 'il robot di pattuglia della sala vetrata (il nemico)', 56, 72, 'in_piedi'),
    119: ('Armadietto', 'armadietto arrugginito', 40, 84, 'in_piedi'),
    120: ('Vetrata', 'la vetrata della sala: grandi vetri sporchi con la luce rossa dietro', 320, 110, 'muro'),
    121: ('Luce rossa', "la luce rossa d'emergenza sulla parete", 24, 16, 'muro'),
    122: ('Schermi', 'gli schermi che ti riprendono da ogni angolazione', 300, 120, 'muro'),
    123: ('Computer', 'il computer coi file aperti', 72, 64, 'in_piedi'),
    124: ('Scaffale piegato', 'scaffale piegato dal caldo', 120, 100, 'in_piedi'),
    125: ('Cassa sventrata', 'cassa sventrata', 56, 44, 'in_piedi'),
    126: ('Valvola', 'ruota di valvola grande come un carro', 96, 96, 'in_piedi'),
    127: ('Perdita', 'perdita: una pozza d\'acqua e olio per terra', 64, 24, 'terra'),
    128: ('Circuiti', 'circuiti alle pareti', 260, 130, 'muro'),
    129: ('Porta di ferro', 'porta di ferro nella parete (si apre)', 64, 96, 'muro'),
    130: ('Monitor spenti', 'monitor spenti', 300, 100, 'muro'),
    131: ('Poltrona', "l'unica poltrona", 44, 52, 'in_piedi'),
    132: ('Scrivania', 'la scrivania coi tre diari', 120, 60, 'in_piedi'),
    133: ('Quadro elettrico', 'quadro elettrico con le leve', 72, 96, 'muro'),
    134: ('Tanica', 'tanica di benzina sotto il rullo', 24, 28, 'in_piedi'),
    135: ('Turbina', 'la turbina ferma, i nomi incisi sulle pale', 260, 240, 'in_piedi'),
    136: ('Insegna', "l'insegna sbiadita del complesso", 300, 70, 'muro'),
    137: ('Macchinario', 'macchinario distrutto', 96, 80, 'in_piedi'),
    138: ('Lamiere', 'montagna di lamiere', 220, 150, 'in_piedi'),
    139: ('Container', 'container ribaltato', 180, 90, 'in_piedi'),
    140: ('Rottami', 'rottami sparsi', 80, 40, 'in_piedi'),
    141: ('Il Padiglione', 'il Padiglione: la struttura tonda enorme con la cupola (la facciata)', 760, 300, 'muro'),
    142: ('Portello', "l'unico portello, sigillato", 80, 100, 'muro'),
    143: ('Scala di ferro', 'scala di ferro che sale (per terra)', 64, 110, 'terra'),
    144: ('Cassetta', 'la cassetta chiusa', 36, 28, 'in_piedi'),
    145: ('Armadio server', 'armadio dei server, coi led spenti', 56, 110, 'in_piedi'),
    146: ('Bottiglia', 'la bottiglia artigianale (molotov)', 16, 24, 'in_piedi'),
    147: ('Sole rosso', 'il cielo rosso sopra la discarica, i rottami fino all\'orizzonte', 1280, 150, 'muro'),
    148: ('Mattonella', 'la mattonella smossa (per terra)', 32, 24, 'terra'),
}
cs.SEGNAPOSTO.update(SEGNAPOSTO)

# i colori (toni piatti, 2-4 per materiale, luce da in alto a sinistra)
C = {
    'lamiera': (84, 86, 92), 'lamiera_luce': (106, 108, 114), 'lamiera_ombra': (66, 68, 74), 'lamiera_giunto': (50, 52, 58),
    'griglia_fondo': (28, 30, 34), 'griglia': (78, 80, 86), 'griglia_luce': (100, 102, 108),
    'cemento': (98, 96, 94), 'giunto': (80, 78, 76), 'olio': (72, 70, 70), 'olio2': (60, 58, 60),
    'giallo': (186, 152, 52), 'nero': (38, 36, 34),
    'muro': (64, 66, 74), 'muro_luce': (88, 92, 102), 'muro_giunto': (44, 46, 52), 'rivetto': (106, 110, 120),
    'muro_cima': (34, 36, 42), 'zoccolo': (50, 52, 58),
    'tubo': [(58, 50, 48), (88, 76, 70), (122, 104, 92)], 'flangia': (44, 40, 38),
    'bordo': (24, 24, 28), 'bordo_filo': (58, 60, 66), 'buio': (14, 14, 18),
    'nastro': (32, 32, 36), 'segmento': (46, 46, 52), 'rullo': (96, 98, 106), 'rullo_ombra': (58, 60, 66),
    'terra': [(120, 74, 58), (106, 64, 52), (134, 86, 66)], 'crepa': (90, 54, 46),
}
ROSSA = [255, 92, 70]             # la luce d'emergenza
FREDDA = [214, 222, 238]          # le luci bianche che vanno e vengono


# ---------------------------------------------------------------- i materiali dello Squarcio
def lamiera(M, m, rng):
    """lamiera striata: i rilievi a diagonale, in celle di 8, e i giunti delle lastre ogni 64"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['lamiera']
    cx, cy, ix, iy = xx // 8, yy // 8, xx % 8, yy % 8
    su = ((cx + cy) % 2) == 0
    a = (ix + iy == 7) & (ix >= 2) & (ix <= 4)               # "/" il rilievo
    b = (ix - iy == 0) & (ix >= 2) & (ix <= 4)               # "\"
    M[m & su & a] = C['lamiera_luce']
    M[m & su & (ix + iy == 8) & (ix >= 3) & (ix <= 5)] = C['lamiera_ombra']
    M[m & ~su & b] = C['lamiera_luce']
    M[m & ~su & (ix - iy == 1) & (ix >= 3) & (ix <= 5)] = C['lamiera_ombra']
    M[m & ((xx % 64) == 0)] = C['lamiera_giunto']
    M[m & ((yy % 64) == 0)] = C['lamiera_giunto']
    M[m & ((xx % 64) == 1) & ((yy % 64) != 0)] = C['lamiera_luce']
    M[m & ((yy % 64) == 1) & ((xx % 64) != 0)] = C['lamiera_luce']


def griglia(M, m, rng):
    """griglia a terra: le barre e il buio sotto"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['griglia_fondo']
    barre = ((yy % 6) == 0) | ((xx % 6) == 0)
    M[m & barre] = C['griglia']
    M[m & ((yy % 6) == 0) & ((xx % 6) != 0) & ((xx % 6) < 3)] = C['griglia_luce']


def cemento(M, m, rng, olio=4):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['cemento']
    M[m & (((yy % 96) == 0) | ((xx % 96) == 0))] = C['giunto']
    for _ in range(olio):
        ys, xs = np.nonzero(m)
        if not len(ys):
            break
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rx, ry = rng.integers(14, 36), rng.integers(6, 14)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        M[(d <= 1) & m] = C['olio']
        M[(d <= 0.35) & m] = C['olio2']
    md.crepe(M, m, rng, int(m.sum() / 30000) + 1, C['giunto'])


def terra(M, m, rng):
    """la terra rossa della discarica: tre toni a chiazze tonde e larghe (un campo liscio a soglie), qualche crepa e
    qualche scaglia di lamiera"""
    H, W = m.shape
    g = np.random.default_rng(int(rng.integers(1 << 30))).random((H // 56 + 4, W // 56 + 4))
    q = ndimage.zoom(g, 56, order=3)[:H, :W]
    q = ndimage.gaussian_filter(q, 6)
    M[m] = C['terra'][0]
    M[m & (q < np.quantile(q, 0.3))] = C['terra'][1]
    M[m & (q > np.quantile(q, 0.75))] = C['terra'][2]
    md.crepe(M, m, rng, int(m.sum() / 20000) + 2, C['crepa'])
    ys, xs = np.nonzero(m)
    for _ in range(int(m.sum() / 9000)):                  # scaglie di lamiera: 3-5 pixel, luce in alto a sinistra
        i = rng.integers(len(ys)); y, x = ys[i], xs[i]
        if y < 2 or x < 2 or y >= H - 3 or x >= W - 4:
            continue
        M[y, x:x + 3] = (112, 106, 104); M[y + 1, x:x + 4] = (82, 76, 74); M[y + 1, x] = (134, 128, 124)


def pericolo(M, m):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m & ((((xx + yy) // 8) % 2) == 0)] = C['giallo']
    M[m & ((((xx + yy) // 8) % 2) == 1)] = C['nero']


MATERIALI = {'lamiera': lamiera, 'griglia': griglia, 'cemento': cemento, 'terra': terra}


def parete(M, S):
    """la parete di fondo, di lamiera: i pannelli larghi 64 coi giunti e i rivetti, la fascia scura in cima, lo
    zoccolo, i tubi arrugginiti che la corrono (tre toni, le flange ogni 128)"""
    h, W = S['parete'], S['W']
    yy, xx = np.mgrid[0:h, 0:W]
    P = M[:h]
    P[:] = C['muro']
    P[(xx % 64) == 0] = C['muro_giunto']
    P[(xx % 64) == 1] = C['muro_luce']
    for y in (18, h - 24):
        if 0 < y < h:
            P[y, ((xx[0] % 64) == 8) | ((xx[0] % 64) == 56)] = C['rivetto']
    P[:12] = C['muro_cima']
    P[h - 14:] = C['zoccolo']
    P[h - 14] = C['muro_luce']
    for yt in S.get('tubi', [40, 58]):
        if yt + 12 > h - 14:
            continue
        P[yt:yt + 2] = C['tubo'][2]
        P[yt + 2:yt + 8] = C['tubo'][1]
        P[yt + 8:yt + 11] = C['tubo'][0]
        for x in range(64, W, 128):
            P[yt - 1:yt + 12, x:x + 5] = C['flangia']
            P[yt - 1, x:x + 5] = C['tubo'][2]
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)    # l'ombra della parete per terra


def nastro(M, cammina, r):
    """il nastro trasportatore: la gomma a segmenti fra due fianchi coi rulli"""
    x0, y0, x1, y1 = r
    M[y0:y1, x0:x1] = C['nastro']
    for y in range(y0, y1, 12):
        M[y:y + 2, x0 + 6:x1 - 6] = C['segmento']
    for xs in (x0, x1 - 6):
        M[y0:y1, xs:xs + 6] = C['rullo_ombra']
        for y in range(y0, y1, 24):
            M[y:y + 10, xs:xs + 6] = C['rullo']
            M[y, xs:xs + 6] = (150, 152, 160)
    cammina[max(0, y0 - 6):y1, x0 - 4:x1 + 4] = False


# ---------------------------------------------------------------- le stanze
# 'pavimento' e 'terreno' [(materiale, rettangolo)], 'parete' l'altezza della parete di fondo (dentro) con 'tubi',
# 'lati' i muri di lato e davanti visti dall'alto con le loro 'aperture', 'vuoti' il buio dove non c'e' stanza (per
# fare i corridoi stretti), 'nastro', 'pericolo' le fasce gialle e nere, 'segnaposto' (numero, x, y), 'uscite' come in
# meridia.py (su/giu/sinistra/destra: bordo e intervallo; porta: x, y del piede), 'luci' (x, y, raggio, tipo)
STANZE = {
    'squarcio_varco': {
        'titolo': 'Il varco', 'W': 1024, 'H': 640, 'seme': 1, 'pavimento': 'lamiera', 'parete': 160,
        'lati': {'su': [(452, 572)]}, 'pericolo': [(452, 160, 572, 172)],
        'segnaposto': [(117, 512, 628), (119, 120, 236), (119, 170, 236), (121, 300, 70), (121, 724, 70),
                       (133, 860, 40), (127, 640, 420)],
        'uscite': {'su': ('su', 452, 572)},
        'luci': [(300, 180, 170, 'rossa'), (724, 180, 170, 'rossa'), (512, 470, 120, 'fredda')],
        'partenza': (512, 520), 'verso': (0, -1)},
    'squarcio_corridoi_stretti': {
        'titolo': 'Corridoi stretti', 'W': 1024, 'H': 768, 'seme': 2, 'pavimento': 'lamiera',
        'vuoti': [(0, 0, 412, 768), (772, 0, 1024, 768), (412, 0, 572, 300), (612, 420, 772, 768)],
        'lati': {'giu': [(452, 572)]}, 'tubi_lato': True,
        'segnaposto': [(121, 680, 30), (127, 500, 600), (119, 440, 470)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 612, 732)},
        'luci': [(512, 680, 120, 'fredda'), (512, 480, 110, 'fredda'), (690, 330, 120, 'fredda'),
                 (672, 60, 170, 'rossa')],
        'partenza': (512, 700), 'verso': (0, -1)},
    'squarcio_sala_vetrata': {
        'titolo': 'La sala vetrata', 'W': 1024, 'H': 640, 'seme': 3, 'pavimento': 'lamiera', 'parete': 170,
        'terreno': [('griglia', (352, 300, 672, 520))], 'lati': {'su': [(452, 572)], 'giu': [(452, 572)]},
        'segnaposto': [(120, 70, 30), (120, 634, 30), (118, 512, 420), (121, 512, 20), (140, 220, 520),
                       (140, 820, 380), (125, 860, 560)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 452, 572)},
        'luci': [(512, 200, 230, 'rossa'), (200, 400, 130, 'fredda'), (820, 400, 130, 'fredda')],
        'partenza': (512, 590), 'verso': (0, -1)},
    'squarcio_corridoio_tubi': {
        'titolo': 'Il corridoio dei tubi', 'W': 1280, 'H': 576, 'seme': 4, 'pavimento': 'cemento', 'parete': 170,
        'tubi': [36, 54, 72, 104], 'olio': 7,
        'lati': {'su': [(452, 572), (980, 1080)], 'giu': [(580, 700)], 'sinistra': [(280, 440)],
                 'destra': [(280, 440)]},
        'pericolo': [(980, 170, 1080, 182)],
        'segnaposto': [(119, 300, 236), (119, 344, 236), (119, 388, 236), (143, 998, 60), (121, 760, 70),
                       (127, 820, 420), (140, 200, 480)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 280, 440), 'destra': ('destra', 280, 440),
                   'su': ('su', 452, 572), 'scala': ('su', 980, 1080)},
        'luci': [(640, 220, 160, 'rossa'), (220, 360, 120, 'fredda'), (1060, 360, 120, 'fredda')],
        'partenza': (640, 520), 'verso': (0, -1)},
    'squarcio_corridoi_infiniti': {
        'titolo': 'I corridoi infiniti', 'W': 1536, 'H': 576, 'seme': 5, 'pavimento': 'lamiera',
        'vuoti': [(0, 0, 1536, 200), (0, 400, 1536, 576)],
        'rami': [(150, 300), (480, 300), (810, 300), (1140, 300)],
        'lati': {'sinistra': [(220, 380)], 'destra': [(220, 380)]}, 'tubi_lato': True,
        'segnaposto': [(129, 60, 300), (121, 330, 210), (121, 990, 210)],
        'uscite': {'destra': ('destra', 220, 380), 'sinistra': ('sinistra', 220, 380)},
        'luci': [(330, 300, 130, 'fredda'), (660, 300, 120, 'fredda'), (990, 300, 130, 'fredda'),
                 (1320, 300, 120, 'fredda'), (90, 300, 150, 'rossa')],
        'partenza': (1450, 300), 'verso': (-1, 0)},
    'squarcio_sorveglianza': {
        'titolo': 'La stanza degli schermi', 'W': 1024, 'H': 640, 'seme': 6, 'pavimento': 'griglia', 'parete': 180,
        'terreno': [('lamiera', (0, 180, 1024, 640))],
        'lati': {'destra': [(300, 460)]},
        'segnaposto': [(122, 40, 40), (122, 360, 40), (122, 680, 40), (123, 820, 380), (131, 760, 400),
                       (140, 260, 520)],
        'uscite': {'destra': ('destra', 300, 460)},
        'luci': [(200, 220, 150, 'fredda'), (520, 220, 150, 'fredda'), (840, 220, 150, 'fredda'),
                 (820, 420, 110, 'rossa')],
        'partenza': (940, 380), 'verso': (-1, 0)},
    'squarcio_deposito': {
        'titolo': 'Il deposito', 'W': 1024, 'H': 640, 'seme': 7, 'pavimento': 'cemento', 'parete': 160, 'olio': 6,
        'lati': {'sinistra': [(280, 440)]},
        'segnaposto': [(124, 200, 270), (124, 360, 270), (124, 680, 270), (124, 840, 270), (125, 300, 460),
                       (125, 600, 520), (125, 820, 470), (148, 500, 400), (140, 700, 380)],
        'uscite': {'sinistra': ('sinistra', 280, 440)},
        'luci': [(512, 200, 180, 'rossa'), (300, 420, 120, 'fredda')],
        'partenza': (80, 360), 'verso': (1, 0)},
    'squarcio_valvole': {
        'titolo': 'La sala delle valvole', 'W': 1024, 'H': 704, 'seme': 8, 'pavimento': 'lamiera', 'parete': 180,
        'tubi': [30, 48, 66, 84, 116, 134],
        'lati': {'giu': [(452, 572)], 'su': [(120, 240), (820, 920)]},
        'pericolo': [(820, 180, 920, 192)],
        'segnaposto': [(126, 330, 360), (126, 560, 520), (126, 760, 380), (127, 420, 450), (127, 640, 340),
                       (127, 250, 560), (143, 838, 70), (121, 512, 30)],
        'uscite': {'giu': ('giu', 452, 572), 'nastro': ('su', 120, 240), 'scala': ('su', 820, 920)},
        'luci': [(512, 220, 200, 'rossa'), (300, 500, 130, 'fredda'), (760, 560, 120, 'fredda')],
        'partenza': (512, 640), 'verso': (0, -1)},
    'squarcio_sala_schede': {
        'titolo': 'La sala informatica', 'W': 1024, 'H': 704, 'seme': 9, 'pavimento': 'griglia', 'parete': 240,
        'terreno': [('lamiera', (0, 240, 1024, 704))], 'tubi': [40, 58],
        'lati': {'su': [(480, 544)], 'giu': [(120, 240), (780, 900)]},
        'segnaposto': [(128, 60, 70), (128, 704, 70), (129, 480, 144), (145, 120, 330), (145, 180, 330),
                       (145, 844, 330), (145, 904, 330), (140, 512, 560)],
        'uscite': {'su': ('su', 480, 544), 'valvole': ('giu', 120, 240), 'tubi': ('giu', 780, 900)},
        'luci': [(512, 280, 200, 'rossa'), (200, 470, 130, 'fredda'), (820, 470, 130, 'fredda')],
        'partenza': (180, 640), 'verso': (0, -1)},
    'squarcio_centro_controllo': {
        'titolo': 'Il vecchio centro di controllo', 'W': 1024, 'H': 640, 'seme': 10, 'pavimento': 'lamiera',
        'parete': 170, 'lati': {'giu': [(452, 572)]},
        'segnaposto': [(130, 362, 50), (132, 512, 340), (131, 512, 400), (133, 120, 50), (125, 840, 480),
                       (144, 220, 470)],
        'uscite': {'giu': ('giu', 452, 572)},
        'luci': [(512, 330, 190, 'fredda'), (840, 250, 140, 'rossa')],
        'partenza': (512, 590), 'verso': (0, -1)},
    'squarcio_nastro': {
        'titolo': 'Il nastro trasportatore', 'W': 768, 'H': 1024, 'seme': 11, 'pavimento': 'griglia',
        'vuoti': [(0, 0, 220, 1024), (548, 0, 768, 1024)], 'lati': {'giu': [(228, 330)]}, 'tubi_lato': True,
        'nastro': (330, 0, 438, 1024), 'ponti': [(322, 496, 446, 532)],
        'segnaposto': [(134, 290, 600), (146, 488, 380), (121, 500, 120), (121, 260, 760)],
        'uscite': {'giu': ('giu', 228, 330), 'su': ('su', 228, 330)},
        'luci': [(280, 880, 130, 'rossa'), (490, 640, 130, 'rossa'), (280, 400, 130, 'rossa'),
                 (490, 160, 130, 'rossa')],
        'partenza': (280, 960), 'verso': (0, -1)},
    'squarcio_cuore': {
        'titolo': 'Il cuore del complesso', 'W': 1280, 'H': 768, 'seme': 12, 'pavimento': 'lamiera', 'parete': 250,
        'tubi': [40, 58, 76, 160, 178], 'terreno': [('cemento', (0, 250, 1280, 768))],
        'pericolo': [(500, 470, 780, 482)],
        'lati': {'giu': [(560, 680)], 'su': [(1080, 1200)]},
        'segnaposto': [(136, 490, 20), (135, 640, 470), (137, 260, 420), (137, 1020, 520), (137, 300, 640),
                       (144, 900, 360), (140, 820, 640), (121, 1140, 40)],
        'uscite': {'giu': ('giu', 560, 680), 'su': ('su', 1080, 1200)},
        'luci': [(640, 300, 260, 'rossa'), (260, 560, 140, 'fredda'), (1020, 600, 140, 'fredda')],
        'partenza': (620, 700), 'verso': (0, -1)},
    'squarcio_discarica': {
        'titolo': 'La grande discarica', 'W': 1280, 'H': 704, 'seme': 13, 'pavimento': 'terra', 'aperto': True,
        'panorama': 150,
        'segnaposto': [(147, 0, 0), (138, 260, 360), (138, 900, 300), (138, 1100, 560), (139, 640, 420),
                       (140, 420, 560), (140, 760, 600), (140, 1000, 420), (140, 180, 620)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 300, 460)},
        'partenza': (640, 640), 'verso': (0, -1)},
    'squarcio_padiglione': {
        'titolo': 'Il Padiglione', 'W': 1024, 'H': 768, 'seme': 14, 'pavimento': 'terra', 'aperto': True,
        'facciata': 300,
        'segnaposto': [(141, 132, 0), (142, 472, 200), (140, 240, 520), (140, 780, 600), (138, 120, 720)],
        'uscite': {'destra': ('destra', 420, 580)},
        'partenza': (940, 500), 'verso': (-1, 0)},
}
LEGAMI = [(('squarcio_varco', 'su'), ('squarcio_corridoi_stretti', 'giu')),
          (('squarcio_corridoi_stretti', 'su'), ('squarcio_sala_vetrata', 'giu')),
          (('squarcio_sala_vetrata', 'su'), ('squarcio_corridoio_tubi', 'giu')),
          (('squarcio_corridoio_tubi', 'sinistra'), ('squarcio_corridoi_infiniti', 'destra')),
          (('squarcio_corridoi_infiniti', 'sinistra'), ('squarcio_sorveglianza', 'destra')),
          (('squarcio_corridoio_tubi', 'destra'), ('squarcio_deposito', 'sinistra')),
          (('squarcio_corridoio_tubi', 'su'), ('squarcio_valvole', 'giu')),
          (('squarcio_corridoio_tubi', 'scala'), ('squarcio_sala_schede', 'tubi')),
          (('squarcio_valvole', 'scala'), ('squarcio_sala_schede', 'valvole')),
          (('squarcio_sala_schede', 'su'), ('squarcio_centro_controllo', 'giu')),
          (('squarcio_valvole', 'nastro'), ('squarcio_nastro', 'giu')),
          (('squarcio_nastro', 'su'), ('squarcio_cuore', 'giu')),
          (('squarcio_cuore', 'su'), ('squarcio_discarica', 'giu')),
          (('squarcio_discarica', 'sinistra'), ('squarcio_padiglione', 'destra'))]


# ---------------------------------------------------------------- il costruttore (anche per vuoto_ardente.py)
def lati(M, cammina, S, bordo, filo):
    """i muri di lato e davanti visti dall'alto (dentro): fasce scure col filo chiaro verso la stanza, aperti dove
    passano le uscite"""
    W, H = S['W'], S['H']
    a = S.get('lati', {})
    t = 22
    for lato in ('sinistra', 'destra', 'giu'):
        m = np.zeros((H, W), bool)
        if lato == 'sinistra':
            m[:, :t] = True
            for y0, y1 in a.get('sinistra', []):
                m[y0:y1, :t] = False
        elif lato == 'destra':
            m[:, W - t:] = True
            for y0, y1 in a.get('destra', []):
                m[y0:y1, W - t:] = False
        else:
            m[H - t:, :] = True
            for x0, x1 in a.get('giu', []):
                m[H - t:, x0:x1] = False
        M[m] = bordo
        cammina[ndimage.binary_dilation(m, iterations=8)] = False
    M[:, t - 2:t][~np.isin(np.arange(H), sum([list(range(y0, y1)) for y0, y1 in a.get('sinistra', [])], []))] = filo
    M[:, W - t:W - t + 2][~np.isin(np.arange(H), sum([list(range(y0, y1)) for y0, y1 in a.get('destra', [])], []))] = filo
    for y0, y1 in a.get('sinistra', []):
        cammina[y0 + 8:y1 - 8, :t + 10] = True
    for y0, y1 in a.get('destra', []):
        cammina[y0 + 8:y1 - 8, W - t - 10:] = True
    for x0, x1 in a.get('giu', []):
        cammina[H - t - 10:, x0 + 8:x1 - 8] = True


def costruisci(stanze, legami, segnaposto, materiali, prefisso, nota, rel, prove=None, pareti=None, colori=None):
    """ogni stanza: la mappa a materiali, i muri, i segnaposto, dove si cammina, le uscite; poi i collegamenti e la
    lista dei segnaposto"""
    col = colori or C
    pareti = pareti or parete
    uscite = {}
    for nome, S in stanze.items():
        W, H = S['W'], S['H']
        rng = np.random.default_rng(900 + S['seme'])
        M = np.zeros((H, W, 3), np.uint8)
        cammina = np.ones((H, W), bool)
        tutto = np.ones((H, W), bool)
        materiali[S['pavimento']](M, tutto, rng) if S['pavimento'] != 'cemento' else materiali['cemento'](
            M, tutto, rng, S.get('olio', 4))
        for mat, (x0, y0, x1, y1) in S.get('terreno', []):
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            materiali[mat](M, m, rng)
        for (x0, y0, x1, y1) in S.get('pericolo', []):
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            pericolo(M, m)
        if S.get('nastro'):
            nastro(M, cammina, S['nastro'])
        for (x0, y0, x1, y1) in S.get('ponti', []):              # una passerella sopra il nastro
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            materiali['lamiera'](M, m, rng)
            M[y0:y0 + 2, x0:x1] = col['lamiera_luce']; M[y1 - 3:y1, x0:x1] = col['lamiera_giunto']
            cammina[y0 + 4:y1 - 4, x0:x1] = True
        if S.get('parete'):
            h = S['parete']
            pareti(M, S)
            cammina[:h + 8] = False
            for x0, x1 in S.get('lati', {}).get('su', []):       # i varchi nella parete di fondo: il pavimento
                m = np.zeros((H, W), bool); m[:h + 2, x0:x1] = True    # continua dentro, gli stipiti scuri
                materiali[S['pavimento']](M, m, rng) if S['pavimento'] != 'cemento' else materiali['cemento'](M, m, rng, 0)
                M[:h, x0:x0 + 6] = col['bordo']; M[:h, x1 - 6:x1] = col['bordo']
                M[:h, x0 + 6:x0 + 8] = col['bordo_filo']
                cammina[:h + 8, x0 + 12:x1 - 12] = True
        if not S.get('aperto'):
            lati(M, cammina, S, col['bordo'], col['bordo_filo'])
        for (x0, y0, x1, y1) in S.get('vuoti', []):              # il buio fuori dai corridoi stretti
            M[y0:y1, x0:x1] = col['buio']
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            cammina[ndimage.binary_dilation(m, iterations=10)] = False
        if S.get('vuoti') and S.get('tubi_lato'):                # gli orli dei corridoi: il muro visto di sbieco
            fuori = np.zeros((H, W), bool)
            for (x0, y0, x1, y1) in S['vuoti']:
                fuori[y0:y1, x0:x1] = True
            dentro = ~fuori
            orlo = ndimage.binary_dilation(dentro, iterations=6) & fuori
            M[orlo] = col['muro']
            M[ndimage.binary_dilation(dentro, iterations=2) & fuori] = col['bordo_filo']
            M[ndimage.binary_dilation(dentro, iterations=1) & fuori] = col['muro_luce'] if 'muro_luce' in col else col['bordo_filo']
        for (cx, cy) in S.get('rami', []):                       # i rami ciechi dei corridoi infiniti
            m = np.zeros((H, W), bool); m[0:cy - 60, cx - 50:cx + 50] = True; m[cy + 60:H, cx - 50:cx + 50] = True
            materiali[S['pavimento']](M, m, rng)
            M[:cy - 60, cx - 56:cx - 50] = col['bordo_filo']; M[:cy - 60, cx + 50:cx + 56] = col['bordo_filo']
            M[cy + 60:, cx - 56:cx - 50] = col['bordo_filo']; M[cy + 60:, cx + 50:cx + 56] = col['bordo_filo']
            M[:24, cx - 50:cx + 50] = col['buio']; M[H - 24:, cx - 50:cx + 50] = col['buio']
            cammina[30:cy - 50, cx - 40:cx + 40] = True; cammina[cy + 50:H - 30, cx - 40:cx + 40] = True
        if S.get('panorama'):
            cammina[:S['panorama'] + 12] = False
        if S.get('facciata'):
            cammina[:S['facciata'] + 12] = False
        for (x0, y0, x1, y1) in S.get('chiuso', []):
            cammina[y0:y1, x0:x1] = False
        if S.get('extra'):
            S['extra'](M, cammina, S, rng)
        # i segnaposto
        pezzi, ostacoli = [], []
        os.makedirs(os.path.join(ART, rel), exist_ok=True)
        for num, x, y in S.get('segnaposto', []):
            corto, descr, w, h, dove = segnaposto[num]
            b = cs.blocco(num, w, h, dove)
            if dove == 'in_piedi':
                f = rel + 'segnaposto_%03d.png' % num
                Image.fromarray(b).save(os.path.join(ART, f))
                pezzi.append([f, x, y, w // 2, h - 1])
                ostacoli.append((x - w // 2 + 2, y - min(36, max(8, h // 3)), x + w // 2 - 2, y + 3))
            else:
                x0, y0 = max(0, x), max(0, y)
                x1, y1 = min(W, x + w), min(H, y + h)
                bb = b[y0 - y:y1 - y, x0 - x:x1 - x]
                al = bb[..., 3:4].astype(float) / 255
                M[y0:y1, x0:x1] = np.round(M[y0:y1, x0:x1] * (1 - al) + bb[..., :3] * al).astype(np.uint8)
                if dove == 'muro' and not S.get('parete'):
                    cammina[y0:y1, x0:x1] = False
        for x0, y0, x1, y1 in ostacoli:
            cammina[max(0, y0):y1, max(0, x0):x1] = False
        us = {k: md.uscita(S, k, u) for k, u in S['uscite'].items()}
        for k, u in us.items():
            if S['uscite'][k][0] in ('porta', 'dentro'):
                x0, y0, x1, y1 = u['rett']
                cammina[y0:y1 + 14, x0:x1] = True
        lab, n = ndimage.label(cammina)
        px, py = S['partenza']
        if prove:
            os.makedirs(prove, exist_ok=True)
            vv = M.copy()
            vv[~cammina] = (vv[~cammina] * 0.5 + np.array([200, 0, 0]) * 0.5).astype(np.uint8)
            Image.fromarray(vv).save(os.path.join(prove, nome + '_tutto.png'))
        assert lab[py, px], (nome, 'partenza fuori dal cammino')
        ok = lab == lab[py, px]
        for k, u in us.items():
            x0, y0, x1, y1 = u['rett']
            assert ok[y0:y1, x0:x1].any(), (nome, k, 'uscita fuori dal cammino')
            ex, ey = u['entrata']
            assert ok[ey, ex], (nome, k, 'arrivo fuori dal cammino', u['entrata'])
        M = cs.ci.riduci_colori(M)
        Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
        im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
        Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
        Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
        with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
            json.dump({'_nota': nota, 'fiori': []}, f)
        with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
            json.dump({'_nota': nota, 'pezzi': sorted(pezzi, key=lambda q: q[2])}, f)
        meta = {'_nota': S['titolo'] + ': fatto da ' + nota.split(':')[0].replace('Scritto da ', '') +
                ' a toni piatti, coi segnaposto degli elementi che mancano.',
                'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
                'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
                'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
                'verso': list(S['verso']), 'nuvole': False, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
        if S.get('panorama'):
            meta['panorama'] = [[0, S['panorama']]]
        if S.get('luci') is not None and not S.get('aperto'):      # dentro, al buio, con le sue luci
            yy = np.arange(H)[:, None]
            h = S.get('parete', 0)
            luce = np.where(yy < h, np.clip((yy - (h - 40)) / 40.0, 0, 1), 1.0) * np.ones((1, W))
            Image.fromarray(np.round(255 * luce).astype(np.uint8), 'L').save(os.path.join(ART, nome + '_luce.png'))
            meta['luce'] = nome + '_luce.png'
            meta['grotta'] = True
            import caverna as cv
            buio = dict(cv.BUIO, ambiente=S.get('ambiente', [122, 62, 66]), morbida=True)
            buio.pop('giorno', None)
            tinte = {'rossa': ROSSA, 'fredda': FREDDA}
            tinte.update(S.get('tinte', {}))
            buio['luci'] = [{'x': x, 'y': y, 'r': r, 'colore': tinte[t], 'fase': round((i * 0.381) % 1, 3)}
                            for i, (x, y, r, t) in enumerate(S['luci'])]
            meta['buio'] = buio
        elif S.get('grotta'):
            meta['grotta'] = True
        with open(os.path.join(ART, nome + '.json'), 'w') as f:
            json.dump(meta, f, indent=1, ensure_ascii=False)
        if prove:
            s = Image.fromarray(M).convert('RGBA')
            for pz_ in sorted(pezzi, key=lambda q: q[2]):
                t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
                s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4]))
            lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
            s.alpha_composite(lei.crop((0, 0, 40, 74)), (px - 20, py - 72))
            vv = np.asarray(s.convert('RGB')).copy()
            vv[~ok] = (vv[~ok] * 0.6 + np.array([200, 0, 0]) * 0.4).astype(np.uint8)
            for u in us.values():
                x0, y0, x1, y1 = u['rett']
                vv[y0:y1, x0:x1] = (vv[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
            Image.fromarray(vv).save(os.path.join(prove, nome + '.png'))
        print(nome, (W, H), 'pezzi', len(pezzi), 'passi', int(ok.sum()), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
        for k, u in us.items():
            uscite[(nome, k)] = u
    coll = {}
    for a, b in legami:
        for da, a_ in ((a, b), (b, a)):
            u, v = uscite[da], uscite[a_]
            coll.setdefault(da[0], []).append({'rett': u['rett'], 'zona': a_[0], 'entrata': list(v['entrata']),
                                               'verso': v['verso']})
    with open(os.path.join(ART, prefisso + '_collegamenti.json'), 'w') as f:
        json.dump({'_nota': nota + ' Le uscite, aggiunte a quelle di costruisci.py.', 'uscite': coll}, f, indent=1,
                  ensure_ascii=False)
    usati = {}
    for nome, S in stanze.items():
        for num, x, y in S.get('segnaposto', []):
            usati.setdefault(num, S['titolo'])
    lista = [{'numero': n, 'nome': segnaposto[n][1], 'stanza': usati.get(n, ''), 'larghezza': segnaposto[n][2],
              'altezza': segnaposto[n][3], 'dove': segnaposto[n][4]} for n in sorted(segnaposto)]
    with open(os.path.join(ART, prefisso + '_segnaposto.json'), 'w') as f:
        json.dump({'_nota': nota + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    costruisci(STANZE, LEGAMI, SEGNAPOSTO, MATERIALI, 'squarcio', NOTA, 'pezzi/squarcio/segnaposto/', prove)


if __name__ == '__main__':
    main()
