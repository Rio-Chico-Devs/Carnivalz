"""Meridia, la grande citta' (data/vuoti/meridia.json). Dicembre 2026, Bru: "Programmiamo gia anche i cunicoli di jondo e
la grande citta per favore". Le stanze della zona del gioco coi suoi collegamenti (mappa_dungeon.connessioni), piu' i
quattro piani del garage sotto la struttura abbandonata:
- la collina del varco ("Lo squarcio si apre sulla cima di una collina che affaccia su un'enorme citta'"): il nostro
  prato (prato.py) nei toni secchi delle terre marcite, il sentiero, il panorama in alto (lassu' non si cammina);
- le strade (la periferia, l'ingresso, i complessi, la strada principale, l'edicola, il vicolo, i quartieri profondi):
  asfalto, marciapiedi a lastre, cordoli, strisce, a toni piatti e freddi (il sole e' nascosto da una nube densa);
- il parco (alberi secchi, il lago quasi prosciugato), la struttura e il garage (cemento, posti auto, al buio con le
  luci che nessuno ha mai spento), il supermercato (piastrelle), l'officina (cemento con le macchie d'olio);
- gli edifici, le auto, gli scaffali e tutto il resto sono segnaposto numerati (casa_stanze.blocco): 74-116, la lista
  in meridia_segnaposto.json. La pianta e' nostra (Bru non l'ha data).
Scrive per ogni stanza la mappa, _passi, _prato, _fiori.json, _pezzi.json, il .json (i piani del garage anche _luce);
le uscite in meridia_collegamenti.json (costruisci.py le aggiunge).

  /usr/bin/python3 -I strumenti/livelli/meridia.py [cartella_anteprime]       (30 s)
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
import prato as _prato                           # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
REL = 'pezzi/meridia/segnaposto/'
NOTA = 'Scritto da strumenti/livelli/meridia.py: non toccare a mano.'

SEGNAPOSTO = {
    74: ('Panorama', "il panorama di Meridia dalla collina: la citta' enorme sotto la nube densa", 440, 200, 'muro'),
    75: ('Lo squarcio', 'il varco: lo squarcio sulla cima della collina', 64, 96, 'in_piedi'),
    76: ('Albero secco', 'albero secco', 80, 130, 'in_piedi'),
    77: ('Villetta', 'villetta abbandonata', 240, 180, 'in_piedi'),
    78: ('Auto', 'auto abbandonata', 120, 64, 'in_piedi'),
    79: ('Lampione', 'lampione spento', 16, 112, 'in_piedi'),
    80: ('Staccionata', 'staccionata rotta', 160, 40, 'in_piedi'),
    81: ('Cartello', 'cartello stradale', 32, 88, 'in_piedi'),
    82: ('Benvenuti a Meridia', "il cartello col nome della citta': Meridia", 176, 100, 'in_piedi'),
    83: ('Palazzo', "uno dei primi palazzi della citta'", 260, 240, 'in_piedi'),
    84: ('Complesso', 'complesso di palazzi alti', 300, 260, 'in_piedi'),
    85: ('La struttura', 'la struttura abbandonata: il parcheggio a piu\' piani (la facciata)', 560, 220, 'muro'),
    86: ('Rampa giu', 'rampa che scende (per terra)', 160, 120, 'terra'),
    87: ('Luce mai spenta', 'luce al neon che nessuno ha mai spento', 64, 14, 'muro'),
    88: ('Pilastro', 'pilastro di cemento del garage', 40, 112, 'in_piedi'),
    89: ('Rampa su', 'rampa che sale (per terra)', 160, 120, 'terra'),
    90: ('Rottami', 'rottami sparsi', 96, 48, 'in_piedi'),
    91: ('Fori nel muro', 'fori scavati a mano nella parete', 120, 60, 'muro'),
    92: ('Cumulo di macerie', 'cumulo di macerie che scende ancora (chiude la rampa)', 240, 150, 'in_piedi'),
    93: ('Panchina', 'panchina del parco', 96, 40, 'in_piedi'),
    94: ('Lago prosciugato', 'il lago quasi prosciugato (per terra; al centro qualcosa luccica)', 360, 180, 'terra'),
    95: ('Supermercato', 'il supermercato: la vetrina rotta e la porta (la facciata)', 360, 220, 'muro'),
    96: ('Officina', "l'officina: la saracinesca aperta (la facciata)", 300, 220, 'muro'),
    97: ('Vetrine rotte', 'palazzo con le vetrine rotte (la facciata)', 300, 220, 'muro'),
    98: ('Scaffali', 'scaffali al muro', 240, 110, 'muro'),
    99: ('Scaffale a terra', 'scaffale rovesciato', 200, 60, 'in_piedi'),
    100: ('Carrello', 'carrello fermo a meta\' corsia', 40, 44, 'in_piedi'),
    101: ('Casse', 'casse del supermercato', 120, 60, 'in_piedi'),
    102: ('Cassa chiusa', 'una cassa ancora chiusa', 56, 44, 'in_piedi'),
    103: ('Attrezzi', 'attrezzi appesi al muro', 260, 90, 'muro'),
    104: ('Furgone', 'il furgone ancora sollevato sul ponte', 240, 170, 'in_piedi'),
    105: ('Banco', 'banco degli attrezzi con la spranga di ferro', 140, 64, 'in_piedi'),
    106: ('Armadietto', 'armadietto degli attrezzi', 60, 104, 'in_piedi'),
    107: ('Pneumatici', 'pila di pneumatici', 56, 40, 'in_piedi'),
    108: ('Edicola', "l'edicola con la saracinesca a meta'", 200, 170, 'in_piedi'),
    109: ('Giornali', 'pile di giornali mai ritirati', 48, 36, 'in_piedi'),
    110: ('Pagina', 'pagina di giornale per terra', 24, 18, 'terra'),
    111: ('Palazzo di lato', 'il fianco di un palazzo, lungo il vicolo', 320, 640, 'muro'),
    112: ('Cassonetti', 'cassonetti rovesciati', 96, 56, 'in_piedi'),
    113: ('Scala antincendio', 'la scala antincendio verso il nulla', 120, 300, 'muro'),
    114: ('Mazzafrusto', 'il mazzafrusto improvvisato (per terra)', 40, 16, 'terra'),
    115: ('Sparachiodi', 'lo sparachiodi arrugginito fra i cassonetti (per terra)', 32, 16, 'terra'),
    116: ('Palazzi stretti', 'palazzi che si stringono (la facciata)', 300, 220, 'muro'),
}
cs.SEGNAPOSTO.update(SEGNAPOSTO)

# i colori: freddi e spenti, sotto la nube (toni piatti, 2-4 per materiale, luce da in alto a sinistra)
C = {
    'asfalto': (60, 62, 68), 'asfalto_toppa': (68, 70, 76), 'crepa': (46, 48, 54), 'buca': (40, 42, 47),
    'buca_luce': (78, 80, 86),
    'lastra': [(124, 123, 120), (131, 130, 126), (118, 117, 115)], 'fuga': (100, 99, 97),
    'cordolo': (160, 158, 152), 'cordolo_faccia': (104, 102, 98), 'cordolo_ombra': (44, 46, 52),
    'striscia': (172, 168, 148), 'striscia_usura': (128, 127, 118),
    'cemento': (104, 104, 102), 'giunto': (90, 90, 88), 'olio': (86, 86, 87), 'olio2': (76, 76, 79),
    'riga': (164, 160, 132),
    'piastrella': [(170, 168, 160), (163, 161, 153)], 'piastrella_fuga': (138, 136, 128), 'sporco': (148, 144, 132),
    'parete': (146, 142, 132), 'parete_cornice': (116, 112, 104), 'zoccolo': (88, 85, 80), 'parete_ombra': (126, 122, 114),
    'cemento_muro': (96, 96, 96), 'cemento_muro_cima': (78, 78, 80),
    'bordo': (34, 34, 40), 'facciata': (44, 44, 52),
    'terra': [(100, 88, 70), (90, 79, 63), (112, 99, 78)],
}
ERBA_MORTA = {'base': (102, 99, 72), 'medio': (86, 83, 61), 'scuro': (71, 69, 52), 'profondo': (52, 51, 40),
              'luce': (124, 119, 85), 'petalo': (200, 196, 176), 'cuore': (186, 168, 112)}
FREDDA = [196, 214, 236]          # i neon del garage

# le stanze. 'terreno': materiale su rettangoli (x0, y0, x1, y1), in ordine; 'cordoli': (lato, a, b, c) un cordolo
# lungo una riga (sopra: il marciapiede sta sopra la strada, si vede la faccia; sotto: sta sotto) o una colonna;
# 'strisce': (tipo, a, b, c); 'facciata': fin dove arrivano gli edifici in alto (li' non si cammina); 'parete': la
# parete di fondo di una stanza chiusa (altezza); 'segnaposto': (numero, x, y) (in piedi il piede, gli altri l'angolo
# in alto a sinistra); 'uscite': chiave -> (bordo, da, a) o ('porta', x, y del piede); 'buio': le luci del garage
STANZE = {
    'meridia_varco': {
        'titolo': 'La collina sopra Meridia', 'W': 1024, 'H': 640, 'seme': 1,
        'terreno': [('erba', (0, 0, 1024, 640))],
        'sentiero': [(512, 640), (500, 560), (540, 470), (520, 380), (490, 300), (512, 200)],
        'panorama': 200, 'apertura': (452, 572),
        'segnaposto': [(74, 0, 0), (74, 584, 0), (75, 470, 600), (76, 170, 330), (76, 860, 420), (76, 300, 520)],
        'uscite': {'su': ('su', 452, 572)},
        'partenza': (540, 560), 'verso': (0, -1)},
    'meridia_periferia': {
        'titolo': 'Le strade di periferia', 'W': 1024, 'H': 640, 'seme': 2,
        'terreno': [('erba', (0, 0, 1024, 640)), ('marciapiede', (320, 0, 704, 640)), ('asfalto', (384, 0, 640, 640))],
        'cordoli': [('colonna_sx', 0, 640, 384), ('colonna_dx', 0, 640, 640)],
        'strisce': [('mezzeria_v', 0, 640, 511)],
        'segnaposto': [(77, 150, 260), (77, 870, 330), (80, 170, 330), (80, 860, 400), (78, 560, 330),
                       (79, 360, 200), (79, 664, 470), (81, 680, 140)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624)},
        'partenza': (512, 590), 'verso': (0, -1)},
    'meridia_ingresso': {
        'titolo': "L'ingresso della citta'", 'W': 1024, 'H': 640, 'seme': 3,
        'terreno': [('marciapiede', (0, 0, 1024, 640)), ('asfalto', (384, 0, 640, 640))],
        'cordoli': [('colonna_sx', 0, 640, 384), ('colonna_dx', 0, 640, 640)],
        'strisce': [('mezzeria_v', 0, 640, 511), ('zebra_o', 384, 640, 470)],
        'segnaposto': [(83, 170, 300), (83, 856, 300), (83, 170, 600), (82, 230, 420), (81, 350, 560),
                       (81, 676, 200), (78, 450, 160), (79, 360, 330), (79, 664, 330)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624)},
        'partenza': (512, 590), 'verso': (0, -1)},
    'meridia_complessi': {
        'titolo': 'I primi complessi', 'W': 1024, 'H': 704, 'seme': 4,
        'terreno': [('marciapiede', (0, 0, 1024, 704)), ('asfalto', (0, 300, 1024, 500)), ('asfalto', (384, 0, 640, 704))],
        'cordoli': [('riga_sopra', 0, 384, 300), ('riga_sopra', 640, 1024, 300), ('riga_sotto', 0, 384, 500),
                    ('riga_sotto', 640, 1024, 500), ('colonna_sx', 0, 300, 384), ('colonna_dx', 0, 300, 640),
                    ('colonna_sx', 500, 704, 384), ('colonna_dx', 500, 704, 640)],
        'strisce': [('zebra_o', 384, 640, 530), ('zebra_o', 384, 640, 240), ('zebra_v', 300, 500, 344),
                    ('zebra_v', 300, 500, 652)],
        'segnaposto': [(84, 170, 270), (84, 860, 270), (84, 170, 704), (84, 860, 704), (78, 760, 420),
                       (79, 360, 296), (79, 664, 296), (81, 664, 560)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624), 'sinistra': ('sinistra', 316, 484),
                   'destra': ('destra', 316, 484)},
        'partenza': (512, 660), 'verso': (0, -1)},
    'meridia_struttura': {
        'titolo': 'La struttura abbandonata', 'W': 1024, 'H': 640, 'seme': 5,
        'terreno': [('cemento', (0, 0, 1024, 640)), ('asfalto', (0, 400, 1024, 560)), ('marciapiede', (0, 560, 1024, 640))],
        'cordoli': [('riga_sotto', 0, 1024, 560)],
        'facciata': 220,
        'segnaposto': [(85, 232, 0), (97, 0, 0), (97, 792, 0), (86, 432, 220), (87, 300, 150), (87, 660, 150),
                       (78, 180, 470), (79, 820, 400)],
        'uscite': {'destra': ('destra', 410, 550), 'rampa': ('dentro', 448, 222, 576, 250)},
        'partenza': (970, 480), 'verso': (-1, 0)},
    'meridia_garage_1': {
        'titolo': 'Il garage, piano -1', 'W': 1024, 'H': 640, 'seme': 6, 'garage': 'Piano -1. Le file di posti auto vuoti.',
        'segnaposto': [(89, 60, 150), (86, 804, 150), (88, 260, 330), (88, 512, 330), (88, 764, 330), (88, 260, 560),
                       (88, 512, 560), (88, 764, 560), (87, 300, 60), (87, 660, 60)],
        'luci': [(332, 110, 190), (692, 110, 190), (380, 440, 170), (640, 440, 170)],
        'uscite': {'su': ('dentro', 76, 150, 204, 176), 'giu': ('dentro', 820, 150, 948, 176)},
        'partenza': (140, 300), 'verso': (0, 1)},
    'meridia_garage_2': {
        'titolo': 'Il garage, piano -2', 'W': 1024, 'H': 640, 'seme': 7, 'garage': 'Piano -2. I rottami sparsi.',
        'segnaposto': [(89, 804, 150), (86, 60, 150), (88, 260, 330), (88, 764, 330), (88, 260, 560), (88, 512, 560),
                       (88, 764, 560), (90, 470, 300), (90, 600, 470), (90, 330, 450), (78, 640, 610), (87, 660, 60)],
        'luci': [(692, 110, 190), (380, 470, 150)],
        'uscite': {'su': ('dentro', 820, 150, 948, 176), 'giu': ('dentro', 76, 150, 204, 176)},
        'partenza': (884, 300), 'verso': (0, 1)},
    'meridia_garage_3': {
        'titolo': 'Il garage, piano -3', 'W': 1024, 'H': 640, 'seme': 8, 'garage': 'Piano -3.',
        'segnaposto': [(89, 60, 150), (86, 804, 150), (88, 260, 330), (88, 512, 330), (88, 764, 330), (88, 260, 560),
                       (88, 764, 560), (91, 300, 40), (91, 580, 30), (87, 470, 60)],
        'luci': [(502, 110, 170)],
        'uscite': {'su': ('dentro', 76, 150, 204, 176), 'giu': ('dentro', 820, 150, 948, 176)},
        'partenza': (140, 300), 'verso': (0, 1)},
    'meridia_garage_4': {
        'titolo': 'Il garage, piano -4', 'W': 1024, 'H': 640, 'seme': 9,
        'garage': "Piano -4. Il cumulo di macerie che scende ancora, e l'aria che ne sale.",
        'segnaposto': [(89, 804, 150), (86, 60, 150), (92, 140, 300), (88, 512, 330), (88, 764, 330), (88, 512, 560),
                       (90, 300, 520), (87, 660, 60)],
        'luci': [(692, 110, 170)],
        'uscite': {'su': ('dentro', 820, 150, 948, 176)},
        'chiuso': [(60, 150, 220, 310)],
        'partenza': (884, 300), 'verso': (0, 1)},
    'meridia_parco': {
        'titolo': 'Il parco', 'W': 1024, 'H': 704, 'seme': 10,
        'terreno': [('erba', (0, 0, 1024, 704))],
        'sentiero': [(0, 400), (150, 410), (300, 380), (450, 420), (600, 470), (760, 450), (900, 380), (1024, 360)],
        'segnaposto': [(94, 420, 140), (76, 140, 260), (76, 320, 600), (76, 860, 250), (76, 700, 640), (76, 960, 560),
                       (93, 250, 470), (93, 640, 380), (79, 120, 440)],
        'uscite': {'sinistra': ('sinistra', 360, 450)},
        'acqua': (420, 140, 780, 320),
        'partenza': (40, 410), 'verso': (1, 0)},
    'meridia_strada': {
        'titolo': 'La strada principale', 'W': 1280, 'H': 640, 'seme': 11,
        'terreno': [('marciapiede', (0, 220, 1280, 640)), ('asfalto', (0, 290, 1280, 510)), ('asfalto', (560, 510, 720, 640))],
        'cordoli': [('riga_sopra', 0, 1280, 290), ('riga_sotto', 0, 560, 510), ('riga_sotto', 720, 1280, 510),
                    ('colonna_sx', 510, 640, 560), ('colonna_dx', 510, 640, 720)],
        'strisce': [('mezzeria_o', 0, 1280, 398)],
        'facciata': 220,
        'segnaposto': [(95, 40, 0), (96, 490, 0), (97, 900, 0), (82, 300, 600), (81, 880, 600),
                       (78, 260, 380), (78, 960, 470), (79, 120, 286), (79, 1160, 286)],
        'uscite': {'supermercato': ('porta', 220, 220), 'officina': ('porta', 640, 220),
                   'destra': ('destra', 230, 630), 'giu': ('giu', 576, 704)},
        'partenza': (640, 600), 'verso': (0, -1)},
    'meridia_supermercato': {
        'titolo': 'Il supermercato saccheggiato', 'W': 1024, 'H': 640, 'seme': 12,
        'terreno': [('piastrelle', (0, 0, 1024, 640))], 'parete': 150, 'chiusa': (452, 572),
        'segnaposto': [(98, 60, 40), (98, 380, 40), (98, 700, 40), (99, 300, 300), (99, 690, 330), (99, 480, 430),
                       (100, 200, 400), (100, 820, 250), (100, 600, 520), (101, 230, 560), (101, 810, 560),
                       (102, 900, 420)],
        'uscite': {'giu': ('giu', 456, 568)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'meridia_officina': {
        'titolo': "L'officina abbandonata", 'W': 1024, 'H': 640, 'seme': 13,
        'terreno': [('cemento', (0, 0, 1024, 640))], 'parete': 150, 'chiusa': (452, 572), 'olio': 9,
        'segnaposto': [(103, 120, 50), (103, 650, 50), (104, 560, 390), (105, 220, 260), (106, 900, 250),
                       (107, 820, 520), (107, 160, 520)],
        'uscite': {'giu': ('giu', 456, 568)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'meridia_edicola': {
        'titolo': "L'edicola", 'W': 1024, 'H': 640, 'seme': 14,
        'terreno': [('marciapiede', (0, 220, 1024, 640)), ('asfalto', (0, 520, 1024, 640))],
        'cordoli': [('riga_sopra', 0, 1024, 520)],
        'facciata': 220,
        'segnaposto': [(97, 0, 0), (116, 724, 0), (108, 520, 410), (109, 380, 360), (109, 660, 430), (109, 420, 470),
                       (110, 300, 300), (110, 720, 330), (110, 600, 480), (79, 120, 516)],
        'varco_facciata': (300, 420),
        'uscite': {'sinistra': ('sinistra', 236, 510), 'su': ('su', 320, 400)},
        'partenza': (40, 400), 'verso': (1, 0)},
    'meridia_vicolo': {
        'titolo': 'Il vicolo sul retro', 'W': 1024, 'H': 640, 'seme': 15,
        'terreno': [('cemento', (0, 0, 1024, 640)), ('asfalto', (352, 0, 672, 640))],
        'pareti_lato': (352, 672),
        'segnaposto': [(111, 32, 0), (111, 672, 0), (113, 560, 160), (112, 420, 300), (112, 600, 470),
                       (114, 470, 380), (115, 560, 540)],
        'uscite': {'giu': ('giu', 380, 644), 'su': ('su', 380, 644)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'meridia_quartieri': {
        'titolo': 'I quartieri profondi', 'W': 1024, 'H': 640, 'seme': 16,
        'terreno': [('marciapiede', (0, 220, 1024, 640)), ('asfalto', (0, 300, 1024, 440)), ('asfalto', (420, 440, 600, 640))],
        'cordoli': [('riga_sopra', 0, 1024, 300), ('riga_sotto', 0, 420, 440), ('riga_sotto', 600, 1024, 440),
                    ('colonna_sx', 440, 640, 420), ('colonna_dx', 440, 640, 600)],
        'facciata': 220,
        'segnaposto': [(116, 0, 0), (116, 300, 0), (116, 600, 0), (116, 900, 0), (116, 0, 470), (116, 640, 470),
                       (78, 760, 360), (112, 200, 330)],
        'basso': [(0, 470, 400, 640), (640, 470, 1024, 640)],
        'uscite': {'giu': ('giu', 436, 584)},
        'partenza': (510, 600), 'verso': (0, -1)},
}
LEGAMI = [(('meridia_varco', 'su'), ('meridia_periferia', 'giu')),
          (('meridia_periferia', 'su'), ('meridia_ingresso', 'giu')),
          (('meridia_ingresso', 'su'), ('meridia_complessi', 'giu')),
          (('meridia_complessi', 'sinistra'), ('meridia_struttura', 'destra')),
          (('meridia_complessi', 'destra'), ('meridia_parco', 'sinistra')),
          (('meridia_complessi', 'su'), ('meridia_strada', 'giu')),
          (('meridia_struttura', 'rampa'), ('meridia_garage_1', 'su')),
          (('meridia_garage_1', 'giu'), ('meridia_garage_2', 'su')),
          (('meridia_garage_2', 'giu'), ('meridia_garage_3', 'su')),
          (('meridia_garage_3', 'giu'), ('meridia_garage_4', 'su')),
          (('meridia_strada', 'supermercato'), ('meridia_supermercato', 'giu')),
          (('meridia_strada', 'officina'), ('meridia_officina', 'giu')),
          (('meridia_strada', 'destra'), ('meridia_edicola', 'sinistra')),
          (('meridia_edicola', 'su'), ('meridia_vicolo', 'giu')),
          (('meridia_vicolo', 'su'), ('meridia_quartieri', 'giu'))]


# ---------------------------------------------------------------- i materiali
def crepe(M, dove, rng, n, col):
    """crepe sottili (un pixel) che camminano storte, solo dove dice la maschera"""
    H, W = dove.shape
    for _ in range(n):
        ys, xs = np.nonzero(dove)
        if not len(ys):
            return
        i = rng.integers(len(ys))
        y, x = float(ys[i]), float(xs[i])
        a = rng.uniform(0, 2 * np.pi)
        for _ in range(int(rng.integers(18, 60))):
            a += rng.normal(0, 0.45)
            y += np.sin(a); x += np.cos(a)
            yi, xi = int(round(y)), int(round(x))
            if not (0 <= yi < H and 0 <= xi < W) or not dove[yi, xi]:
                break
            M[yi, xi] = col


def asfalto(M, m, rng):
    M[m] = C['asfalto']
    H, W = m.shape
    for _ in range(int(m.sum() / 40000) + 1):          # le toppe: rettangoli rifatti un tono piu' chiari
        w, h = int(rng.integers(40, 120)), int(rng.integers(24, 64))
        ys, xs = np.nonzero(m)
        i = rng.integers(len(ys))
        y0, x0 = ys[i], xs[i]
        q = np.zeros_like(m); q[y0:y0 + h, x0:x0 + w] = True
        M[q & m] = C['asfalto_toppa']
    for _ in range(int(m.sum() / 60000)):              # le buche: il bordo in alto a sinistra in ombra, sotto la luce
        ys, xs = np.nonzero(m)
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rx, ry = rng.integers(8, 18), rng.integers(4, 8)
        yy, xx = np.mgrid[0:H, 0:W]
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        buco = (d <= 1) & m
        M[buco] = C['buca']
        luce = buco & ~np.roll(np.roll(buco, -1, 0), -1, 1)
        M[luce] = C['buca_luce']
    crepe(M, m, rng, int(m.sum() / 9000) + 2, C['crepa'])


def lastre(M, m, rng, lw=32, lh=24):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    riga = yy // lh
    col = (xx + (riga % 2) * (lw // 2)) // lw
    k = (riga * 7919 + col * 104729 + 11) % 97
    tono = np.where(k < 8, 2, np.where(k < 30, 1, 0))
    for t in range(3):
        M[m & (tono == t)] = C['lastra'][t]
    fuga = ((yy % lh) == 0) | (((xx + (riga % 2) * (lw // 2)) % lw) == 0)
    M[m & fuga] = C['fuga']


def cemento(M, m, rng, olio=0):
    H, W = m.shape
    M[m] = C['cemento']
    yy, xx = np.mgrid[0:H, 0:W]
    M[m & (((yy % 128) == 0) | ((xx % 128) == 0))] = C['giunto']
    for _ in range(olio):                               # le macchie d'olio, piatte, a due toni
        ys, xs = np.nonzero(m)
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rx, ry = rng.integers(14, 36), rng.integers(6, 14)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        M[(d <= 1) & m] = C['olio']
        M[(d <= 0.35) & m] = C['olio2']
    crepe(M, m, rng, int(m.sum() / 30000) + 1, C['giunto'])


def piastrelle(M, m, rng, lato=40):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    a = ((yy // lato) + (xx // lato)) % 2
    M[m & (a == 0)] = C['piastrella'][0]
    M[m & (a == 1)] = C['piastrella'][1]
    M[m & (((yy % lato) == 0) | ((xx % lato) == 0))] = C['piastrella_fuga']
    for _ in range(6):                                  # lo sporco: macchie piatte di un tono
        ys, xs = np.nonzero(m)
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rx, ry = rng.integers(20, 60), rng.integers(8, 20)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        M[(d <= 1) & m & ~(((yy % lato) == 0) | ((xx % lato) == 0))] = C['sporco']


def erba(H, W, seme):
    p4, _ = _prato.prato(H, W, seme=seme, tav=ERBA_MORTA, fiori=[])
    return p4[3]


def sentiero(M, punti, rng, largo=44):
    """il sentiero di terra: una spezzata morbida, larga, coi bordi a gradini e tre toni piatti"""
    H, W = M.shape[:2]
    q = np.zeros((H, W), bool)
    pts = np.array(punti, float)
    yy, xx = np.mgrid[0:H, 0:W]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        for t in np.linspace(0, 1, 40):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            q |= ((xx - x) / (largo / 2)) ** 2 + ((yy - y) / (largo / 2.6)) ** 2 <= 1
    M[q] = C['terra'][0]
    a = q & ~np.roll(q, 3, 0)                           # l'orlo in alto un tono piu' scuro, sotto piu' chiaro
    M[a] = C['terra'][1]
    b = q & ~np.roll(q, -3, 0)
    M[b] = C['terra'][2]
    return q


def cordoli(M, S):
    for (lato, a, b, c) in S.get('cordoli', []):
        if lato == 'riga_sopra':                        # il marciapiede sopra la strada: cima chiara, faccia, ombra
            M[c - 7:c - 4, a:b] = C['cordolo']
            M[c - 4:c, a:b] = C['cordolo_faccia']
            M[c:c + 2, a:b] = C['cordolo_ombra']
        elif lato == 'riga_sotto':                      # il marciapiede sotto: la cima chiara, un filo scuro sopra
            M[c - 1:c, a:b] = C['cordolo_ombra']
            M[c:c + 4, a:b] = C['cordolo']
        elif lato == 'colonna_sx':                      # il marciapiede a sinistra della strada
            M[a:b, c - 4:c] = C['cordolo']
            M[a:b, c:c + 2] = C['cordolo_ombra']
        elif lato == 'colonna_dx':
            M[a:b, c - 1:c] = C['cordolo_ombra']
            M[a:b, c:c + 4] = C['cordolo']


def strisce(M, S, rng):
    for (tipo, a, b, c) in S.get('strisce', []):
        if tipo == 'mezzeria_o':                        # la linea di mezzo, tratteggiata, consumata qua e la'
            for x in range(a, b, 64):
                col = C['striscia_usura'] if rng.random() < 0.3 else C['striscia']
                M[c:c + 4, x + 8:x + 40] = col
        elif tipo == 'mezzeria_v':
            for y in range(a, b, 64):
                col = C['striscia_usura'] if rng.random() < 0.3 else C['striscia']
                M[y + 8:y + 40, c:c + 4] = col
        elif tipo == 'zebra_o':                         # le strisce pedonali di traverso (bande verticali)
            for x in range(a + 12, b - 12, 28):
                M[c:c + 44, x:x + 14] = C['striscia_usura'] if rng.random() < 0.25 else C['striscia']
        elif tipo == 'zebra_v':
            for y in range(a + 12, b - 12, 28):
                M[y:y + 14, c - 22:c + 22] = C['striscia_usura'] if rng.random() < 0.25 else C['striscia']


def parete(M, h, W):
    """la parete di fondo di una stanza chiusa: la faccia piatta, la cornice in cima, lo zoccolo, l'ombra per terra"""
    M[:h] = C['parete']
    M[:10] = C['parete_cornice']
    M[10:12] = C['parete_ombra']
    M[h - 10:h] = C['zoccolo']
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.82).astype(np.uint8)


