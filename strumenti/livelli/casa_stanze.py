# Il resto della grande casa (dicembre 2026). Bru: "Puoi creare il tutto e mettere dei placeholder nei punti dove ti
# serve qualcosa? Poi mi fai una lista degli elementi e te li procuro".
#
#   /usr/bin/python3 -I strumenti/livelli/casa_stanze.py [cartella_anteprime]      (dai pezzi gia' scritti, 20 s)
#
# Le stanze sono composte come l'atrio (casa_interni.py), coi pezzi dei fogli di Bru alla scala di Lei: il pavimento a
# caselle, la parete di fondo (cornice, listello, damascato, boiserie, qualche strappo), i muri ai lati e davanti visti
# dall'alto come fasce di legno scuro, coi varchi dove si passa; sulla parete finestre, quadri, specchi e porte (nella
# mappa); in piedi i mobili (pezzi, ordinati per il piede, con un ostacolo ai piedi). Dove manca un elemento c'e' un
# segnaposto numerato (SEGNAPOSTO: il numero della lista per Bru, la misura che avra' il pezzo): un blocco piatto con
# l'orlo tratteggiato e il nome, in piedi (pezzo, ostacolo come il mobile vero), sulla parete o per terra (nella mappa).
# Scrive le mappe, i passi, i pezzi e i json delle stanze, le uscite (casa_collegamenti.json, lette da costruisci.py)
# e la lista dei segnaposto (casa_segnaposto.json). Poi notte.py --zona per ognuna (la luna dalle finestre).
#
# La pianta (piano terra): l'atrio (casa_interni.py) a destra e' aperto sul salotto, il salotto sulla biblioteca. A
# sinistra dell'atrio i corridoi di Bru (casa_corridoi.py): la porta intagliata di casa_porta porta nella sala da
# pranzo e, oltre l'arco in fondo, in cucina (il disegno di Bru, casa_cucina.py), che dal lato destro va al piano di
# sopra (Bru, 28 dicembre 2026: "alla cucina si accede dalla grande porta di legno nel corridoio").
# Piano di sopra (Bru, 30 dicembre 2026): la sala con la rampa a due braccia; dalla porta a sinistra un corridoio che va
# a sinistra (la stanza dei peluche, il bagno), da quella a destra un corridoio verso destra (la camera dei genitori col
# suo bagno, il ripostiglio) che in fondo sale in soffitta.
import importlib
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_cucina as cu          # noqa: E402
import casa_scale as cs           # noqa: E402
import casa_interni as ci         # noqa: E402

ART = ci.ART
CART = ci.CART
SEGNA = 'pezzi/casa/segnaposto/'
NOTA = 'Scritto da strumenti/livelli/casa_stanze.py: non toccare a mano.'

# I segnaposto: numero -> (nome breve sul blocco, descrizione per la lista, larghezza e altezza del pezzo sullo schermo
# (px, la scala di Lei: 1 m = 45 px, Lei alta 73), dove sta: 'in_piedi', 'muro' o 'terra')
SEGNAPOSTO = {
    1: ('DIVANO', 'divano coperto da un telo bianco impolverato', 130, 62, 'in_piedi'),
    2: ('POLTRONA', 'poltrona coperta da un telo', 56, 62, 'in_piedi'),
    3: ('PIANOFORTE', 'pianoforte a coda coperto da un telo (si vede una gamba)', 150, 96, 'in_piedi'),
    4: ('TAVOLINO', 'tavolino basso da salotto', 72, 36, 'in_piedi'),
    5: ('CREDENZA', 'credenza bassa con ante e cassetti', 132, 76, 'in_piedi'),
    6: ('VETRINA', 'vetrina alta con piatti e bicchieri', 72, 112, 'in_piedi'),
    7: ('CUCINA', 'cucina a legna di ghisa con la cappa (contro il muro)', 132, 118, 'in_piedi'),
    8: ('DISPENSA', 'dispensa con barattoli, sacchi e bottiglie', 92, 106, 'in_piedi'),
    9: ('LAVELLO', 'lavello di pietra con la pompa a mano', 82, 62, 'in_piedi'),
    10: ('TAVOLO', 'tavolo da lavoro di legno grezzo', 122, 60, 'in_piedi'),
    11: ('BOTTI', 'botti e casse impilate', 62, 52, 'in_piedi'),
    12: ('PENTOLE', 'pentole e mestoli appesi al muro', 100, 40, 'muro'),
    13: ('SCRIVANIA', 'scrivania con libri, carte e calamaio', 122, 70, 'in_piedi'),
    14: ('POLTRONA', 'poltrona di velluto da lettura', 56, 62, 'in_piedi'),
    15: ('MAPPAMONDO', 'mappamondo sul suo piede', 40, 56, 'in_piedi'),
    16: ('SCALA', 'scala a pioli da biblioteca, appoggiata alla libreria', 40, 112, 'in_piedi'),
    19: ('COMODINO', 'comodino', 32, 40, 'in_piedi'),
    20: ('TOELETTA', 'toeletta con lo specchio', 82, 96, 'in_piedi'),
    21: ('PARAVENTO', 'paravento di stoffa', 92, 110, 'in_piedi'),
    26: ('VASCA', 'vasca da bagno coi piedi', 122, 66, 'in_piedi'),
    27: ('LAVABO', 'lavabo con la brocca', 52, 76, 'in_piedi'),
    28: ('GABINETTO', 'gabinetto antico con la cassetta', 42, 56, 'in_piedi'),
    29: ('ASCIUGAMANI', 'portasciugamani', 42, 76, 'in_piedi'),
}
STANZE_SP = {1: 'salotto', 2: 'salotto', 3: 'salotto', 4: 'salotto', 5: 'sala da pranzo', 6: 'sala da pranzo',
             7: 'cucina', 8: 'cucina', 9: 'cucina', 10: 'cucina', 11: 'cucina', 12: 'cucina', 13: 'biblioteca',
             14: 'biblioteca', 15: 'biblioteca', 16: 'biblioteca', 19: 'camera', 20: 'camera', 21: 'camera',
             26: 'bagni', 27: 'bagni', 28: 'bagni', 29: 'bagno'}

# I colori dei segnaposto: chiari abbastanza da leggersi anche sotto la notte
SP_DAVANTI, SP_SOPRA, SP_ORLO, SP_SCRITTA = (104, 96, 126), (134, 126, 156), (218, 212, 232), (255, 255, 255)
SP_TERRA = (88, 82, 108)

