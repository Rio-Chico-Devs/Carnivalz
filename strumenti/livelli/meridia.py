"""Meridia, la grande citta' (data/vuoti/meridia.json). Dicembre 2026, Bru: "Programmiamo gia anche i cunicoli di jondo e
la grande citta per favore", poi i loro fogli ("Ecco meridia poi dimmi se ti manca qualcosa"): le stanze della zona
del gioco coi suoi collegamenti, i quattro piani del garage e il centro (il viale dei teatri, la piazza della banca, il
vicolo del jazz, oltre i quartieri profondi: "Procedendo verso il centro della citta' l'aria si fa sempre piu'
pesante"), fatte coi pezzi di Bru (meridia_pezzi.py, meridia_kit.py):
- la collina del varco: il nostro prato nei toni secchi, il sentiero, lassu' il profilo della citta' sotto la nube;
- di giorno le strade di periferia, l'ingresso, i complessi, la struttura, la strada principale, l'edicola: asfalto e
  lastre a tessere, cordoli e strisce, le facciate a moduli (pietra, mattoni, cemento) impilate fino in cima (escono
  dallo schermo) lungo le strade orizzontali, i tetti visti dall'alto lungo quelle verticali; il parco;
- dentro il supermercato e l'officina, i garage al buio coi neon;
- di notte il vicolo, i quartieri profondi e il centro: l'asfalto bagnato, i ciottoli, i binari del tram, i lampioni, le
  insegne al neon, le finestre accese, il cinema, l'hotel, la banca, il grattacielo, la tavola calda, il jazz club, la
  sopraelevata; il buio blu freddo con le luci calde, il vapore dai tombini;
- quello che manca ancora sono segnaposto numerati (casa_stanze.blocco), la lista in meridia_segnaposto.json.
La pianta e' nostra. Scrive per ogni stanza la mappa, _passi, _prato, _fiori.json, _pezzi.json, il .json (i garage anche
_luce); le uscite in meridia_collegamenti.json (costruisci.py le aggiunge).

  /usr/bin/python3 -I strumenti/livelli/meridia.py [cartella_anteprime]       (1 min)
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
import meridia_kit as mk                         # noqa: E402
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

# le stanze. 'terreno': materiale su rettangoli (x0, y0, x1, y1), in ordine (asfalto, marciapiede, cemento, piastrelle,
# ciottoli, erba: di notte le tessere bagnate); 'cordoli': (lato, a, b, c) un cordolo lungo una riga (sopra: il
# marciapiede sta sopra la strada; sotto: sta sotto) o una colonna (sx: il marciapiede a sinistra della strada);
# 'strisce': (tipo, a, b, c); 'binari': (x0, x1, y) i binari del tram; 'facciate': (y_f, x0, voci) i palazzi in fila
# con la linea di terra in y_f (meridia_kit.fila: lassu' non si cammina, i 'vuoto' segnati 'passaggio' si'); 'tetti':
# (x0, y0, x1, y1, lati, pezzi sul tetto); 'oggetti': (nome, x, y[, 'sospeso', alto]) i pezzi di Bru (in piedi il
# piede, gli altri il centro in basso; sospeso: appeso alto sopra il suo piede, ci si passa sotto); 'segnaposto':
# (numero, x, y) quelli che mancano; 'uscite': chiave -> (bordo, da, a) o ('porta', x, y del piede) o ('dentro', x0, y0,
# x1, y1); 'notte': le luci in piu' [(x, y, r, colore)] (i lampioni, le insegne e le finestre accese le trova da se')
P_NOTTE = ('quartieri', 'vicolo', 'viale', 'piazza', 'jazz')
STANZE = {
    'meridia_varco': {
        'titolo': 'La collina sopra Meridia', 'W': 1024, 'H': 640, 'seme': 1,
        'terreno': [('erba', (0, 0, 1024, 640))],
        'sentiero': [(512, 640), (500, 560), (540, 470), (520, 380), (490, 300), (512, 236)],
        'profilo': 228, 'panorama': 236,
        'segnaposto': [(75, 470, 600), (76, 170, 330), (76, 860, 420), (76, 300, 520)],
        'uscite': {'su': ('dentro', 462, 244, 562, 262)},
        'partenza': (540, 560), 'verso': (0, -1)},
    'meridia_periferia': {
        'titolo': 'Le strade di periferia', 'W': 1024, 'H': 640, 'seme': 2,
        'terreno': [('erba', (0, 0, 1024, 640)), ('marciapiede', (320, 0, 704, 640)), ('asfalto', (384, 0, 640, 640))],
        'cordoli': [('colonna_sx', 0, 640, 384), ('colonna_dx', 0, 640, 640)],
        'strisce': [('mezzeria_v', 0, 640, 511)],
        'oggetti': [('lampione_rotto', 352, 214), ('lampione', 672, 486), ('auto_dietro', 566, 350),
                    ('buca_2', 450, 214), ('crepa_1', 560, 540), ('crepa_2', 430, 120), ('tombino_g', 466, 440),
                    ('caditoia_g', 400, 606), ('foglie', 690, 300), ('sassolini', 340, 420)],
        'segnaposto': [(77, 150, 260), (77, 870, 330), (80, 170, 330), (80, 860, 400), (81, 680, 140)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624)},
        'partenza': (512, 590), 'verso': (0, -1)},
    'meridia_ingresso': {
        'titolo': "L'ingresso della citta'", 'W': 1024, 'H': 640, 'seme': 3,
        'terreno': [('marciapiede', (0, 0, 1024, 640)), ('asfalto', (384, 0, 640, 640))],
        'tetti': [(0, 0, 250, 520, ('dx', 'giu'), [('cisterna', 110, 250), ('condizionatore', 170, 430),
                                                   ('lucernario', 80, 330), ('comignolo', 190, 120)]),
                  (774, 0, 1024, 640, ('sx',), [('cisterna', 150, 440), ('condizionatore', 80, 170),
                                                ('lucernario', 160, 280), ('comignolo', 70, 600)])],
        'cordoli': [('colonna_sx', 0, 640, 384), ('colonna_dx', 0, 640, 640)],
        'strisce': [('mezzeria_v', 0, 640, 511), ('zebra_o', 384, 640, 470)],
        'oggetti': [('lampione', 358, 330), ('lampione', 666, 330), ('auto_davanti', 450, 176),
                    ('idrante', 300, 560), ('cassetta_posta', 716, 230), ('distributore_giornali', 296, 250),
                    ('buca_3', 590, 120), ('crepa_2', 470, 560), ('tombino_g', 560, 300)],
        'segnaposto': [(82, 190, 610), (81, 700, 600)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624)},
        'partenza': (512, 590), 'verso': (0, -1)},
    'meridia_complessi': {
        'titolo': 'I primi complessi', 'W': 1024, 'H': 704, 'seme': 4,
        'terreno': [('marciapiede', (0, 0, 1024, 704)), ('asfalto', (0, 300, 1024, 500)), ('asfalto', (384, 0, 640, 704))],
        'tetti': [(0, 0, 330, 236, ('dx', 'giu'), [('cisterna', 130, 150), ('condizionatore', 250, 80)]),
                  (694, 0, 1024, 236, ('sx', 'giu'), [('lucernario', 150, 100), ('comignolo', 260, 160)]),
                  (0, 564, 330, 704, ('dx', 'su'), [('condizionatore', 140, 120)]),
                  (694, 564, 1024, 704, ('sx', 'su'), [('cisterna', 190, 150)])],
        'cordoli': [('riga_sopra', 0, 384, 300), ('riga_sopra', 640, 1024, 300), ('riga_sotto', 0, 384, 500),
                    ('riga_sotto', 640, 1024, 500), ('colonna_sx', 0, 300, 384), ('colonna_dx', 0, 300, 640),
                    ('colonna_sx', 500, 704, 384), ('colonna_dx', 500, 704, 640)],
        'strisce': [('zebra_o', 384, 640, 530), ('zebra_o', 384, 640, 240), ('zebra_v', 300, 500, 344),
                    ('zebra_v', 300, 500, 652)],
        'oggetti': [('lampione', 358, 292), ('lampione', 666, 292), ('lampione_rotto', 358, 560),
                    ('lampione', 666, 560), ('taxi', 790, 470), ('buca_1', 200, 420), ('tombino_g', 512, 400),
                    ('caditoia_g', 600, 304), ('crepa_1', 900, 360)],
        'uscite': {'giu': ('giu', 400, 624), 'su': ('su', 400, 624), 'sinistra': ('sinistra', 316, 484),
                   'destra': ('destra', 316, 484)},
        'partenza': (512, 660), 'verso': (0, -1)},
    'meridia_struttura': {
        'titolo': 'La struttura abbandonata', 'W': 1024, 'H': 720, 'seme': 5,
        'facciate': [(400, 2, [('edificio', 'cemento', ['saracinesca', 'vetrina', 'saracinesca', 'ingresso',
                                                         'saracinesca'], 2, {'seme': 5})])],
        'terreno': [('cemento', (0, 400, 1024, 520)), ('asfalto', (0, 520, 1024, 640)), ('marciapiede', (0, 640, 1024, 720))],
        'cordoli': [('riga_sopra', 0, 1024, 520), ('riga_sotto', 0, 1024, 640)],
        'oggetti': [('rampa_giu', 512, 498), ('neon_rotto', 512, 300), ('lampione', 200, 706), ('lampione', 820, 706),
                    ('auto_lato_2', 250, 512), ('taxi', 760, 616), ('macchia_olio', 700, 470),
                    ('macchia_olio', 160, 440)],
        'uscite': {'destra': ('destra', 520, 640), 'rampa': ('dentro', 462, 410, 562, 440)},
        'partenza': (970, 580), 'verso': (-1, 0)},
    'meridia_garage_1': {
        'titolo': 'Il garage, piano -1', 'W': 1024, 'H': 640, 'seme': 6, 'garage': 'Piano -1. Le file di posti auto vuoti.',
        'oggetti': [('rampa_su', 140, 238), ('rampa_giu', 884, 238), ('neon_rotto', 330, 76), ('neon_rotto', 690, 76),
                    ('pilastro_garage', 260, 330), ('pilastro_garage', 512, 330), ('pilastro_garage', 764, 330),
                    ('pilastro_garage', 260, 560), ('pilastro_garage', 512, 560), ('pilastro_garage', 764, 560),
                    ('macchia_olio', 400, 300), ('macchia_olio', 620, 520)],
        'luci': [(332, 110, 190), (692, 110, 190), (380, 440, 170), (640, 440, 170)],
        'uscite': {'su': ('dentro', 76, 150, 204, 176), 'giu': ('dentro', 820, 150, 948, 176)},
        'partenza': (140, 300), 'verso': (0, 1)},
    'meridia_garage_2': {
        'titolo': 'Il garage, piano -2', 'W': 1024, 'H': 640, 'seme': 7, 'garage': 'Piano -2. I rottami sparsi.',
        'oggetti': [('rampa_su', 884, 238), ('rampa_giu', 140, 238), ('neon_rotto', 690, 76),
                    ('pilastro_garage', 260, 330), ('pilastro_garage', 764, 330), ('pilastro_garage', 260, 560),
                    ('pilastro_garage', 512, 560), ('pilastro_garage', 764, 560),
                    ('auto_lato_1', 480, 320), ('auto_davanti', 610, 480), ('auto_lato_2', 360, 470),
                    ('auto_dietro', 660, 620), ('macchia_olio', 520, 400)],
        'luci': [(692, 110, 190), (380, 470, 150)],
        'uscite': {'su': ('dentro', 820, 150, 948, 176), 'giu': ('dentro', 76, 150, 204, 176)},
        'partenza': (884, 300), 'verso': (0, 1)},
    'meridia_garage_3': {
        'titolo': 'Il garage, piano -3', 'W': 1024, 'H': 640, 'seme': 8, 'garage': 'Piano -3.',
        'oggetti': [('rampa_su', 140, 238), ('rampa_giu', 884, 238), ('neon_rotto', 500, 76),
                    ('pilastro_garage', 260, 330), ('pilastro_garage', 512, 330), ('pilastro_garage', 764, 330),
                    ('pilastro_garage', 260, 560), ('pilastro_garage', 764, 560)],
        'segnaposto': [(91, 300, 40), (91, 580, 30)],
        'luci': [(502, 110, 170)],
        'uscite': {'su': ('dentro', 76, 150, 204, 176), 'giu': ('dentro', 820, 150, 948, 176)},
        'partenza': (140, 300), 'verso': (0, 1)},
    'meridia_garage_4': {
        'titolo': 'Il garage, piano -4', 'W': 1024, 'H': 640, 'seme': 9,
        'garage': "Piano -4. Il cumulo di macerie che scende ancora, e l'aria che ne sale.",
        'oggetti': [('rampa_su', 884, 238), ('neon_rotto', 690, 76), ('pilastro_garage', 512, 330),
                    ('pilastro_garage', 764, 330), ('pilastro_garage', 512, 560), ('auto_dietro', 300, 530)],
        'segnaposto': [(92, 140, 300)],
        'luci': [(692, 110, 170)],
        'uscite': {'su': ('dentro', 820, 150, 948, 176)},
        'chiuso': [(60, 150, 220, 310)],
        'partenza': (884, 300), 'verso': (0, 1)},
    'meridia_parco': {
        'titolo': 'Il parco', 'W': 1024, 'H': 704, 'seme': 10,
        'terreno': [('erba', (0, 0, 1024, 704))],
        'sentiero': [(0, 400), (150, 410), (300, 380), (450, 420), (600, 470), (760, 450), (900, 380), (1024, 360)],
        'oggetti': [('lampione_rotto', 120, 440), ('foglie', 560, 520), ('foglia', 330, 430)],
        'segnaposto': [(94, 420, 140), (76, 140, 260), (76, 320, 600), (76, 860, 250), (76, 700, 640), (76, 960, 560),
                       (93, 250, 470), (93, 640, 380)],
        'uscite': {'sinistra': ('sinistra', 360, 450)},
        'acqua': (420, 140, 780, 320),
        'partenza': (40, 410), 'verso': (1, 0)},
    'meridia_strada': {
        'titolo': 'La strada principale', 'W': 1280, 'H': 820, 'seme': 11,
        'facciate': [(420, -90, [('edificio', 'pietra', ['vetrina', 'ingresso'], 2, {'seme': 11}),
                                 ('edificio', 'cemento', ['vetrina', 'ingresso', 'vetrina'], 2, {'seme': 12}),
                                 ('edificio', 'mattoni', ['saracinesca', 'ingresso', 'saracinesca'], 2,
                                  {'seme': 13})])],
        'terreno': [('marciapiede', (0, 420, 1280, 820)), ('asfalto', (0, 490, 1280, 710)),
                    ('asfalto', (560, 710, 720, 820))],
        'cordoli': [('riga_sopra', 0, 1280, 490), ('riga_sotto', 0, 560, 710), ('riga_sotto', 720, 1280, 710),
                    ('colonna_sx', 710, 820, 560), ('colonna_dx', 710, 820, 720)],
        'strisce': [('mezzeria_o', 0, 1280, 598)],
        'oggetti': [('tenda_negozio', 428, 300), ('tenda_negozio', 836, 300), ('lampione', 60, 486),
                    ('lampione', 1010, 486), ('pensilina', 440, 486), ('idrante', 560, 488),
                    ('cassetta_posta', 1120, 488), ('taxi', 300, 660), ('berlina', 970, 700), ('buca_1', 700, 640),
                    ('tombino_g', 860, 560), ('caditoia_g', 200, 498), ('crepa_1', 1180, 620), ('giornale_terra', 760, 470),
                    ('lattina', 150, 760)],
        'segnaposto': [(82, 300, 800), (81, 880, 800)],
        'uscite': {'supermercato': ('porta', 632, 420), 'officina': ('porta', 1241, 420),
                   'destra': ('destra', 430, 810), 'giu': ('giu', 576, 704)},
        'partenza': (640, 780), 'verso': (0, -1)},
    'meridia_supermercato': {
        'titolo': 'Il supermercato saccheggiato', 'W': 1024, 'H': 640, 'seme': 12,
        'terreno': [('piastrelle', (0, 0, 1024, 640))], 'interno': 'negozio', 'chiusa': (452, 572),
        'oggetti': [('scaffali_muro', 170, 150), ('scaffali_muro', 512, 150), ('scaffali_muro', 854, 150),
                    ('scaffale_caduto', 330, 330), ('scaffale_caduto', 720, 380), ('carrello', 200, 430),
                    ('carrello', 830, 280), ('carrello', 600, 540), ('cassa_negozio', 240, 590),
                    ('cassa_negozio', 790, 590), ('cassa_chiusa', 910, 450), ('lattina', 450, 470),
                    ('lattina_2', 520, 300), ('foglio_terra', 380, 560)],
        'uscite': {'giu': ('giu', 456, 568)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'meridia_officina': {
        'titolo': "L'officina abbandonata", 'W': 1024, 'H': 640, 'seme': 13,
        'terreno': [('cemento', (0, 0, 1024, 640))], 'interno': 'garage', 'chiusa': (452, 572),
        'oggetti': [('attrezzi_muro', 260, 140), ('attrezzi_muro', 770, 140), ('auto_lato_1', 560, 430),
                    ('banco', 220, 300), ('armadio_attrezzi', 900, 270), ('gomme', 830, 560), ('gomme', 160, 560),
                    ('macchia_olio', 560, 470), ('macchia_olio', 380, 260), ('macchia_2', 700, 330)],
        'uscite': {'giu': ('giu', 456, 568)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'meridia_edicola': {
        'titolo': "L'edicola", 'W': 1024, 'H': 800, 'seme': 14,
        'facciate': [(420, -110, [('edificio', 'pietra', ['vetrina', 'saracinesca'], 2, {'seme': 14}),
                                  ('vuoto', 114, 'passaggio'),
                                  ('edificio', 'mattoni', ['vetrina', 'ingresso', 'saracinesca'], 2,
                                   {'seme': 15})])],
        'terreno': [('marciapiede', (0, 420, 1024, 800)), ('marciapiede', (306, 0, 420, 420)),
                    ('asfalto', (0, 680, 1024, 800))],
        'cordoli': [('riga_sopra', 0, 1024, 680)],
        'oggetti': [('edicola', 610, 600), ('giornali_1', 460, 566), ('giornali_2', 760, 646), ('giornali_3', 470, 646),
                    ('pagina_1', 300, 520), ('pagina_2', 720, 500), ('pagina_3', 560, 662), ('lampione', 120, 676),
                    ('distributore_giornali', 880, 476), ('foglio_terra', 360, 260), ('lattina_2', 380, 120)],
        'uscite': {'sinistra': ('sinistra', 430, 790), 'su': ('su', 306, 420)},
        'partenza': (40, 560), 'verso': (1, 0)},
    'meridia_vicolo': {
        'titolo': 'Il vicolo sul retro', 'W': 1024, 'H': 800, 'seme': 15, 'notte': [],
        'facciate': [(430, -60, [('edificio', 'mattoni', ['saracinesca', 'vetrina'], 3,
                                  {'seme': 16, 'notte': True, 'scale': (1,)}),
                                 ('vuoto', 140, 'passaggio'),
                                 ('edificio', 'mattoni', ['ingresso', 'vetrina'], 3, {'seme': 17, 'notte': True}),
                                 ('edificio', 'cemento', ['vetrina'], 3, {'seme': 18, 'notte': True})])],
        'terreno': [('ciottoli', (0, 430, 1024, 800)), ('ciottoli', (344, 0, 484, 430))],
        'tetti': [(0, 430, 200, 800, ('dx',), [('condizionatore', 90, 160), ('comignolo', 120, 330)]),
                  (824, 430, 1024, 800, ('sx',), [('lucernario', 110, 120), ('cisterna', 120, 360)])],
        'oggetti': [('lampada_muro', 585, 300), ('sacchi_1', 262, 520), ('sacchi_2', 760, 700), ('casse', 286, 700),
                    ('bidone', 746, 524), ('panni', 600, 640, 'sospeso', 190), ('grata_vapore', 380, 650),
                    ('tombino', 690, 470), ('vetri', 520, 600), ('lattina', 640, 740), ('giornale_terra', 300, 600)],
        'segnaposto': [(112, 420, 566), (112, 650, 610), (114, 470, 700), (115, 560, 560)],
        'uscite': {'giu': ('giu', 380, 644), 'su': ('su', 344, 484)},
        'partenza': (512, 760), 'verso': (0, -1)},
    'meridia_quartieri': {
        'titolo': 'I quartieri profondi', 'W': 1280, 'H': 800, 'seme': 16, 'notte': [],
        'facciate': [(430, -40, [('edificio', 'mattoni', ['vetrina', 'ingresso', 'saracinesca'], 3,
                                  {'seme': 21, 'notte': True, 'scale': (2,)}),
                                 ('edificio', 'cemento', ['saracinesca', 'ingresso'], 3, {'seme': 22, 'notte': True}),
                                 ('edificio', 'mattoni', ['ingresso', 'vetrina', 'vetrina'], 3,
                                  {'seme': 23, 'notte': True, 'scale': (0,)})])],
        'terreno': [('marciapiede', (0, 430, 1280, 500)), ('asfalto', (0, 500, 1280, 640)),
                    ('marciapiede', (0, 640, 1280, 700)), ('ciottoli', (440, 700, 600, 800))],
        'tetti': [(0, 700, 440, 800, ('su', 'dx'), [('condizionatore', 120, 70), ('comignolo', 300, 90)]),
                  (600, 700, 1280, 800, ('su', 'sx'), [('lucernario', 200, 80), ('condizionatore', 470, 70)])],
        'cordoli': [('riga_sopra', 0, 1280, 500), ('riga_sotto', 0, 1280, 640)],
        'oggetti': [('neon_cocktail', 262, 330), ('neon_stella', 770, 322), ('insegna_verticale', 1000, 380),
                    ('lampione', 120, 496), ('lampione', 700, 496), ('lampione', 1180, 496), ('cabina', 400, 494),
                    ('sacchi_1', 900, 496), ('casse', 1100, 694), ('idrante', 640, 696),
                    ('distributore_giornali', 300, 696), ('berlina', 860, 626), ('grata_vapore', 520, 566),
                    ('tombino', 1040, 600), ('giornale_terra', 200, 560), ('lattina_2', 980, 670)],
        'uscite': {'giu': ('giu', 456, 584), 'destra': ('destra', 440, 690)},
        'partenza': (520, 760), 'verso': (0, -1)},
    'meridia_viale': {
        'titolo': 'Il viale dei teatri', 'W': 1600, 'H': 880, 'seme': 17, 'notte': [],
        'facciate': [(520, -40, [('edificio', 'mattoni', ['vetrina', 'ingresso'], 3,
                                  {'seme': 31, 'notte': True, 'scale': (0,)}),
                                 ('pezzo', 'cinema'), ('pezzo', 'hotel'),
                                 ('edificio', 'cemento', ['vetrina', 'ingresso'], 3, {'seme': 32, 'notte': True})])],
        'terreno': [('marciapiede', (0, 520, 1600, 600)), ('asfalto', (0, 600, 1600, 780)),
                    ('marciapiede', (0, 780, 1600, 880))],
        'binari': [(0, 1600, 650)],
        'cordoli': [('riga_sopra', 0, 1600, 600), ('riga_sotto', 0, 1600, 780)],
        'oggetti': [('tenda_negozio', 1449, 381), ('neon_freccia', 220, 404), ('lampione', 200, 596),
                    ('lampione', 760, 596), ('lampione', 1300, 596), ('lampione', 480, 876), ('lampione', 1120, 876),
                    ('pensilina', 760, 874), ('cabina', 1400, 870), ('cassetta_posta', 300, 872),
                    ('distributore_giornali', 1520, 872), ('idrante', 980, 598), ('taxi', 520, 728),
                    ('tombino', 420, 630), ('grata_vapore', 1200, 760), ('giornale_terra', 900, 560),
                    ('lattina', 1250, 820)],
        'uscite': {'sinistra': ('sinistra', 520, 880), 'destra': ('destra', 520, 880)},
        'partenza': (60, 700), 'verso': (1, 0)},
    'meridia_piazza': {
        'titolo': 'La piazza della banca', 'W': 1900, 'H': 880, 'seme': 18, 'notte': [],
        'facciate': [(520, 0, [('pezzo', 'banca', {'sopra': 'pietra', 'seme': 42, 'notte': True}),
                               ('edificio', 'pietra', ['saracinesca', 'vetrina', 'saracinesca'], 3,
                                {'seme': 41, 'notte': True}),
                               ('pezzo', 'grattacielo', {'sopra': 'pietra', 'seme': 43, 'notte': True})])],
        'terreno': [('marciapiede', (0, 520, 1900, 760)), ('asfalto', (0, 760, 1900, 880))],
        'cordoli': [('riga_sopra', 0, 1900, 760)],
        'oggetti': [('tavola_calda', 1000, 566), ('metro', 1560, 700), ('lampione', 120, 606), ('lampione', 760, 606),
                    ('lampione', 1320, 606), ('lampione', 1800, 606), ('idrante', 640, 604), ('cabina', 1220, 650),
                    ('berlina', 560, 840), ('taxi', 1380, 836), ('tombino', 300, 820), ('grata_vapore', 1100, 720),
                    ('giornale_terra', 420, 680), ('foglie', 1700, 680)],
        'uscite': {'sinistra': ('sinistra', 520, 880), 'destra': ('destra', 520, 880)},
        'partenza': (60, 700), 'verso': (1, 0)},
    'meridia_jazz': {
        'titolo': 'Il vicolo del jazz', 'W': 1280, 'H': 800, 'seme': 19,
        'notte': [(530, 226, 110, [255, 196, 128]), (576, 400, 80, [255, 184, 104])],
        'facciate': [(400, -30, [('edificio', 'mattoni', ['vetrina', 'saracinesca'], 3, {'seme': 51, 'notte': True}),
                                 ('edificio', 'mattoni', ['saracinesca', 'saracinesca'], 3, {'seme': 52, 'notte': True}),
                                 ('edificio', 'mattoni', ['ingresso', 'vetrina', 'saracinesca'], 3,
                                  {'seme': 53, 'notte': True, 'scale': (1,)})])],
        'terreno': [('ciottoli', (0, 400, 1280, 800))],
        'oggetti': [('jazz', 576, 440), ('neon_freccia', 360, 250), ('lampione_rotto', 1000, 466),
                    ('sacchi_1', 150, 470), ('sacchi_2', 1150, 470), ('casse', 900, 470),
                    ('bidone', 830, 470), ('panni', 1050, 690, 'sospeso', 200),
                    ('ferrovia', 397, 800, 'sospeso', 216), ('ferrovia', 790, 800, 'sospeso', 216),
                    ('ferrovia', 1183, 800, 'sospeso', 216), ('pilone', 200, 800), ('pilone', 593, 800),
                    ('pilone', 986, 800), ('tombino', 760, 640), ('grata_vapore', 300, 600), ('vetri', 1080, 560),
                    ('giornale_terra', 470, 520)],
        'uscite': {'sinistra': ('sinistra', 400, 790)},
        'partenza': (60, 600), 'verso': (1, 0)},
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
          (('meridia_vicolo', 'su'), ('meridia_quartieri', 'giu')),
          (('meridia_quartieri', 'destra'), ('meridia_viale', 'sinistra')),
          (('meridia_viale', 'destra'), ('meridia_piazza', 'sinistra')),
          (('meridia_piazza', 'destra'), ('meridia_jazz', 'sinistra'))]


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


# ---------------------------------------------------------------- i pavimenti, i cordoli, le strisce coi pezzi di Bru
GIORNO_T = {'asfalto': (['asfalto_1', 'asfalto_2', 'asfalto_3', 'asfalto_4'], None),
            'marciapiede': (['lastra_1', 'lastra_2', 'lastra_3', 'lastra_4'], None),
            'cemento': (['cemento_garage_1', 'cemento_garage_2'], None),
            'piastrelle': (['ceramica_1', 'ceramica_2', 'ceramica_3', 'ceramica_4'], None),
            'ciottoli': (['ciottoli_1', 'ciottoli_2', 'ciottoli_3'], None)}
NOTTE_T = {'asfalto': (['asfalto_bagnato_1', 'asfalto_bagnato_2', 'asfalto_bagnato_3', 'asfalto_bagnato_4',
                        'pozzanghera_1', 'pozzanghera_2'], [1, 1, 1, 1, 0.0, 0.0]),
           'marciapiede': (['lastra_n_1', 'lastra_n_2', 'lastra_n_3'], [1, 0.0, 0.5]),
           'cemento': (['cemento_garage_1', 'cemento_garage_2'], None),
           'piastrelle': (['ceramica_1', 'ceramica_2', 'ceramica_3', 'ceramica_4'], None),
           'ciottoli': (['ciottoli_1', 'ciottoli_2', 'ciottoli_3'], None)}
# i cordoli: la riga del pezzo dove comincia la strada (sopra) e la colonna (a lato); i toni di quello disegnato a mano
CORDOLO = {False: {'o': ('cordolo_o', 15), 'v': ('cordolo_v', 10), 'cima': (146, 145, 138), 'faccia': (83, 85, 79),
                   'ombra': (51, 52, 50), 'riga': (178, 181, 171), 'usura': (150, 152, 144)},
           True: {'o': ('cordolo_n_o', 30), 'v': ('cordolo_n_v', 31), 'cima': (126, 134, 134), 'faccia': (66, 69, 70),
                  'ombra': (40, 45, 48), 'riga': (150, 150, 132), 'usura': (118, 120, 112)}}
SCURO = (34, 36, 42)


def cordoli(M, S, notte):
    K = CORDOLO[notte]
    for (lato, a, b, c) in S.get('cordoli', []):
        if lato == 'riga_sopra':                        # il pezzo: marciapiede, la cima, la faccia, la strada
            n, r = K['o']
            mk.lungo_x(M, mk.pz(n), a, b, c - r)
        elif lato == 'riga_sotto':                      # il marciapiede sotto la strada: si vede la cima
            M[c - 1:c, a:b] = K['ombra']
            M[c:c + 4, a:b] = K['cima']
            M[c + 4:c + 5, a:b] = K['faccia']
        elif lato == 'colonna_sx':
            n, r = K['v']
            mk.lungo_y(M, mk.pz(n), a, b, c - r)
        elif lato == 'colonna_dx':                      # lo stesso girato: il marciapiede a destra
            n, r = K['v']
            t = mk.pz(n)[:, ::-1]
            mk.lungo_y(M, t, a, b, c - (t.shape[1] - r))


def strisce(M, S, notte, rng):
    K = CORDOLO[notte]
    for (tipo, a, b, c) in S.get('strisce', []):
        if tipo == 'mezzeria_o' and not notte:
            mk.lungo_x(M, mk.pz('mezzeria'), a, b, c - 9)
        elif tipo == 'mezzeria_v' and not notte:
            mk.lungo_y(M, np.ascontiguousarray(np.rot90(mk.pz('mezzeria'))), a, b, c - 9)
        elif tipo == 'mezzeria_o':
            for x in range(a, b, 64):
                M[c:c + 4, x + 8:x + 40] = K['usura'] if rng.random() < 0.3 else K['riga']
        elif tipo == 'mezzeria_v':
            for y in range(a, b, 64):
                M[y + 8:y + 40, c:c + 4] = K['usura'] if rng.random() < 0.3 else K['riga']
        elif tipo == 'zebra_o':                         # le strisce pedonali di traverso (bande verticali)
            for x in range(a + 12, b - 12, 28):
                M[c:c + 44, x:x + 14] = K['usura'] if rng.random() < 0.25 else K['riga']
        elif tipo == 'zebra_v':
            for y in range(a + 12, b - 12, 28):
                M[y:y + 14, c - 22:c + 22] = K['usura'] if rng.random() < 0.25 else K['riga']
    for (x0, x1, y) in S.get('binari', []):            # i binari del tram
        mk.lungo_x(M, mk.pz('binari_o'), x0, x1, y)


def garage(M, S, W, H):
    """un piano del garage: il muro di cemento in fondo (il pezzo di Bru), il pavimento a lastre, i posti auto"""
    m = np.ones((H, W), bool)
    mk.riempi(M, m, GIORNO_T['cemento'][0], S['seme'])
    mk.lungo_x(M, mk.pz('muro_garage'), 0, W, 0)
    h = mk.pz('muro_garage').shape[0]
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)
    for y0 in (220, 450):                               # due file di posti auto: le righe consumate
        for x in range(96, W - 80, 84):
            M[y0:y0 + 110, x:x + 3] = CORDOLO[False]['usura']
        M[y0 + 108:y0 + 111, 96:W - 80] = CORDOLO[False]['usura']
    return h


def interno(M, cammina, S, W, H):
    """il negozio o l'officina: il muro di fondo (dei pezzi di Bru), i muri di lato e davanti visti dall'alto"""
    a, b = S['chiusa']
    M[:12] = SCURO
    if S['interno'] == 'negozio':
        sx, dx, mu = mk.pz('muro_negozio_sx'), mk.pz('muro_negozio_dx'), mk.pz('muro_negozio')
        mk.lungo_x(M, mu, 15 + sx.shape[1], W - 15 - dx.shape[1], 10)
        mk.incolla(M, sx, 15, 10)
        mk.incolla(M, dx, W - 15 - dx.shape[1], 10)
        h = 10 + mu.shape[0]
    else:
        mu = mk.pz('muro_garage')
        mk.lungo_x(M, mu, 15, W - 15, 12)
        h = 12 + mu.shape[0]
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.82).astype(np.uint8)
    mk.lungo_y(M, mk.pz('bordo_sx'), 0, H, 0)
    mk.lungo_y(M, mk.pz('bordo_dx'), 0, H, W - mk.pz('bordo_dx').shape[1])
    f = mk.pz('bordo_fronte')
    mk.lungo_x(M, f, 0, a, H - f.shape[0])
    mk.lungo_x(M, f, b, W, H - f.shape[0])
    for n, x, y in (('so', 0, H - 15), ('se', W - 15, H - 15), ('no', 0, 0), ('ne', W - 15, 0)):
        mk.incolla(M, mk.pz('bordo_angolo_' + n), x, y)
    cammina[:h + 8] = False
    cammina[:, :24] = False
    cammina[:, W - 24:] = False
    cammina[H - 22:, :a + 8] = False
    cammina[H - 22:, b - 8:] = False


def ostacolo(nome, x, y, w, h):
    if nome in ('lampione', 'lampione_rotto'):
        return (x - 8, y - 10, x + 8, y + 3)
    if nome == 'pilone':
        return (x - w // 2 + 4, y - 18, x + w // 2 - 4, y + 3)
    if nome in ('taxi', 'berlina', 'auto_lato_1', 'auto_lato_2'):
        return (x - w // 2 + 8, y - min(52, h // 2), x + w // 2 - 8, y + 3)
    if nome in ('auto_davanti', 'auto_dietro'):
        return (x - w // 2 + 4, y - min(48, h // 2), x + w // 2 - 4, y + 3)
    if nome == 'tavola_calda':
        return (x - w // 2 + 6, y - 64, x + w // 2 - 6, y + 3)
    if nome == 'metro':
        return (x - w // 2 + 4, y - int(h * 0.8), x + w // 2 - 4, y + 3)
    if nome == 'pensilina':
        return (x - w // 2 + 6, y - 28, x + w // 2 - 6, y + 3)
    if nome == 'edicola':
        return (x - w // 2 + 6, y - 54, x + w // 2 - 6, y + 3)
    return (x - int(w * 0.4), y - min(36, max(8, h // 3)), x + int(w * 0.4), y + 3)


def luci_palazzo(nome, x0, y0):
    """le luci di un palazzo grande: i gruppi di pixel caldi e chiari (le lampadine, le finestre accese), quelli
    verdeacqua e rossi (i neon)"""
    t = mk.pz(nome).astype(int)
    r, g, b, a = t[..., 0], t[..., 1], t[..., 2], t[..., 3] > 0
    tipi = [((r > 200) & (g > 150) & (b < 175) & (r - b > 40) & a, mk.FINESTRA),
            ((r > 226) & (g > 214) & (b > 160) & a, [255, 226, 168]),
            ((g > 165) & (b > 140) & (r < 130) & a, mk.NEON['neon_cocktail']),
            ((r > 190) & (g < 96) & (b < 110) & a, mk.NEON['neon_freccia'])]
    out = []
    m = tipi[1][0]                                      # le lampadine dell'insegna: una luce sola nel mezzo (niente lobi)
    if m.sum() >= 12:
        ys, xs = np.nonzero(m)
        out.append((x0 + int((xs.min() + xs.max()) / 2), y0 + int((ys.min() + ys.max()) / 2),
                    int(min(170, 0.62 * (xs.max() - xs.min()))), tipi[1][1]))
    for j, (m, col) in enumerate(tipi):
        if j == 1:
            continue
        lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=6))
        for i, s in enumerate(ndimage.find_objects(lab)):
            q = (lab[s] == i + 1) & m[s]
            k = int(q.sum())
            if k < 6:
                continue
            ys, xs = np.nonzero(q)
            out.append((x0 + s[1].start + int(xs.mean()), y0 + s[0].start + int(ys.mean()),
                        int(min(130, 40 + 4 * np.sqrt(k))), col))
    return out


def vapore(x, y, seme):
    h = (mk.caso(x, y, seme) % 1000) / 1000
    return {'x': int(x), 'y': int(y), 'dx': 0.0, 'dy': -1.0, 'periodo': round(9 + 10 * h, 2),
            'fase': round(13 * ((h * 7.31) % 1), 2), 'soffia': 2.4, 'vita': 2.6, 'forza': 24, 'largo': 18, 'sale': 22,
            'alfa': 0.3, 'colore': [188, 196, 210]}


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
    notte = 'notte' in S
    TT = NOTTE_T if notte else GIORNO_T
    M = np.zeros((H, W, 3), np.uint8)
    M[:] = SCURO
    cammina = np.ones((H, W), bool)
    if S.get('garage'):
        h = garage(M, S, W, H)
        cammina[:h + 12] = False
    for mat, (x0, y0, x1, y1) in S.get('terreno', []):
        m = np.zeros((H, W), bool)
        m[max(0, y0):y1, max(0, x0):x1] = True
        if mat == 'erba':
            M[m] = erba(H, W, 700 + S['seme'])[m]
        else:
            nomi, pesi = TT[mat]
            mk.riempi(M, m, nomi, S['seme'] * 31 + x0 + y0, pesi)
    if S.get('sentiero'):
        sentiero(M, S['sentiero'], rng)
    if S.get('profilo'):                                 # lassu' la citta' sotto la nube, la cima della collina mossa
        t = mk.pz('profilo')
        xs = np.arange(W)
        onda = S['profilo'] + np.round(5 * np.sin(xs / 41) + 3 * np.sin(xs / 17 + 1.3) + 2 * np.sin(xs / 6.7))
        m = np.arange(H)[:, None] < onda[None, :]
        mk.incolla(M, t, 0, 0, m)
    cordoli(M, S, notte)
    strisce(M, S, notte, rng)
    if S.get('interno'):
        interno(M, cammina, S, W, H)
    for (x0, y0, x1, y1, lati, sopra) in S.get('tetti', []):
        T = mk.tetto(x1 - x0, y1 - y0, lati, sopra)
        mk.incolla(M, np.dstack([T, np.full(T.shape[:2], 255, np.uint8)]), x0, y0)
        cammina[max(0, y0 - (8 if 'su' in lati else 0)):y1 + (10 if 'giu' in lati else 0),
                max(0, x0 - (10 if 'sx' in lati else 0)):x1 + (10 if 'dx' in lati else 0)] = False
    porte, finestre = [], []
    for (y_f, x0, voci) in S.get('facciate', []):
        p, f, tratti = mk.fila(M, y_f, voci, x0)
        porte += p
        finestre += f
        cammina[:y_f + 6] = False
        for a, b, v in tratti:
            if v[0] == 'vuoto' and 'passaggio' in v:
                cammina[:y_f + 6, max(0, a + 14):b - 14] = True
    for k, u in S['uscite'].items():                    # le porte delle uscite sono porte dei palazzi
        if u[0] == 'porta':
            assert any(abs(px - u[1]) <= 4 and py == u[2] for px, py in porte), (nome, k, porte)
    # i pezzi di Bru
    pezzi, ostacoli, luci, getti = [], [], [], []
    for o in S.get('oggetti', []):
        n, x, y = o[:3]
        t = mk.pz(n)
        h, w = t.shape[:2]
        f = mk.GM + n + '.png'
        if len(o) > 3 and o[3] == 'sospeso':            # appeso in alto: ci si passa sotto
            pezzi.append([f, x, y, w // 2, h + o[4]])
        elif mk.el(n)['tipo'] == 'in_piedi':
            pezzi.append([f, x, y, w // 2, h - 1])
            ostacoli.append(ostacolo(n, x, y, w, h))
        else:                                           # sul muro o per terra: cotti nella mappa
            mk.incolla(M, t, x - w // 2, y - h)
            if n == 'jazz':                             # la scala che scende al jazz club: le ringhiere
                cammina[:y + 4, x - w // 2:x + w // 2] = False
        if notte:
            luci += mk.luci_pezzo(n, x, y)
            if n in ('tavola_calda',):
                luci += luci_palazzo(n, x - w // 2, y - h)
            if n in ('tombino', 'grata_vapore'):
                getti.append(vapore(x, y - h // 2, S['seme']))
    if notte:
        for (y_f, x0, voci) in S.get('facciate', []):
            x = x0
            for v in voci:                              # le luci dei palazzi grandi
                if v[0] == 'pezzo':
                    t = mk.pz(v[1])
                    luci += luci_palazzo(v[1], x, y_f + mk.SOTTO.get(v[1], 0) - t.shape[0])
                    x += t.shape[1]
                elif v[0] == 'vuoto':
                    x += v[1]
                else:
                    x += mk.larghezza(v[1]) * len(v[2])
        luci += [(fx, fy, 46, mk.FINESTRA) for fx, fy in finestre]
        luci += [tuple(q) for q in S['notte']]
    # i segnaposto di quello che manca ancora
    elenco = []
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
            mk.incolla(M, b, x, y)
            if dove == 'muro':
                cammina[max(0, y):y + h, max(0, x):x + w] = False
    for x0, y0, x1, y1 in ostacoli:
        cammina[max(0, y0):y1, max(0, x0):x1] = False
    if S.get('panorama'):
        cammina[:S['panorama'] + 12] = False
    for (x0, y0, x1, y1) in S.get('chiuso', []):
        cammina[y0:y1, x0:x1] = False
    uscite = {k: uscita(S, k, u) for k, u in S['uscite'].items()}
    for k, u in uscite.items():                         # le porte e le rampe: ci si arriva
        if S['uscite'][k][0] == 'porta':
            x0, y0, x1, y1 = u['rett']
            cammina[y0:y1 + 14, x0:x1] = True
    lab, n = ndimage.label(cammina)
    px, py = S['partenza']
    if prove:
        os.makedirs(prove, exist_ok=True)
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
    meta = {'_nota': S['titolo'] + ', a Meridia: fatto da strumenti/livelli/meridia.py coi pezzi di Bru '
                                   '(meridia_pezzi.py) e i segnaposto di quelli che mancano.',
            'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
            'verso': list(S['verso']), 'nuvole': False, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
    if S.get('panorama'):                                # lassu' il paesaggio lontano
        meta['panorama'] = [[0, S['panorama']]]
    if S.get('interno'):
        meta['grotta'] = True                            # dentro: niente nuvole
    import caverna as cv
    if S.get('garage'):                                  # al buio, coi neon che nessuno ha mai spento
        luce = np.where(np.arange(H)[:, None] < 138, np.clip((np.arange(H)[:, None] - 98) / 40.0, 0, 1), 1.0)
        luce = luce * np.ones((1, W))
        Image.fromarray(np.round(255 * luce).astype(np.uint8), 'L').save(os.path.join(ART, nome + '_luce.png'))
        meta['luce'] = nome + '_luce.png'
        meta['grotta'] = True
        buio = dict(cv.BUIO, ambiente=[92, 96, 116], morbida=True)
        buio.pop('giorno', None)
        buio['luci'] = [{'x': x, 'y': y, 'r': r, 'colore': FREDDA, 'fase': round((i * 0.381) % 1, 3)}
                        for i, (x, y, r) in enumerate(S.get('luci', []))]
        meta['buio'] = buio
    if notte:                                            # la notte del centro: blu fredda, le luci calde, i neon
        buio = {k: v for k, v in cv.BUIO.items() if k not in ('giorno', 'nebbia')}
        buio.update(NOTTE)
        buio['luci'] = [{'x': int(x), 'y': int(y), 'r': int(r), 'colore': list(c), 'fase': round((i * 0.381) % 1, 3)}
                        for i, (x, y, r, c) in enumerate(luci)]
        meta['buio'] = buio
        if getti:
            meta['getti'] = getti
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        s = Image.fromarray(M).convert('RGBA')
        for pz_ in sorted(pezzi, key=lambda q: q[2]):
            t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
            s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4])) if pz_[1] - pz_[3] >= 0 and \
                pz_[2] - pz_[4] >= 0 else _incolla_pil(s, t, pz_[1] - pz_[3], pz_[2] - pz_[4])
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
          'luci', len(luci), 'getti', len(getti), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
    return uscite


def _incolla_pil(s, t, x, y):
    """un pezzo che esce dalla mappa (in alto o a sinistra) nell'anteprima"""
    a0, b0 = max(0, -x), max(0, -y)
    if a0 >= t.width or b0 >= t.height:
        return
    s.alpha_composite(t.crop((a0, b0, t.width, t.height)), (max(0, x), max(0, y)))


NOTTE = {'ambiente': [70, 80, 112], 'tinta': 0.55, 'morbida': True, 'tremolio': {'forza': 0.12, 'freq': [0.35, 0.9, 2.1]},
         'anelli': [[0.53, 0.52], [0.74, 0.2]]}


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