def garage(M, S, W, H):
    """un piano del garage: la parete di cemento in fondo, il pavimento coi posti auto"""
    m = np.ones((H, W), bool)
    cemento(M, m, np.random.default_rng(S['seme']), olio=5)
    M[:130] = C['cemento_muro']
    M[:16] = C['cemento_muro_cima']
    M[126:130] = (np.array(C['cemento_muro']) * 0.7).astype(np.uint8)
    for y0 in (220, 450):                               # due file di posti auto: le righe gialle consumate
        for x in range(96, W - 80, 84):
            M[y0:y0 + 110, x:x + 3] = C['riga']
        M[y0 + 108:y0 + 111, 96:W - 80] = C['riga']


# ---------------------------------------------------------------- una stanza
def uscita(S, chiave, u):
    W, H = S['W'], S['H']
    if u[0] == 'su':
        a, b = u[1], u[2]
        return {'rett': [a + 8, 0, b - 8, 12], 'entrata': [(a + b) // 2, 44], 'verso': [0, 1]}
    if u[0] == 'giu':
        a, b = u[1], u[2]
        return {'rett': [a + 8, H - 12, b - 8, H], 'entrata': [(a + b) // 2, H - 40], 'verso': [0, -1]}
    if u[0] == 'sinistra':
        a, b = u[1], u[2]
        return {'rett': [0, a + 8, 12, b - 8], 'entrata': [30, (a + b) // 2], 'verso': [1, 0]}
    if u[0] == 'destra':
        a, b = u[1], u[2]
        return {'rett': [W - 12, a + 8, W, b - 8], 'entrata': [W - 30, (a + b) // 2], 'verso': [-1, 0]}
    if u[0] == 'porta':                                  # una porta nella facciata: si entra dal suo piede
        x, y = u[1], u[2]
        return {'rett': [x - 20, y - 4, x + 20, y + 8], 'entrata': [x, y + 36], 'verso': [0, 1]}
    if u[0] == 'dentro':                                 # una rampa per terra: ci si cammina sopra
        x0, y0, x1, y1 = u[1:]
        return {'rett': [x0, y0, x1, y1], 'entrata': [(x0 + x1) // 2, y1 + 60], 'verso': [0, 1]}
    raise ValueError(u)


def stanza(nome, S, prove=None):
    W, H = S['W'], S['H']
    rng = np.random.default_rng(500 + S['seme'])
    M = np.zeros((H, W, 3), np.uint8)
    cammina = np.ones((H, W), bool)
    if S.get('garage'):
        garage(M, S, W, H)
        cammina[:150] = False
    for mat, (x0, y0, x1, y1) in S.get('terreno', []):
        m = np.zeros((H, W), bool)
        m[y0:y1, x0:x1] = True
        if mat == 'erba':
            M[m] = erba(H, W, 700 + S['seme'])[m]
        elif mat == 'asfalto':
            asfalto(M, m, rng)
        elif mat == 'marciapiede':
            lastre(M, m, rng)
        elif mat == 'cemento':
            cemento(M, m, rng, S.get('olio', 0))
        elif mat == 'piastrelle':
            piastrelle(M, m, rng)
    if S.get('sentiero'):
        sentiero(M, S['sentiero'], rng)
    cordoli(M, S)
    strisce(M, S, rng)
    if S.get('parete'):
        h = S['parete']
        parete(M, h, W)
        cammina[:h + 8] = False
        M[:, :20] = C['bordo']; M[:, W - 20:] = C['bordo']          # i muri di lato e davanti, visti dall'alto
        a, b = S['chiusa']
        M[H - 18:, :a] = C['bordo']; M[H - 18:, b:] = C['bordo']
        cammina[:, :28] = False; cammina[:, W - 28:] = False
        cammina[H - 24:, :a + 8] = False; cammina[H - 24:, b - 8:] = False
    if S.get('facciata'):
        h = S['facciata']
        M[:h] = C['facciata']
        cammina[:h + 10] = False
    if S.get('panorama'):
        cammina[:S['panorama'] + 12] = False
        if S.get('apertura'):                            # il sentiero che scende verso la citta', fra i due panorami
            a, b = S['apertura']
            cammina[:S['panorama'] + 12, a:b] = True
    if S.get('pareti_lato'):
        a, b = S['pareti_lato']
        cammina[:, :a + 14] = False; cammina[:, b - 14:] = False
    for (x0, y0, x1, y1) in S.get('basso', []):
        cammina[y0 - 10:y1, x0:x1] = False
    for (x0, y0, x1, y1) in S.get('chiuso', []):
        cammina[y0:y1, x0:x1] = False
    if S.get('varco_facciata'):                          # un passaggio fra due palazzi, verso il vicolo
        a, b = S['varco_facciata']
        lastre_m = np.zeros((H, W), bool); lastre_m[:S['facciata'], a:b] = True
        lastre(M, lastre_m, rng)
        M[:S['facciata'], a:a + 6] = C['bordo']; M[:S['facciata'], b - 6:b] = C['bordo']
        cammina[:S['facciata'] + 10, a + 16:b - 16] = True
    # i segnaposto
    pezzi, ostacoli, elenco = [], [], []
    os.makedirs(os.path.join(ART, REL), exist_ok=True)
    for num, x, y in S.get('segnaposto', []):
        corto, descr, w, h, dove = cs.SEGNAPOSTO[num]
        b = cs.blocco(num, w, h, dove)
        elenco.append(num)
        if dove == 'in_piedi':
            f = REL + 'segnaposto_%02d.png' % num
            Image.fromarray(b).save(os.path.join(ART, f))
            pezzi.append([f, x, y, w // 2, h - 1])
            if num != 75:
                ostacoli.append((x - w // 2 + 2, y - min(36, max(8, h // 3)), x + w // 2 - 2, y + 3))
            else:
                ostacoli.append((x - 26, y - 20, x + 26, y + 3))
        else:
            x0, y0 = max(0, x), max(0, y)
            x1, y1 = min(W, x + w), min(H, y + h)
            bb = b[y0 - y:y1 - y, x0 - x:x1 - x]
            al = bb[..., 3:4].astype(float) / 255
            M[y0:y1, x0:x1] = np.round(M[y0:y1, x0:x1] * (1 - al) + bb[..., :3] * al).astype(np.uint8)
            if dove == 'muro' and num not in (87,):
                cammina[y0:y1, x0:x1] = False
            if num == 94:                                # il lago: l'acqua e' bassa, ci si cammina
                pass
    for x0, y0, x1, y1 in ostacoli:
        cammina[max(0, y0):y1, max(0, x0):x1] = False
    uscite = {k: uscita(S, k, u) for k, u in S['uscite'].items()}
    for k, u in uscite.items():                         # le porte e le rampe: ci si arriva
        if S['uscite'][k][0] in ('porta',):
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
    for k, u in uscite.items():
        x0, y0, x1, y1 = u['rett']
        assert ok[y0:y1, x0:x1].any(), (nome, k, 'uscita fuori dal cammino')
        ex, ey = u['entrata']
        assert ok[ey, ex], (nome, k, 'arrivo fuori dal cammino', u['entrata'])
    M = cs.ci.riduci_colori(M)
    Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': sorted(pezzi, key=lambda q: q[2])}, f)
    meta = {'_nota': S['titolo'] + ', a Meridia: fatto da strumenti/livelli/meridia.py a toni piatti, coi segnaposto '
                                   'degli elementi che mancano.',
            'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
            'verso': list(S['verso']), 'nuvole': False, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
    if S.get('panorama'):                                # lassu' il paesaggio lontano (fra i due, il sentiero che scende)
        a, b = S.get('apertura', (0, 0))
        meta['panorama'] = [[0, S['panorama']], [a, 0], [b, S['panorama']]] if b else [[0, S['panorama']]]
    if S.get('parete'):
        meta['grotta'] = True                            # dentro: niente nuvole
    if S.get('garage'):                                  # al buio, coi neon che nessuno ha mai spento
        luce = np.ones((H, W))
        yy = np.arange(H)[:, None]
        luce = np.where(yy < 130, np.clip((yy - 90) / 40.0, 0, 1), 1.0) * np.ones((1, W))
        Image.fromarray(np.round(255 * luce).astype(np.uint8), 'L').save(os.path.join(ART, nome + '_luce.png'))
        meta['luce'] = nome + '_luce.png'
        meta['grotta'] = True
        import caverna as cv
        buio = dict(cv.BUIO, ambiente=[92, 96, 116], morbida=True)
        buio.pop('giorno', None)
        buio['luci'] = [{'x': x, 'y': y, 'r': r, 'colore': FREDDA, 'fase': round((i * 0.381) % 1, 3)}
                        for i, (x, y, r) in enumerate(S.get('luci', []))]
        meta['buio'] = buio
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        s = Image.fromarray(M).convert('RGBA')
        for pz_ in sorted(pezzi, key=lambda q: q[2]):
            t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
            s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4]))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        s.alpha_composite(lei.crop((0, 0, 40, 74)), (px - 20, py - 72))
        s.convert('RGB').save(os.path.join(prove, nome + '.png'))
        vv = np.asarray(s.convert('RGB')).copy()
        vv[~ok] = (vv[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        for u in uscite.values():
            x0, y0, x1, y1 = u['rett']
            vv[y0:y1, x0:x1] = (vv[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(vv).save(os.path.join(prove, nome + '_passi.png'))
    print(nome, (W, H), 'pezzi', len(pezzi), 'segnaposto', sorted(set(elenco)), 'passi', int(ok.sum()),
          'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
    return uscite


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    uscite = {}
    for nome, S in STANZE.items():
        for chiave, u in stanza(nome, S, prove).items():
            uscite[(nome, chiave)] = u
    coll = {}
    for a, b in LEGAMI:
        for da, a_ in ((a, b), (b, a)):
            u, v = uscite[da], uscite[a_]
            coll.setdefault(da[0], []).append({'rett': u['rett'], 'zona': a_[0], 'entrata': list(v['entrata']),
                                               'verso': v['verso']})
    with open(os.path.join(ART, 'meridia_collegamenti.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' Le uscite di Meridia, aggiunte a quelle di costruisci.py.', 'uscite': coll}, f,
                  indent=1, ensure_ascii=False)
    usati = {}
    for nome, S in STANZE.items():
        for num, x, y in S.get('segnaposto', []):
            usati.setdefault(num, S['titolo'])
    lista = [{'numero': n, 'nome': SEGNAPOSTO[n][1], 'stanza': usati.get(n, ''), 'larghezza': SEGNAPOSTO[n][2],
              'altezza': SEGNAPOSTO[n][3], 'dove': SEGNAPOSTO[n][4]} for n in sorted(SEGNAPOSTO)]
    with open(os.path.join(ART, 'meridia_segnaposto.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


if __name__ == '__main__':
    main()