# Le stanze. Misure in px della mappa; 'muro' la riga dove la parete di fondo tocca il pavimento; 'lato' da
# dove possono stare gli strappi della carta (i muri attorno: casa_interni.MURI, 54). 'varchi': dove si passa ('sinistra'/'destra': righe aperte nel muro; 'sotto': colonne
# aperte nel muro davanti). 'porte': sulla parete di fondo (nome, centro, chiave per le uscite). 'sul_muro': nome,
# centro, cima. 'in_piedi': nome, piede x, piede y, (largo, fondo) dell'ostacolo. 'appesi': lampadari: nome, x, y del
# fondo sullo schermo, y del piede (per l'ordine). 'segnaposto': numero, piede x, piede y (in piedi), o il riquadro
# in alto a sinistra (muro e terra). 'buchi': i buchi nel pavimento (nella mappa, non si calpestano).
STANZE = {
    'casa_salotto': {
        'titolo': 'Il salotto', 'W': 1024, 'H': 640, 'muro': 240, 'lato': 22, 'seme': 31, 'chiaro': 1.35,
        'pavimento': 'parquet', 'carta': 'carta_cella_verde', 'strappi': 6,
        'varchi': {'sinistra': (240, 540), 'destra': (240, 540)},
        'sul_muro': [('finestra_viola', 132, 44), ('specchio', 300, 74), ('quadro_famiglia', 724, 80),
                     ('finestra_viola', 892, 44)],
        'camino': ('camino', 512, 22, 'ritratto_signore'),
        # i mobili storti di Bru (casa_mobili.py): il divano davanti al camino fra le due poltrone, il pianoforte, il pendolo
        'in_piedi': [('vaso_2', 66, 292, (24, 10)), ('vaso', 958, 292, (30, 10)),
                     ('sedia_dondolo', 404, 318, (38, 12)),
                     ('divano_righe', 512, 408, (118, 20)), ('poltrona_righe', 416, 424, (32, 12)),
                     ('poltrona_righe', 608, 424, (32, 12)), ('pianoforte', 808, 268, (88, 24)),
                     ('pendolo_onda', 216, 262, (32, 12))],
        'segnaposto': [(4, 512, 470)],
        'partenza': (100, 400), 'verso': (1, 0),
    },
    # dalla porta intagliata di casa_porta; in fondo, oltre l'arco, la cucina. I pezzi sono di casa_pranzo.py
    'casa_sala_pranzo': {
        'titolo': 'La sala da pranzo', 'W': 1030, 'H': 640, 'muro': 240, 'lato': 22, 'seme': 41,
        'pavimento': 'lastre', 'carta': 'carta_damasco', 'carta_muro': 'carta_damasco_muro', 'strappi': 0,
        'varchi': {'sotto': (479, 551)},
        # l'arco (piede, x, dove porta) e la passatoia che ci passa sotto: quella che entra nella cucina
        'arco': ('arco', 515, 'cucina', 'passatoia_cucina'),
        # niente finestre (Bru, v220): i quadri, e uno specchio sopra ogni credenza alta
        'sul_muro': [('quadro_uomo', 152, 78), ('specchio', 228, 66), ('quadro_vecchia', 302, 78),
                     ('quadro_ragazza', 728, 78), ('specchio', 802, 58), ('quadro_famiglia', 878, 78)],
        'in_piedi': [('tavolata', 515, 474, (640, 78)),
                     *[('sedia_fondo_%s' % n, x, 396, (20, 14)) for n, x in (
                         ('1', 235), ('2', 315), ('1', 395), ('3', 475), ('3_specchio', 555), ('1_specchio', 635),
                         ('1_specchio', 795))],
                     *[('sedia_spalle_%s' % n, x, y, (26, 12)) for n, x, y in (
                         ('1_specchio', 236, 488), ('2_specchio', 316, 490), ('1_specchio', 395, 487),
                         ('1_specchio', 476, 489), ('1', 555, 488), ('2', 634, 490), ('1', 722, 506), ('1', 794, 488))],
                     ('credenza', 152, 262, (58, 16)), ('vetrina_piatti', 228, 262, (62, 18)), ('vaso', 302, 262, (30, 10)),
                     ('pendolo', 728, 262, (34, 14)), ('vetrina_piatti_2', 802, 262, (58, 18)),
                     ('credenza_specchio', 878, 262, (58, 16)),
                     ('pianta_secca', 82, 274, (26, 10)), ('vaso_2', 944, 266, (24, 10)),
                     ('pianta_secca', 946, 566, (26, 10)), ('vaso_2', 84, 566, (24, 10)),
                     # l'armatura di ferro nero con lo spadone (casa_armature.py) ai lati dell'arco, girate verso il varco
                     ('armatura_ferro_spada_dx', 428, 262, (26, 10)), ('armatura_ferro_spada_sx', 602, 262, (26, 10))],
        'appesi': [('lampadario_catena', 372, 196, 446), ('lampadario_catena', 658, 196, 446)],
        'ombre': [(202, 398, 828, 476)],
        # la tavolata (la pianta per terra e l'altezza): le candele accese (fiamme_spettro.py, notte.py) le illuminano il
        # piano, il davanti resta in ombra e per terra fa ombra
        'cose': [([(203, 397), (827, 397), (835, 474), (195, 474)], 31)], 'chiaro': 0.72,
        'partenza': (515, 590), 'verso': (0, -1),
    },
    # la cucina e' il disegno di Bru (casa_cucina.py): di qui solo le sue uscite
    'casa_cucina': {'disegno': cu.VARCHI},
    # dai disegni di Bru (casa_scale.py): dall'atrio a destra lo scalone, oltre la porta il ballatoio, oltre l'altra porta
    # il corridoio di legno che va a sinistra
    'casa_scalone': {'disegno': cs.STANZE['casa_scalone']['uscite']},
    'casa_ballatoio': {'disegno': cs.STANZE['casa_ballatoio']['uscite']},
    'casa_corridoio_alto': {'disegno': cs.STANZE['casa_corridoio_alto']['uscite']},
    'casa_biblioteca': {
        'titolo': 'La biblioteca', 'W': 1024, 'H': 640, 'muro': 240, 'lato': 22, 'seme': 101, 'chiaro': 1.35,
        'pavimento': 'parquet', 'carta': 'carta_cella_verde', 'strappi': 5,
        'varchi': {'sinistra': (240, 540), 'destra': (240, 540)},
        'sul_muro': [('finestra_viola', 512, 44)],
        'in_piedi': [('libreria', 84, 250, (54, 12)), ('libreria_2', 142, 250, (54, 12)),
                     ('libreria_vecchia', 204, 252, (60, 12)), ('libreria', 266, 250, (54, 12)),
                     ('libreria_2', 324, 250, (54, 12)), ('libreria_2', 700, 250, (54, 12)),
                     ('libreria', 758, 250, (54, 12)), ('libreria_vecchia', 820, 252, (60, 12)),
                     ('libreria_2', 882, 250, (54, 12)), ('libreria', 940, 250, (54, 12)),
                     ('libri', 300, 540, (26, 8)), ('libri', 760, 520, (26, 8)), ('libri', 680, 300, (26, 8)),
                     ('dormeuse', 300, 440, (74, 14)), ('mappamondo', 640, 436, (34, 12)),
                     # lo scrittoio con la poltrona dietro, le due librerie a giorno (casa_mobili.py)
                     ('poltrona_righe', 512, 424, (30, 10)), ('scrittoio_onda', 512, 456, (62, 22)),
                     ('libreria_onda', 375, 252, (44, 12)), ('libreria_onda', 648, 252, (44, 12)),
                     # le due statue di Bru (casa_armature.py) ai lati della finestra
                     ('statua_stella', 424, 262, (40, 12)), ('statua_anelli', 600, 262, (38, 12))],
        'appesi': [('lampadario_2', 512, 330, 421)],
        'partenza': (100, 400), 'verso': (1, 0),
    },
    # Bru (31 dicembre): "nel piano terra oltre le scale che portano su, continuando a destra dobbiamo finire in un altro
    # corridoio che pero' porta fuori in un grande giardino con piscina": una galleria di statue con le finestre ad arco; in
    # fondo, in basso, l'uscita (casa_giardino.py), da cui entra la luce della notte
    'casa_corridoio_giardino': {
        'titolo': 'La galleria sul giardino', 'W': 1440, 'H': 540, 'muro': 224, 'lato': 22, 'seme': 173, 'chiaro': 1.12,
        'pavimento': 'lastre', 'carta': 'carta_cella_verde', 'strappi': 5,
        'varchi': {'sinistra': (224, 474), 'sotto': (1248, 1344)},
        'corsia': (0, 1180, 352), 'fuori': [(1254, 1338, 0.75)],
        'sul_muro': [('finestra_viola', x, 40) for x in (150, 390, 630, 870, 1110, 1290)],
        'in_piedi': [('pezzi/casa/statua_donna.png', 270, 242, (40, 12)), ('pezzi/casa/statua_uomo.png', 510, 242, (40, 12)),
                     ('pezzi/casa/statua_donna.png', 750, 242, (40, 12)), ('pezzi/casa/statua_uomo.png', 990, 242, (40, 12)),
                     ('colonna', 1210, 240, (34, 12)), ('colonna', 1364, 240, (34, 12)),
                     ('dormeuse', 390, 458, (74, 14)), ('pianta_secca', 250, 470, (26, 10)), ('pianta_secca', 536, 470, (26, 10)),
                     ('vaso', 1196, 470, (30, 10)), ('pianta_secca', 850, 470, (26, 10)), ('sedia_spalle_1', 950, 462, (24, 10))],
        'partenza': (100, 400), 'verso': (1, 0),
    },
    # di sopra (30 dicembre 2026, Bru): la sala con la rampa (casa_rampa.py), i due corridoi dietro le porte delle balconate
    # (casa_corridoi_sopra.py), la stanza dei peluche (casa_peluche.py), la soffitta (casa_soffitta.py)
    'casa_piano_sopra': {'disegno': ('casa_rampa', lambda m: cs.STANZE['casa_piano_sopra']['uscite'])},
    'casa_corridoio_sx': {'disegno': ('casa_corridoi_sopra', lambda m: m.uscite('casa_corridoio_sx'))},
    'casa_corridoio_dx': {'disegno': ('casa_corridoi_sopra', lambda m: m.uscite('casa_corridoio_dx'))},
    'casa_peluche': {'disegno': ('casa_peluche', lambda m: m.USCITE)},
    'casa_soffitta': {'disegno': ('casa_soffitta', lambda m: m.USCITE)},
    'casa_camera': {
        'titolo': 'La camera dei genitori', 'W': 896, 'H': 576, 'muro': 220, 'lato': 22, 'seme': 71, 'chiaro': 1.4,
        'pavimento': 'parquet', 'carta': 'carta_cella', 'strappi': 7,
        'varchi': {'sotto': (416, 480)},
        'porte': [('porta_arco', 286, 'bagno')],                       # il loro bagno
        'sul_muro': [('finestra_viola', 140, 40), ('ritratto_signore', 448, 24), ('specchio', 640, 80),
                     ('finestra_viola', 756, 40)],
        'in_piedi': [('letto_grande', 448, 336, (112, 114)), ('armadio_onda', 84, 262, (86, 22)), ('baule', 448, 380, (46, 10)),
                     ('tavolino_lume', 366, 250, (22, 8)), ('comodino_onda', 532, 252, (36, 10)),
                     ('pianta_secca', 820, 292, (26, 10))],
        'segnaposto': [(20, 652, 266), (21, 780, 430)],
        'partenza': (448, 520), 'verso': (0, -1),
    },
    'casa_bagno': {
        'titolo': 'Il bagno', 'W': 768, 'H': 544, 'muro': 220, 'lato': 22, 'seme': 91,
        'pavimento': 'caselle', 'carta': 'carta_cella_verde', 'strappi': 9,
        'varchi': {'sotto': (352, 416)},
        'sul_muro': [('finestra_viola', 130, 40), ('specchio', 520, 76)],
        'in_piedi': [('vaso_2', 698, 470, (24, 10))],
        'segnaposto': [(26, 300, 300), (27, 520, 262), (28, 640, 262), (29, 86, 262)],
        'partenza': (384, 480), 'verso': (0, -1),
    },
    # 'tela': la stanza e' piu' piccola della finestra del gioco, attorno il buio della casa
    'casa_bagno_genitori': {
        'titolo': 'Il bagno dei genitori', 'W': 560, 'H': 496, 'muro': 220, 'lato': 22, 'seme': 97, 'tela': (1024, 640),
        'pavimento': 'caselle', 'carta': 'carta_cella', 'strappi': 5,
        'varchi': {'sotto': (248, 312)},
        'sul_muro': [('finestra_viola', 280, 40), ('specchio', 440, 76)],
        'in_piedi': [('vaso', 478, 420, (24, 10))],
        'segnaposto': [(26, 142, 300), (27, 440, 262), (28, 360, 262)],
        'partenza': (280, 430), 'verso': (0, -1),
    },
    'casa_ripostiglio': {
        'titolo': 'Il ripostiglio', 'W': 432, 'H': 432, 'muro': 200, 'lato': 22, 'seme': 103, 'tela': (1024, 640), 'chiaro': 1.25,
        'pavimento': 'parquet', 'rotte': 0.12, 'carta': 'carta_cella', 'strappi': 4,
        'varchi': {'sotto': (184, 248)},
        'sul_muro': [('quadro_vecchia', 210, 84)],
        'in_piedi': [('libreria_vecchia', 100, 216, (52, 12)), ('pezzi/casa/soffitta/casse.png', 296, 262, (120, 30)),
                     ('baule', 190, 222, (46, 10)), ('pezzi/casa/peluche/telo_sgabello.png', 102, 352, (46, 20)),
                     ('libri', 146, 236, (24, 8)), ('gabbia', 346, 340, (24, 8))],
        'partenza': (216, 372), 'verso': (0, -1),
    },
    # a sinistra della scala col bivio (31 dicembre 2026, Bru: "fai il corridoio di destra che avra' una porta che porta alla
    # stanza della vecchia, qui c'e' una scrivania con un libro, il suo letto di lusso il suo bagno personale e librerie"): il
    # corridoio e' in casa_corridoi_sopra.py, dove finisce crollato in casa_crollo.py, i mobili nuovi in casa_vecchia.py.
    # 'libro': si legge come il diario della cantina; il testo lo scrivera' Bru
    'casa_corridoio_vecchia': {'disegno': ('casa_corridoi_sopra', lambda m: m.uscite('casa_corridoio_vecchia'))},
    'casa_crollo': {'disegno': ('casa_crollo', lambda m: m.USCITE)},
    'casa_vecchia': {
        'titolo': 'La stanza della vecchia', 'W': 1120, 'H': 600, 'muro': 240, 'lato': 22, 'seme': 151, 'chiaro': 1.3,
        'pavimento': 'parquet', 'rotte': 0.03, 'carta': 'carta_vecchia', 'carta_muro': 'carta_vecchia_muro', 'strappi': 0,
        'varchi': {'sotto': (508, 572)}, 'legno_sano': True,
        'porte': [('porta_arco', 1024, 'bagno')],                      # il suo bagno
        'tappeti': [('tappeto_vecchia', 397, 352)],
        'sul_muro': [('finestra_viola', 392, 44), ('finestra_viola', 688, 44)],
        'camino': ('camino', 540, 22, 'ritratto_vecchia'),
        'in_piedi': [('libreria', 84, 250, (54, 12)), ('libreria_2', 141, 250, (54, 12)), ('libreria', 198, 250, (54, 12)),
                     ('libreria_2', 255, 250, (54, 12)), ('libreria', 312, 250, (54, 12)),
                     ('letto_vecchia', 836, 352, (142, 118)), ('tavolino_lume', 744, 258, (22, 8)), ('tavolino_lume', 928, 258, (22, 8)),
                     ('baule', 836, 392, (46, 10)), ('pendolo', 964, 258, (34, 12)),
                     ('scrittoio', 196, 420, (96, 26)), ('sedia_spalle_2', 200, 440, (24, 10)), ('mappamondo', 96, 432, (34, 12)),
                     ('libri', 290, 300, (26, 8)), ('libri', 118, 520, (26, 8)),
                     ('dormeuse', 486, 452, (74, 14)), ('tavolino_lume', 566, 448, (22, 8)), ('sedia_dondolo', 640, 330, (38, 12)),
                     ('statua_stella', 446, 262, (38, 12)), ('statua_anelli', 634, 262, (38, 12)),
                     ('pianta_secca', 1040, 512, (26, 10)), ('vaso', 1040, 400, (30, 10))],
        'appesi': [('lampadario_catena', 196, 196, 470), ('lampadario_catena', 700, 196, 470)],
        'libro': {'zona': [140, 420, 252, 456], 'testo': ['Qui il testo del libro.']},
        'partenza': (540, 550), 'verso': (0, -1),
    },
    'casa_bagno_vecchia': {
        'titolo': 'Il bagno della vecchia', 'W': 624, 'H': 496, 'muro': 220, 'lato': 22, 'seme': 157, 'tela': (1024, 640), 'chiaro': 1.1,
        'pavimento': 'caselle', 'carta': 'carta_vecchia', 'strappi': 0,
        'varchi': {'sotto': (280, 344)}, 'legno_sano': True,
        'sul_muro': [('finestra_viola', 312, 34), ('specchio', 486, 74), ('quadro_vecchia', 132, 78)],
        'in_piedi': [('vaso', 540, 420, (24, 10)), ('vaso_2', 90, 440, (24, 10)), ('pianta_secca', 90, 268, (26, 10))],
        'segnaposto': [(26, 200, 320), (27, 486, 262), (28, 400, 262)],
        'partenza': (312, 430), 'verso': (0, -1),
    },
    # dietro la porta nascosta sotto la scala col bivio (Bru: "poi dentro c'e' l'interno di un ascensore che porta alla
    # cantina"): una cabina di legno con lo specchio; 'ante': le due ante che chiudono l'apertura in basso (la pagina le fa
    # scorrere e fa il viaggio, vedi ASCENSORE in modello.html)
    'casa_ascensore': {
        'titolo': "L'ascensore", 'W': 252, 'H': 304, 'muro': 150, 'lato': 22, 'seme': 131, 'tela': (1024, 640), 'chiaro': 1.75,
        'pavimento': 'parquet', 'rotte': 0.0, 'carta': 'carta_cella', 'strappi': 0,
        'varchi': {'sotto': (96, 156)}, 'ante': True,
        'sul_muro': [('specchio', 126, 46)], 'legno_sano': True,
        'in_piedi': [('candelabro', 74, 166, (22, 8)), ('candelabro', 178, 166, (22, 8))],
        'partenza': (126, 214), 'verso': (0, 1),
    },
    'casa_giardino': {'disegno': ('casa_giardino', lambda m: m.USCITE)},
    'casa_cantina': {'disegno': ('casa_cantina', lambda m: m.USCITE)},
    'casa_cantina_sotto': {'disegno': ('casa_cantina_sotto', lambda m: m.USCITE)},
    # sotto la botola della stanza dei peluche: la lunga scala, la stanza di studio, il cammino, l'altare
    'casa_discesa': {'disegno': ('casa_discesa', lambda m: m.USCITE)},
    'casa_studio': {'disegno': ('casa_studio', lambda m: m.USCITE)},
    'casa_tunnel': {'disegno': ('casa_tunnel', lambda m: m.USCITE)},
    'casa_altare': {'disegno': ('casa_altare', lambda m: m.USCITE)},
}

# Le uscite fra le stanze: (zona, varco o porta) <-> (zona, varco o porta). Le porte per chiave ('cucina', 'camera'),
# la scala della cucina 'su'; casa_porta e' un disegno di Bru (casa_corridoi.py): la sua porta intagliata e' a mano
LEGAMI = [(('casa_atrio', 'destra'), ('casa_scalone', 'sinistra')),
          (('casa_scalone', 'destra'), ('casa_salotto', 'sinistra')),
          (('casa_scalone', 'porta'), ('casa_ballatoio', 'sotto')),
          (('casa_ballatoio', 'porta'), ('casa_corridoio_alto', 'sotto')),
          (('casa_corridoio_alto', 'sinistra'), ('casa_piano_sopra', 'destra')),
          (('casa_salotto', 'destra'), ('casa_biblioteca', 'sinistra')),
          (('casa_biblioteca', 'destra'), ('casa_corridoio_giardino', 'sinistra')),
          (('casa_corridoio_giardino', 'sotto'), ('casa_giardino', 'casa')),
          (('casa_porta', 'porta'), ('casa_sala_pranzo', 'sotto')),
          (('casa_sala_pranzo', 'cucina'), ('casa_cucina', 'sotto')),
          (('casa_piano_sopra', 'sinistra'), ('casa_corridoio_vecchia', 'destra')),
          (('casa_corridoio_vecchia', 'vecchia'), ('casa_vecchia', 'sotto')),
          (('casa_vecchia', 'bagno'), ('casa_bagno_vecchia', 'sotto')),
          (('casa_corridoio_vecchia', 'crollo'), ('casa_crollo', 'destra')),
          (('casa_piano_sopra', 'porta_sx'), ('casa_corridoio_sx', 'sotto')),
          (('casa_corridoio_sx', 'peluche'), ('casa_peluche', 'sotto')),
          (('casa_corridoio_sx', 'bagno'), ('casa_bagno', 'sotto')),
          (('casa_piano_sopra', 'porta_dx'), ('casa_corridoio_dx', 'sotto')),
          (('casa_corridoio_dx', 'genitori'), ('casa_camera', 'sotto')),
          (('casa_camera', 'bagno'), ('casa_bagno_genitori', 'sotto')),
          (('casa_corridoio_dx', 'ripostiglio'), ('casa_ripostiglio', 'sotto')),
          (('casa_corridoio_dx', 'soffitta'), ('casa_soffitta', 'sinistra')),
          (('casa_piano_sopra', 'nascosta'), ('casa_ascensore', 'sotto')),
          (('casa_ascensore', 'cantina'), ('casa_cantina', 'ascensore')),
          (('casa_cantina', 'scale'), ('casa_cantina_sotto', 'scale')),
          (('casa_peluche', 'botola'), ('casa_discesa', 'su')),
          (('casa_discesa', 'giu'), ('casa_studio', 'su')),
          (('casa_studio', 'blindata'), ('casa_tunnel', 'inizio')),
          (('casa_tunnel', 'porta'), ('casa_altare', 'porta'))]
# la porta intagliata di casa_porta (nel disegno a 0,72: il rientro davanti alla porta, righe 250-266) e il varco a
# destra dell'atrio (casa_interni.DESTRA_APERTA)
FISSI = {('casa_porta', 'porta'): {'rett': [430, 249, 540, 262], 'entrata': [484, 292], 'verso': [0, 1]},
         ('casa_atrio', 'destra'): {'rett': [1008, 248, 1024, 536], 'entrata': [996, None], 'verso': [-1, 0]}}


def font():
    try:
        return ImageFont.load_default_imagefont()
    except AttributeError:
        return ImageFont.load_default()


def blocco(num, w, h, dove):
    """il segnaposto: un blocco piatto (in piedi: la faccia davanti e quella di sopra piu' chiara), l'orlo
    tratteggiato chiaro, il numero e il nome"""
    nome = SEGNAPOSTO[num][0]
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if dove == 'terra':
        d.rectangle((0, 0, w - 1, h - 1), fill=SP_TERRA + (255,))
    else:
        d.rectangle((0, 0, w - 1, h - 1), fill=SP_DAVANTI + (255,))
        if dove == 'in_piedi':
            t = max(6, min(16, h // 4))
            d.rectangle((0, 0, w - 1, t - 1), fill=SP_SOPRA + (255,))
    for x in range(w):
        if (x // 2) % 2 == 0:
            d.point((x, 0), fill=SP_ORLO + (255,)); d.point((x, h - 1), fill=SP_ORLO + (255,))
    for y in range(h):
        if (y // 2) % 2 == 0:
            d.point((0, y), fill=SP_ORLO + (255,)); d.point((w - 1, y), fill=SP_ORLO + (255,))
    f = font()
    righe = [str(num)]
    if d.textlength(nome, font=f) <= w - 6:
        righe.append(nome)
    alto = 11 * len(righe)
    while len(righe) > 1 and alto > h - 4:
        righe.pop(); alto = 11 * len(righe)
    y = max(2, (h - alto) // 2)
    for r in righe:
        tw = d.textlength(r, font=f)
        d.text(((w - tw) // 2, y), r, font=f, fill=SP_SCRITTA + (255,))
        y += 11
    return np.asarray(im)


def pavimento(M, tipo, el, rng, y0, rotte_f=0.08):
    """il pavimento sotto la parete di fondo, fino al bordo (i muri dei lati ci vanno sopra)"""
    H, W = M.shape[:2]
    lum = np.array([0.3, 0.59, 0.11])
    if tipo == 'assi':
        t = ci._carica(el, 'assi')
        ci._tessera(M, t, 0, y0, W, H)
        return
    s = np.asarray(Image.open(os.path.join(ART, el[tipo]['file'])).convert('RGB'))
    c = el[tipo]; L = c['lato']; P = c['passo']
    tutte = [s[:, k * L:(k + 1) * L] for k in range(s.shape[1] // L)]
    pix = s.reshape(-1, 3)
    M[y0:] = pix[np.argsort(pix @ lum)[len(pix) // 40]]           # la fuga: fra i toni piu' scuri
    for j in range((H - y0) // P + 1):
        for i in range(W // P + 1):
            if tipo == 'caselle':
                q = tutte[:c['bianche']] if (i + j) % 2 == 0 else tutte[c['bianche']:]
                t = q[rng.integers(len(q))]
            elif tipo == 'lastre':
                q = tutte[c['pulite']:] if rng.random() < 0.3 else tutte[:c['pulite']]
                t = np.rot90(q[rng.integers(len(q))], rng.integers(4))
            elif tipo == 'parquet':                # le caselle sane quasi sempre, ogni tanto una rotta
                lum_ = np.array([(q @ lum < 45).mean() for q in tutte])
                sane, rotte = [q for q, d in zip(tutte, lum_) if d < 0.06], [q for q, d in zip(tutte, lum_) if d >= 0.06]
                q = rotte if rng.random() < rotte_f else sane
                t = np.rot90(q[rng.integers(len(q))], rng.integers(4))
            else:
                t = np.rot90(tutte[rng.integers(len(tutte))], rng.integers(4))
            x, y = i * P + (P - L) // 2, y0 + j * P + (P - L) // 2
            M[y:y + L, x:x + L] = t[:max(0, min(L, H - y)), :max(0, min(L, W - x))]


def parete(M, S, el, rng):
    """la parete di fondo come nell'atrio: cornice, listello, damascato, listello, boiserie, strappi"""
    W, muro, lato = S['W'], S['muro'], S['lato']
    cella = ci._carica(el, S['carta'])[..., :3]
    la, lb = ci._carica(el, 'listello_alto')[..., :3], ci._carica(el, 'listello')[..., :3]
    bois, bois_v = ci._carica(el, 'boiserie')[..., :3], ci._carica(el, 'boiserie_viola')[..., :3]
    hb = bois.shape[0]
    y_la, y_lb = ci.CORNICE, muro - hb - lb.shape[0]
    for x in range(0, W, la.shape[1]):
        M[y_la:y_la + la.shape[0], x:x + la.shape[1]] = la[:, :W - x]
        M[y_lb:y_lb + lb.shape[0], x:x + lb.shape[1]] = lb[:, :W - x]
    y0c = y_la + la.shape[0]
    ch, cw = cella.shape[:2]
    for y in range(y0c, y_lb, ch):
        for x in range(0, W, cw):
            M[y:min(y_lb, y + ch), x:x + cw] = cella[:min(ch, y_lb - y), :W - x]
    if S.get('carta_muro'):
        c = ci._carica(el, S['carta_muro'])[..., :3]
        assert c.shape[:2] == (y_lb - y0c, W), (c.shape, y_lb - y0c, W)
        M[y0c:y_lb] = c
    for x in range(0, W, bois.shape[1]):
        t = bois_v if rng.random() < 0.3 and not S.get('legno_sano') else bois
        M[muro - hb:muro, x:x + t.shape[1]] = t[:, :W - x]
    strappi = sorted(k for k in el if k.startswith('strappo_'))
    for k in range(S['strappi']):
        t = ci._carica(el, strappi[rng.integers(len(strappi))])
        if rng.random() < 0.5: t = t[:, ::-1]
        x = int(rng.integers(lato, W - lato - t.shape[1]))
        y = int(rng.integers(y0c, max(y0c + 1, y_lb - t.shape[0] + 1)))
        ci._metti(M, t, x, y)
    legno = bois.reshape(-1, 3)
    ll = legno @ np.array([0.3, 0.59, 0.11])
    toni = [legno[np.argsort(ll)[int(len(ll) * f)]] for f in (0.04, 0.3, 0.7)]
    scuro, medio, chiaro = toni
    M[:ci.CORNICE] = medio
    M[ci.CORNICE - 3:ci.CORNICE - 1] = chiaro
    M[ci.CORNICE - 1] = scuro
    M[:4] = scuro
    return toni


def ante_ascensore(el, varco, H):
    """le due ante dell'ascensore, chiuse: un pannello della boiserie per anta, visto dall'alto come i muri, col filo
    d'ottone dove si toccano (pezzi/casa/ascensore/ante.png)"""
    b = ci._carica(el, 'boiserie')[..., :3]
    w, h = varco[1] - varco[0], ci.MURI
    q = np.zeros((h, w, 4), np.uint8); q[..., 3] = 255
    m = w // 2
    q[:, :m, :3], q[:, m:, :3] = b[64 - h:64, 0:m], b[64 - h:64, 79 - m:79]
    for x, c in ((m - 2, (150, 112, 54)), (m - 1, (38, 26, 18)), (m, (196, 154, 82)), (m + 1, (116, 84, 40)), (0, (46, 32, 22)), (w - 1, (46, 32, 22))):
        q[:, x, :3] = c
    q[0, :, :3] = (46, 32, 22)
    f = 'pezzi/casa/ascensore/ante.png'
    os.makedirs(os.path.dirname(os.path.join(ART, f)), exist_ok=True)
    Image.fromarray(q).save(os.path.join(ART, f))
    return {'file': f, 'x': varco[0], 'y': H - h, 'w': w, 'h': h}


def stanza(nome, S, el, prove=None):
    W, H, muro, lato = S['W'], S['H'], S['muro'], ci.MURI
    rng = np.random.default_rng(S['seme'])
    M = np.zeros((H, W, 3), np.uint8)
    pavimento(M, S['pavimento'], el, rng, muro, S.get('rotte', 0.08))
    if S.get('passatoia'):                       # la passatoia dalla porta in basso alla parete
        p = ci._carica(el, S['passatoia'])
        mezzo = p[16:-16]
        y, k = muro, 0
        while y < H:
            q = mezzo if k % 2 == 0 else mezzo[::-1]
            ci._metti(M, q, W // 2 - q.shape[1] // 2, y)
            y += q.shape[0]; k += 1
    if S.get('corsia'):                          # la passatoia lungo tutto il corridoio, da x0 al suo capo strappato
        x0, x1, y = S['corsia']
        p = ci._carica(el, S.get('corsia_pezzo', 'passatoia'))
        capo, oriz = np.rot90(p, -1)[:, ::-1][:, -90:], np.rot90(p[16:-16], -1)
        x, k = x0, 0
        while x < x1 - 90:
            q = (oriz if k % 2 == 0 else oriz[:, ::-1])[:, :x1 - 90 - x]
            ci._metti(M, q, x, y - q.shape[0] // 2)
            x += q.shape[1]; k += 1
        ci._metti(M, capo, x1 - 90, y - capo.shape[0] // 2)
    if S.get('coda'):                            # la coda della passatoia dell'atrio, col suo capo strappato
        q = np.rot90(ci._carica(el, 'passatoia'), -1)[:, ::-1][:, -S['coda']:]
        ci._metti(M, q, 0, ci.RACCORDO - q.shape[0] // 2)
    for nome_p, x, y in S.get('tappeti', []):    # per terra, con l'ombra sottile del bordo
        t = ci._carica(el, nome_p)
        h_, w_ = t.shape[:2]
        for x0, y0, x1, y1 in ((x + 2, y + h_, x + w_ + 2, y + h_ + 2), (x + w_, y + 2, x + w_ + 2, y + h_)):
            M[y0:y1, x0:x1] = (M[y0:y1, x0:x1] * 0.5).astype(np.uint8)
        ci._metti(M, t, x, y)
    toni = parete(M, S, el, rng)
    finestre, pezzi, ostacoli, uscite = [], [], [], {}
    ok = np.zeros((H, W), bool)
    ok[muro + 8:H - lato - 2, lato + 4:W - lato - 4] = True
    v = S.get('varchi', {})
    if 'sinistra' in v:
        ok[muro + 8:v['sinistra'][1] - 4, :lato + 4] = True
        uscite['sinistra'] = {'rett': [0, muro + 8, 16, v['sinistra'][1] - 4], 'entrata': [28, None],
                              'verso': [1, 0]}
    if 'destra' in v:
        ok[muro + 8:v['destra'][1] - 4, W - lato - 4:] = True
        uscite['destra'] = {'rett': [W - 16, muro + 8, W, v['destra'][1] - 4], 'entrata': [W - 28, None],
                            'verso': [-1, 0]}
    if 'sotto' in v:
        p0, p1 = v['sotto']
        ok[H - lato - 4:, p0 + 6:p1 - 6] = True
        uscite['sotto'] = {'rett': [p0 + 6, H - 12, p1 - 6, H], 'entrata': [(p0 + p1) // 2, H - 44],
                           'verso': [0, -1]}
    for nome_p, x, y in S.get('sul_muro', []):
        t = ci._carica(el, nome_p)
        ci._metti(M, t, x - t.shape[1] // 2, y)
        if nome_p.startswith('finestra'):
            finestre.append([el[nome_p]['file'], x - t.shape[1] // 2, y])
    for nome_p, x, chiave in S.get('porte', []):  # sulla parete di fondo, il piede sulla riga del pavimento
        t = ci._carica(el, nome_p)
        ci._metti(M, t, x - t.shape[1] // 2, muro - t.shape[0])
        ok[muro:muro + 8, x - 20:x + 20] = True
        uscite[chiave] = {'rett': [x - 18, muro, x + 18, muro + 10], 'entrata': [x, muro + 34], 'verso': [0, 1]}
    if S.get('arco'):                            # un arco nella parete di fondo, sopra la passatoia: di la' si vede il
        na, xa, chiave, guida = S['arco']        # pavimento dell'altra stanza, poi il buio (notte.py, 'fondi')
        a = el[na]
        x0, xs0, xs1 = xa - a['w'] // 2, xa - 37, xa + 37
        g = ci._carica(el, guida)
        n = g.shape[0]
        ci._metti(M, g, xs0, muro - n)
        # di qua solo la passatoia, senza le piastrelle: tratti di 75 righe (i capi senza strappi: combaciano anche
        # specchiati), chi con gli strappi del disegno e chi col viola sano
        g = g[::-1, 5:-4][:75, :, :]
        sana = g.copy(); sana[:, 14:-14, :3] = g[66, 24, :3]
        meta = g.copy(); meta[30:, 14:-14] = sana[30:, 14:-14]
        for k, y in enumerate(range(muro, H, 75)):
            q = (g, meta, sana, g, sana, meta)[k % 6][::-1 if k % 2 else 1]
            ci._metti(M, q, xs0 + 5, y)
        pezzi.append([a['file'], xa, muro + 7, a['w'] // 2, a['h'] - 1])
        ok[muro + 8:muro + 12, x0:x0 + a['w']] = False
        ok[muro - 26:muro + 12, xs0 + 8:xs1 - 8] = True
        uscite[chiave] = {'rett': [xs0 + 8, muro - 26, xs1 - 8, muro - 12], 'entrata': [xa, muro + 26], 'verso': [0, 1]}
    if S.get('camino'):                          # il camino al centro, il ritratto sopra la cappa
        cn, cx, sporge, rit = S['camino']
        cam = el[cn]
        cy = muro + sporge
        q = ci._carica(el, rit)
        ci._metti(M, q, cx - q.shape[1] // 2, cy - cam['h'] + 1 - 4 - q.shape[0])
        pezzi.append([cam['file'], cx, cy, cam['w'] // 2, cam['h'] - 1])
        ostacoli.append((cx - 70, cy - 10, cx + 70, cy + 3))
    if S.get('scala'):                           # la scala di pietra nella parete: si sale sui gradini
        sc = S['scala']
        t = ci._carica(el, sc['pezzo']).copy()
        h, w = t.shape[:2]
        # dove il pezzo e' vuoto fra i suoi muri, in cima, il buio della tromba delle scale
        vuoto = t[..., 3] == 0
        lab, n = ndimage.label(vuoto)
        bordo = set(np.unique(np.concatenate([lab[:, 0], lab[:, -1], lab[-1]]))) - {0}
        dentro = vuoto & ~np.isin(lab, list(bordo))
        cima = vuoto & (np.arange(h)[:, None] < h // 3) & (np.arange(w)[None, :] > w // 5) & \
            (np.arange(w)[None, :] < w - w // 5)
        buio = t[..., :3][t[..., 3] > 0].reshape(-1, 3)
        buio = buio[np.argsort(buio @ np.array([0.3, 0.59, 0.11]))[0]]
        t[dentro | cima, :3] = buio; t[dentro | cima, 3] = 255
        x0, y0 = sc['x'] - w // 2, muro + sc['sotto'] - h
        ci._metti(M, t, x0, y0)
        g = np.zeros((H, W), np.uint8)
        cv2.fillPoly(g, [np.array([(x0 + a, y0 + b) for a, b in sc['gradini']], np.int32)], 1)
        ok |= g.astype(bool)
        a0, b0, a1, b1 = sc['uscita']
        uscite[sc['chiave']] = {'rett': [x0 + a0, y0 + b0, x0 + a1, y0 + b1],
                                'entrata': [sc['x'], muro + sc['sotto'] + 26], 'verso': [0, 1]}
    for nome_p, x, y in S.get('buchi', []):     # per terra: nella mappa, il buio del buco non si calpesta
        t = ci._carica(el, nome_p)
        x0, y0 = x - t.shape[1] // 2, y - t.shape[0] // 2
        ci._metti(M, t, x0, y0)
        q = t[..., :3].astype(int).sum(2) < 150
        q &= t[..., 3] > 0
        q = ndimage.binary_dilation(q, iterations=5)
        yy, xx = np.nonzero(q)
        ok[np.clip(yy + y0, 0, H - 1), np.clip(xx + x0, 0, W - 1)] = False
    os.makedirs(os.path.join(ART, SEGNA), exist_ok=True)
    elenco = []
    for num, x, y in S.get('segnaposto', []):
        corto, descr, w, h, dove = SEGNAPOSTO[num]
        b = blocco(num, w, h, dove)
        elenco.append(num)
        if dove == 'in_piedi':
            f = SEGNA + 'segnaposto_%02d.png' % num
            Image.fromarray(b).save(os.path.join(ART, f))
            pezzi.append([f, x, y, w // 2, h - 1])
            ostacoli.append((x - w // 2 + 2, y - min(30, max(8, h // 3)), x + w // 2 - 2, y + 3))
        else:                                    # sul muro e per terra: nella mappa (x, y in alto a sinistra)
            ci._metti(M, b, x, y)
    for nome_p, x, y, osta in S.get('in_piedi', []):
        e = el.get(nome_p)
        if e is None:                            # un pezzo di un'altra cartella (casse, teli)
            w_, h_ = Image.open(os.path.join(ART, nome_p)).size
            e = {'file': nome_p, 'w': w_, 'h': h_}
        pezzi.append([e['file'], x, y, e['w'] // 2, e['h'] - 1 + e.get('giu', 0)])
        if osta:
            w_, d_ = osta
            ostacoli.append((x - w_ // 2, y - d_, x + w_ // 2, y + 3))
    for nome_p, x, yb, ypiede in S.get('appesi', []):   # i lampadari: appesi, l'ordine dal punto per terra
        e = el[nome_p]
        pezzi.append([e['file'], x, ypiede, e['w'] // 2, ypiede - (yb - e['h'] + 1)])
    for x0, y0, x1, y1 in S.get('ombre', []):    # sotto i mobili grandi il pavimento e' in ombra (netta, come nei disegni)
        M[y0:y1, x0:x1] = (M[y0:y1, x0:x1] * 0.42).astype(np.uint8)
    ci.muri_carta(M, S.get('varchi', {}), el, S['carta'], toni)
    ante = ante_ascensore(el, S['varchi']['sotto'], H) if S.get('ante') else None
    if ante:                                     # accanto allo specchio i due pulsanti d'ottone (cantina_pezzi.py)
        ci._metti(M, np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/ascensore/pulsanti.png'))), 158, 78)
    for x0, y0, x1, y1 in ostacoli:
        ok[max(0, y0):y1, max(0, x0):x1] = False
    # solo il pavimento raggiungibile dal punto di partenza (niente tasche chiuse fra i mobili)
    lab, n = ndimage.label(ok)
    px, py = S['partenza']
    if lab[py, px]:
        ok = lab == lab[py, px]
    varchi, partenza, stanza_luce = S.get('varchi', {}), list(S['partenza']), None
    if S.get('tela'):                            # attorno il buio (l'uscita in basso resta sul bordo della mappa)
        W2, H2 = S['tela']
        ox, oy = (W2 - W) // 2, (H2 - H) // 2 if ante else H2 - H        # la cabina sta in mezzo: Lei esce fra le ante
        N = np.zeros((H2, W2, 3), np.uint8); N[:] = cs.NERO; N[oy:oy + H, ox:ox + W] = M
        o2 = np.zeros((H2, W2), bool); o2[oy:oy + H, ox:ox + W] = ok
        M, ok = N, o2
        pezzi = [[f, x + ox, y + oy, px_, py_] for f, x, y, px_, py_ in pezzi]
        finestre = [[f, x + ox, y + oy] for f, x, y in finestre]
        for u in uscite.values():
            u['rett'] = [v_ + (ox, oy)[i % 2] for i, v_ in enumerate(u['rett'])]
            u['entrata'] = [v_ if v_ is None else v_ + d_ for v_, d_ in zip(u['entrata'], (ox, oy))]
        varchi = {k: [a + ox, b + ox] if k == 'sotto' else [a + oy, b + oy] for k, (a, b) in varchi.items()}
        stanza_luce = [ox + ci.MURI, oy, ox + W - ci.MURI, oy + H - ci.MURI]
        partenza = [px + ox, py + oy]
        px, py, muro, W, H = px + ox, py + oy, muro + oy, W2, H2
        if ante:
            # il quadrante dei piani sopra lo specchio: la lancetta la muove la pagina
            ante['quadrante'] = {'file': 'pezzi/casa/ascensore/quadrante.png', 'x': ox + 110, 'y': oy + 25, 'w': 33, 'h': 19, 'n': 9}
            ante['tasti'] = [ox + 140, muro, ox + 188, muro + 34]        # davanti ai pulsanti
            ante.update({'x': ante['x'] + ox, 'y': ante['y'] + oy, 'mezzo': partenza, 'dentro': [stanza_luce[0], oy + 4, stanza_luce[2], stanza_luce[3]]})
    M = ci.riduci_colori(M)
    Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': pezzi}, f)
    luce = {}
    if S.get('luna'):                            # la luna coi riquadri delle finestre e le ombre dei mobili (notte.py)
        L = dict(S['luna'])
        luce = {'chiaro': L.pop('chiaro'), 'forza': L.pop('forza'), 'luna': L}
    for k in ('cose', 'chiaro', 'fuori'):
        if S.get(k):
            luce[k] = S[k]
    if S.get('arco'):                            # oltre l'arco si perde nel buio
        a = el[S['arco'][0]]
        luce['fondi'] = [{'pezzo': [a['file'], S['arco'][1] - a['w'] // 2, muro + 7 - a['h'] + 1],
                          'rett': [S['arco'][1] - 37, muro - 118, S['arco'][1] + 37, muro + 8]}]
    meta = {'_nota': S['titolo'] + ' della grande casa, fatto da strumenti/livelli/casa_stanze.py coi pezzi dei fogli '
                                   'di Bru e i segnaposto degli elementi che mancano.',
            'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': partenza,
            'verso': list(S['verso']), 'nuvole': False, 'grotta': True,
            'interno': dict({'muro': muro, 'finestre': finestre, 'varchi': varchi}, **luce),
            'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
    if ante:
        meta['ascensore'] = ante
    if S.get('libro'):                           # si legge come il diario della cantina (usaDiario in modello.html)
        meta['diario'] = dict(S['libro'], cosa='il libro')
    if stanza_luce:
        meta['interno']['stanza'] = stanza_luce
        meta['fondo'] = list(cs.NERO)
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        s = Image.fromarray(M).convert('RGBA')
        for pz_ in sorted(pezzi, key=lambda q: q[2]):
            t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
            s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4]))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        lei = lei.crop((0, 0, 40, 74))
        s.alpha_composite(lei, (px - 20, py - 72))
        s.convert('RGB').save(os.path.join(prove, nome + '.png'))
        vv = np.asarray(s.convert('RGB')).copy()
        vv[~ok] = (vv[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        for u in uscite.values():
            x0, y0, x1, y1 = u['rett']
            vv[y0:y1, x0:x1] = (vv[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(vv).save(os.path.join(prove, nome + '_passi.png'))
    print(nome, (W, H), 'pezzi', len(pezzi), 'segnaposto', elenco, 'passi', int(ok.sum()))
    return uscite


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, CART, 'elementi.json')))['elementi']
    uscite = dict(FISSI)
    for nome, S in STANZE.items():
        d = S.get('disegno')
        if isinstance(d, tuple):
            d = d[1](importlib.import_module(d[0]))
        for chiave, u in (d or stanza(nome, S, el, prove)).items():
            uscite[(nome, chiave)] = u
    uscite[('casa_ascensore', 'cantina')] = uscite[('casa_ascensore', 'sotto')]
    coll = {}
    for a, b in LEGAMI:
        for da, a_ in ((a, b), (b, a)):
            u = uscite[da]
            v = uscite[a_]
            entrata = list(v['entrata'])
            if entrata[1] is None and da[1] not in ('sinistra', 'destra'):   # da una scala o una porta a un varco:
                r = v['rett']                                                  # a meta' del varco
                entrata[1] = (r[1] + r[3]) // 2
            r, q = v['rett'], u['rett']
            if entrata[1] is None and (r[1], r[3]) != (q[1], q[3]):             # due varchi alti diversi
                entrata[1] = [q[1], q[3], r[1], r[3]]
            coll.setdefault(da[0], []).append({'rett': u['rett'], 'zona': a_[0], 'entrata': entrata,
                                               'verso': v['verso']})
    for u in coll['casa_ascensore']:              # la stessa apertura per i due piani
        u['piano'] = u['zona']
    for u in coll['casa_piano_sopra']:
        if u['zona'] == 'casa_ascensore':
            u['nascosta'] = True
    for u in coll['casa_peluche']:                # si scende solo con la botola aperta
        if u['zona'] == 'casa_discesa':
            u['botola'] = True
    with open(os.path.join(ART, 'casa_collegamenti.json'), 'w') as f:
        json.dump({'_nota': NOTA + " Le uscite delle stanze della grande casa, aggiunte a quelle di costruisci.py.",
                   'uscite': coll}, f, indent=1, ensure_ascii=False)
    # solo quelli che restano nelle stanze: quelli gia' arrivati (al loro posto ora c'e' il pezzo) escono dalla lista
    usati = sorted({n for S in STANZE.values() for n, _, _ in S.get('segnaposto', [])})
    for n in SEGNAPOSTO:
        if n not in usati and os.path.exists(os.path.join(ART, SEGNA + 'segnaposto_%02d.png' % n)):
            os.remove(os.path.join(ART, SEGNA + 'segnaposto_%02d.png' % n))
    lista = [{'numero': n, 'nome': SEGNAPOSTO[n][1], 'stanza': STANZE_SP[n], 'larghezza': SEGNAPOSTO[n][2],
              'altezza': SEGNAPOSTO[n][3], 'dove': SEGNAPOSTO[n][4]} for n in usati]
    with open(os.path.join(ART, 'casa_segnaposto.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


if __name__ == '__main__':
    main()
