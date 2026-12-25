"""I Cunicoli di Jondoh, la Rocca di Ossidiana (data/vuoti/rocca_ossidiana.json). Dicembre 2026, Bru: "Programmiamo
gia anche i cunicoli di jondo e la grande citta per favore". Le stanze della zona del gioco coi suoi collegamenti
(mappa_dungeon.connessioni), piu' le tre oltre il ponte (la cripta, l'altare, il trono marcio di Jongo Dongo):
- fatte con le tessere della caverna (il foglio 152 di Bru, tessere_caverna.py: "dentro edifici e caverne ... lo stesso
  identico tileset"), come la caverna segreta, a stanze e corridoi;
- nei colori dell'ossidiana dei testi ("il corridoio scende, tagliato nella roccia nera", "una leggera polvere grigia,
  come un fondo sabbioso, ricopre il terreno"): la roccia nera e viola coi riflessi freddi, la polvere grigia per terra,
  i sassi schegge d'ossidiana (OSSIDIANA, POLVERE: solo i colori cambiano, le forme sono quelle del foglio);
- al buio come la caverna segreta (la luce viene da Lei, dai cristalli, dalle torce e dalle candele dei segnaposto),
  e dal varco alle spalle una luce fredda che entra dalla bocca;
- i segnaposto numerati (casa_stanze.blocco) dove manca un elemento: 48-73, la lista in cunicoli_segnaposto.json.
Scrive per ogni stanza la mappa, _passi, _prato, _fiori.json, _pezzi.json, _luce.png e il .json; i pezzi in
art/livelli/pezzi/cunicoli/; le uscite in cunicoli_collegamenti.json (costruisci.py le aggiunge).

  /usr/bin/python3 -I strumenti/livelli/cunicoli.py [cartella_anteprime]       (1 min)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import tessere_caverna as tc                     # noqa: E402
import caverna as cv                             # noqa: E402
import casa_stanze as cs                         # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
REL = 'pezzi/cunicoli/'
NOTA = 'Scritto da strumenti/livelli/cunicoli.py: non toccare a mano.'

# i segnaposto (numero: nome corto, cosa serve, larghezza, altezza alla scala di Lei, dove sta)
SEGNAPOSTO = {
    48: ('Il varco', "il varco: un taglio di luce fredda nella parete nera, alle spalle", 64, 96, 'in_piedi'),
    52: ('Zaino', 'zaino di qualcuno piu\' sfortunato', 28, 24, 'in_piedi'),
    53: ('Luccica', 'qualcosa che luccica incastrato fra due sporgenze di ossidiana', 40, 40, 'muro'),
    54: ('Sacco cucito', 'sacco cucito in modo primitivo', 40, 44, 'in_piedi'),
    55: ('Cadaveri', 'cadaveri disposti in fila (per terra)', 120, 56, 'terra'),
    58: ('Pergamene', 'pergamene incomprensibili per terra', 56, 28, 'terra'),
    61: ('Yara', 'Yara, la sopravvissuta (in piedi, la schiena contro la roccia)', 40, 74, 'in_piedi'),
    62: ('Brilla', 'l\'oggetto brillante per terra (la bomba artigianale)', 20, 14, 'terra'),
    63: ('Cargo', 'cargo arrugginito, mezzo sepolto nella sabbia nera', 320, 150, 'in_piedi'),
    67: ('L\'abominio', 'l\'abominio che cammina nella cripta senza arrivare da nessuna parte', 64, 96, 'in_piedi'),
    70: ('Scalinata', 'scalinata che scende verso una luce rossastra (per terra)', 64, 112, 'terra'),
    71: ('Il trono marcio', 'il trono marcio', 160, 170, 'in_piedi'),
    72: ('Jongo Dongo', 'Jongo Dongo, il capo maledetto', 80, 110, 'in_piedi'),
}
# v192: 49-51, 56, 57, 59, 60, 64-66, 68, 69 e 73 sono diventati i pezzi dei fogli 73 e 74 di Bru (le nicchie, i graffi,
# le buche, il ponte; dal 104 gli oggetti: carrelli, attrezzi, gabbie, catene, bracieri, lanterne, l'altare)
cs.SEGNAPOSTO.update(SEGNAPOSTO)

# l'ossidiana: la roccia (bruna nel foglio) per luce sulla rampa nera e viola, coi riflessi freddi in cima; la
# polvere grigia per terra (i ciottoli del foglio, meno contrastati); il vuoto nero freddo
OSSIDIANA = ([20, 48, 76, 104, 132, 160, 196],
             [(9, 8, 14), (18, 15, 27), (29, 25, 42), (42, 37, 60), (59, 53, 82), (84, 78, 112), (128, 124, 164)])
POLVERE = ([60, 84, 104, 122, 150],
           [(50, 48, 52), (72, 70, 74), (92, 89, 92), (110, 106, 107), (140, 135, 132)])
VUOTO = (8, 7, 12)
CONTRASTO_PAVIMENTO = 0.65

# il buio dei cunicoli: come la caverna segreta, il buio appena piu' chiaro (l'ossidiana e' nera)
BUIO = dict(cv.BUIO, ambiente=[100, 104, 134], morbida=True)  # le luci sfumano, senza anelli (Bru li odia); v193: il foglio 75 e' piu' scuro
BUIO.pop('giorno', None)
FREDDA = [176, 206, 255]          # la luce del varco e del vento dalla superficie
CALDA = [255, 176, 96]            # le torce e le candele
ROSSA = [232, 72, 56]             # la luce rossastra del trono

# le stanze: la pianta (rettangoli di pavimento, x0, y0, x1, y1), le uscite (chiave: rettangolo che tocca il bordo),
# i segnaposto (numero, x, y: in piedi il piede, sul muro e per terra l'angolo in alto a sinistra), i cristalli
# (pezzo del catalogo, colori, x, y del piede), le luci (x, y, raggio, colore), la partenza
STANZE = {
    'cunicoli_varco': {
        'titolo': 'Il varco', 'W': 832, 'H': 640, 'seme': 1,
        'pianta': {'bocca': (384, 512, 448, 640), 'camera': (192, 288, 640, 512), 'su': (384, 0, 448, 288)},
        'uscite': {'su': 'su'},
        'segnaposto': [(48, 416, 612)],
        'oggetti': [('piccone', 262, 476)],
        'luci': [(416, 600, 150, FREDDA)],
        'giorno': {'bocca': [384, 448, 512, 640], 'colore': [196, 220, 255]},
        'partenza': (416, 470), 'verso': (0, -1)},
    'cunicoli_corridoio': {
        'titolo': 'Il corridoio di ossidiana', 'W': 1024, 'H': 672, 'seme': 2,
        'pianta': {'galleria': (0, 288, 1024, 512), 'giu': (480, 512, 544, 672)},
        'uscite': {'sinistra': 'galleria', 'destra': 'galleria', 'giu': 'giu'},
        'decali': [('bocca_1', 196, 288), ('bocca_2', 846, 288), ('imbocco', 520, 288), ('graffi', 300, 236),
                   ('graffi_lunghi', 590, 232), ('macchia_nera', 452, 452), ('macchia_nera', 688, 380)],
        'oggetti': [('lanterna_muro', 382, 292), ('lanterna_muro', 680, 292), ('carrello', 840, 470),
                    ('piccone_pala', 150, 340)],
        'partenza': (512, 620), 'verso': (0, -1)},
    'cunicoli_fossa': {
        'titolo': 'La fossa oscura', 'W': 896, 'H': 672, 'seme': 3,
        'pianta': {'fossa': (128, 320, 640, 608), 'su': (448, 64, 512, 320), 'a_destra': (448, 64, 896, 128)},
        'uscite': {'destra': 'a_destra'},
        'decali': [('nicchia', 262, 404), ('buca_1', 352, 478), ('buca_2', 214, 492), ('pozza', 400, 412)],
        'segnaposto': [(52, 300, 590), (53, 170, 262)],
        'cristalli': [('caverna_38', 'blu', 176, 396), ('caverna_30', 'blu', 588, 590), ('caverna_39', 'lilla', 600, 396),
                      ('caverna_38', 'lilla', 170, 590)],
        'luci': [(190, 282, 60, [214, 232, 255])],
        'partenza': (860, 100), 'verso': (-1, 0)},
    'cunicoli_raccolto': {
        'titolo': 'La sala del raccolto', 'W': 1024, 'H': 640, 'seme': 4,
        'pianta': {'sala': (192, 320, 832, 576), 'su_sx': (384, 64, 448, 320), 'a_sinistra': (0, 64, 448, 128),
                   'su': (576, 0, 640, 320)},
        'uscite': {'sinistra': 'a_sinistra', 'su': 'su'},
        'segnaposto': [(54, 360, 560), (54, 730, 556), (54, 300, 470), (54, 690, 470), (55, 400, 420), (55, 560, 482)],
        'oggetti': [('gabbia', 244, 404), ('gabbia', 790, 410), ('gabbia_piccola', 520, 384), ('lanterna', 650, 336)],
        'partenza': (40, 100), 'verso': (1, 0)},
    'cunicoli_lamento': {
        'titolo': 'La sala del lamento', 'W': 1024, 'H': 704, 'seme': 5,
        'pianta': {'sala': (192, 320, 832, 576), 'giu': (576, 576, 640, 704), 'su_sx': (384, 64, 448, 320),
                   'a_sinistra': (0, 64, 448, 128), 'su': (576, 0, 640, 320)},
        'uscite': {'giu': 'giu', 'sinistra': 'a_sinistra', 'su': 'su'},
        'decali': [('graffi_lunghi', 200, 262), ('graffi_lunghi', 452, 258), ('graffi_lunghi', 660, 262)],
        'segnaposto': [(58, 470, 470)],
        'oggetti': [('gabbia_appesa', 300, 440), ('gabbia_appesa', 742, 430), ('braciere_appeso', 520, 384),
                    ('catene', 250, 360), ('gogna', 400, 540)],
        'partenza': (608, 660), 'verso': (0, -1)},
    'cunicoli_ponte': {
        'titolo': 'Il grande ponte marcio', 'W': 1280, 'H': 640, 'seme': 6,
        'pianta': {'vicino': (832, 224, 1280, 512), 'su': (1024, 0, 1088, 224), 'ponte': (288, 320, 832, 384),
                   'lontano': (0, 224, 288, 512)},
        'ponte': 'ponte',
        'uscite': {'destra': 'vicino', 'su': 'su', 'sinistra': 'lontano'},
        'oggetti': [('lanterna_palo', 872, 304), ('lanterna_palo', 246, 304)],
        'partenza': (1240, 400), 'verso': (-1, 0)},
    'cunicoli_bivio': {
        'titolo': 'Il bivio dei cunicoli', 'W': 1024, 'H': 768, 'seme': 7,
        'pianta': {'camera': (192, 288, 832, 448), 'su_a': (384, 0, 448, 288), 'su_b': (576, 0, 640, 288),
                   'giu': (384, 448, 448, 768), 'giu_dx': (640, 448, 704, 640), 'a_destra': (640, 640, 1024, 704)},
        'uscite': {'sinistra_su': 'su_a', 'destra_su': 'su_b', 'giu': 'giu', 'destra': 'a_destra'},
        'decali': [('imbocco', 290, 288), ('imbocco', 736, 288), ('braci_bitume', 486, 356)],
        'oggetti': [('faro', 770, 404), ('carriola', 274, 424)],
        'partenza': (416, 720), 'verso': (0, -1)},
    'cunicoli_sinistra': {
        'titolo': 'Il cunicolo di sinistra', 'W': 1024, 'H': 640, 'seme': 8,
        'pianta': {'giu': (656, 448, 720, 640), 'camera': (256, 320, 832, 448), 'su': (448, 64, 512, 320),
                   'a_sinistra': (0, 64, 512, 128)},
        'uscite': {'giu': 'giu', 'sinistra': 'a_sinistra'},
        'decali': [('bocca_2', 330, 320), ('graffi', 640, 268)],
        'oggetti': [('lanterna', 570, 424)],
        'luci': [(10, 96, 170, CALDA)],
        'partenza': (688, 600), 'verso': (0, -1)},
    'cunicoli_destra': {
        'titolo': 'Il cunicolo di destra', 'W': 1024, 'H': 640, 'seme': 9,
        'pianta': {'giu': (384, 448, 448, 640), 'camera': (192, 288, 832, 448), 'su': (576, 0, 640, 288)},
        'uscite': {'giu': 'giu', 'su': 'su'},
        'decali': [('imbocco', 260, 288), ('imbocco', 760, 288)],
        'oggetti': [('martello', 330, 404), ('casse', 690, 420), ('trivella_treppiede', 480, 330)],
        'luci': [(608, 10, 190, FREDDA)],
        'partenza': (416, 600), 'verso': (0, -1)},
    'cunicoli_piazza': {
        'titolo': 'La piazza sotterranea', 'W': 1024, 'H': 704, 'seme': 10,
        'pianta': {'piazza': (128, 320, 896, 640), 'su': (640, 64, 704, 320), 'a_destra': (640, 64, 1024, 128)},
        'uscite': {'destra': 'a_destra'},
        'segnaposto': [(61, 330, 520), (62, 560, 520)],
        'oggetti': [('braciere', 262, 424), ('braciere', 770, 424), ('lanterna', 520, 612), ('carriola', 190, 600),
                    ('casse', 834, 614)],
        'partenza': (990, 100), 'verso': (-1, 0)},
    'cunicoli_cargo': {
        'titolo': 'Il cargo abbandonato', 'W': 1024, 'H': 640, 'seme': 11, 'fuori': True,
        'pianta': {'spiazzo': (128, 160, 896, 512), 'giu': (448, 512, 512, 640)},
        'uscite': {'giu': 'giu'},
        'segnaposto': [(63, 540, 360)],
        'oggetti': [('casse', 250, 300), ('casse', 790, 462), ('carrello', 330, 462), ('piccone_pala', 820, 300),
                    ('trivella', 236, 420), ('carriola', 700, 232)],
        'partenza': (480, 600), 'verso': (0, -1)},
    'cunicoli_cripta': {
        'titolo': 'La cripta', 'W': 1024, 'H': 640, 'seme': 12,
        'pianta': {'galleria': (192, 288, 1024, 448), 'giu': (384, 448, 448, 640)},
        'uscite': {'destra': 'galleria', 'giu': 'giu'},
        'segnaposto': [(67, 660, 410)],
        'oggetti': [('runa', 560, 320), ('runa', 870, 424), ('altare_teschio', 740, 330), ('lanterna', 400, 330)],
        'cristalli': [('caverna_38', 'lilla', 236, 330)],
        'partenza': (990, 380), 'verso': (-1, 0)},
    'cunicoli_altare': {
        'titolo': "L'altare dei sacrifici", 'W': 1024, 'H': 704, 'seme': 13,
        'pianta': {'su': (448, 0, 512, 256), 'sala': (192, 256, 832, 544), 'giu': (448, 544, 512, 704)},
        'uscite': {'su': 'su', 'giu': 'giu'},
        'decali': [('pentacolo', 611, 380), ('macchia_rossa', 360, 430), ('macchia_rossa', 712, 478)],
        'segnaposto': [(70, 448, 576)],
        'oggetti': [('altare', 640, 336), ('lanterna_palo', 556, 354), ('lanterna_palo', 724, 354),
                    ('tubo_sangue', 300, 292)],
        'luci': [(480, 704, 200, ROSSA)],
        'partenza': (480, 40), 'verso': (0, 1)},
    'cunicoli_trono': {
        'titolo': 'Il trono marcio', 'W': 1024, 'H': 704, 'seme': 14,
        'pianta': {'su': (448, 0, 512, 224), 'sala': (128, 224, 896, 608)},
        'uscite': {'su': 'su'},
        'segnaposto': [(71, 512, 380), (72, 512, 500)],
        'oggetti': [('braciere', 330, 364, ROSSA), ('braciere', 694, 364, ROSSA), ('catene', 230, 330),
                    ('catene', 790, 330), ('filo_spinato', 260, 560), ('tavolo', 770, 560)],
        'luci_segnaposto': {71: (260, ROSSA)},
        'partenza': (480, 40), 'verso': (0, 1)},
}

# i passaggi (data/vuoti/rocca_ossidiana.json, connessioni; e oltre il ponte la cripta, l'altare, il trono)
LEGAMI = [(('cunicoli_varco', 'su'), ('cunicoli_corridoio', 'giu')),
          (('cunicoli_corridoio', 'sinistra'), ('cunicoli_fossa', 'destra')),
          (('cunicoli_corridoio', 'destra'), ('cunicoli_raccolto', 'sinistra')),
          (('cunicoli_raccolto', 'su'), ('cunicoli_lamento', 'giu')),
          (('cunicoli_lamento', 'su'), ('cunicoli_bivio', 'destra')),
          (('cunicoli_lamento', 'sinistra'), ('cunicoli_ponte', 'destra')),
          (('cunicoli_bivio', 'giu'), ('cunicoli_ponte', 'su')),
          (('cunicoli_bivio', 'sinistra_su'), ('cunicoli_sinistra', 'giu')),
          (('cunicoli_bivio', 'destra_su'), ('cunicoli_destra', 'giu')),
          (('cunicoli_sinistra', 'sinistra'), ('cunicoli_piazza', 'destra')),
          (('cunicoli_destra', 'su'), ('cunicoli_cargo', 'giu')),
          (('cunicoli_ponte', 'sinistra'), ('cunicoli_cripta', 'destra')),
          (('cunicoli_cripta', 'giu'), ('cunicoli_altare', 'su')),
          (('cunicoli_altare', 'giu'), ('cunicoli_trono', 'su'))]

COLORI_CRISTALLO = {'blu': {'pietra': 'acqua', 'chioma': 'acqua', 'muschio': 'acqua'},
                    'lilla': {'pietra': 'viola', 'chioma': 'viola', 'muschio': 'viola', 'acqua': 'viola'}}


def rampa(lum, punti):
    xs, cols = punti
    cols = np.array(cols, float)
    return np.stack([np.interp(lum, xs, cols[:, k]) for k in range(3)], -1)


def ossidiana(out, pav):
    """i colori dell'ossidiana: la roccia e i sassi (bruni nel foglio) sulla rampa nera e viola, il pavimento sulla
    polvere grigia, meno contrastato; il vuoto nero freddo. Ogni colore diventa un colore solo (niente sfumature nuove)"""
    a = np.round(out).astype(int)
    piatto = a.reshape(-1, 3)
    cols, inv = np.unique(piatto, axis=0, return_inverse=True)
    lum = cols @ np.array([0.299, 0.587, 0.114])
    nero = np.abs(cols - tc.NERO).sum(1) < 4
    bruno = cols[:, 0] > cols[:, 1] + 6
    nuovi = np.zeros_like(cols, dtype=float)
    # i colori del pavimento: quelli che stanno dove c'e' pavimento e non sono bruni
    sul_pav = np.zeros(len(cols), bool)
    sul_pav[np.unique(inv.reshape(a.shape[:2])[pav])] = True
    pav_c = sul_pav & ~bruno & ~nero
    medio = np.median(lum[pav_c]) if pav_c.any() else 100
    nuovi[pav_c] = rampa(medio + CONTRASTO_PAVIMENTO * (lum[pav_c] - medio), POLVERE)
    roccia = ~pav_c & ~nero
    nuovi[roccia] = rampa(lum[roccia], OSSIDIANA)
    nuovi[nero] = VUOTO
    return np.round(nuovi).astype(np.uint8)[inv.reshape(-1)].reshape(a.shape)


def uscite_di(S):
    """le uscite: ogni rettangolo della pianta che tocca un bordo della mappa; la striscia sul bordo e dove si arriva"""
    W, H = S['W'], S['H']
    out = {}
    for chiave, nome in S['uscite'].items():
        x0, y0, x1, y1 = S['pianta'][nome]
        if chiave.startswith('sinistra') and x0 == 0 and not chiave.endswith('_su'):
            out[chiave] = {'rett': [0, y0 + 12, 12, y1 - 10], 'entrata': [30, (y0 + y1) // 2 + 4], 'verso': [1, 0]}
        elif chiave.startswith('destra') and x1 == W and not chiave.endswith('_su'):
            out[chiave] = {'rett': [W - 12, y0 + 12, W, y1 - 10], 'entrata': [W - 30, (y0 + y1) // 2 + 4],
                           'verso': [-1, 0]}
        elif y0 == 0:
            out[chiave] = {'rett': [x0 + 14, 0, x1 - 14, 12], 'entrata': [(x0 + x1) // 2, 44], 'verso': [0, 1]}
        elif y1 == H:
            out[chiave] = {'rett': [x0 + 14, H - 12, x1 - 14, H], 'entrata': [(x0 + x1) // 2, H - 40],
                           'verso': [0, -1]}
        else:
            raise ValueError((S['titolo'], chiave, nome))
    return out


def salva_pezzo(nome, a):
    os.makedirs(os.path.join(ART, REL), exist_ok=True)
    Image.fromarray(np.clip(np.round(np.asarray(a, float)), 0, 255).astype(np.uint8)).save(
        os.path.join(ART, REL + nome + '.png'))
    return REL + nome + '.png'


# ---------------------------------------------------------------- le gallerie (il foglio 73 di Bru)
# Bru (dicembre 2026), dopo il prompt per le gallerie: i pezzi del foglio 73 (jondoh_pezzi.py) a pixel della scala di Lei.
# Le stanze e i corridoi della pianta: il pavimento di lastre grigie (cucito a pezze senza giunture dalla tessera), il
# buio della roccia attorno, sopra le sale la parete di pietre viola con le colate di bitume (coi suoi due capi), sopra
# i corridoi la fila di pietre alte del cordolo, sotto la fila bassa, ai lati la colonna di pietre; il ponte marcio sul
# baratro allungato con le sue assi; le buche della fossa, le nicchie e i graffi sulle pareti, le travi
GJ = 'pezzi/jondoh/'
_PZ = {}


# le tessere del foglio delle gallerie perdono 2 pixel di bordo: li' resta un filo del verde del fondo
TESSERE = ('pavimento_1', 'pavimento_2', 'pavimento_3', 'pavimento_4', 'muro', 'muro_sx', 'muro_dx', 'lato_sx',
           'lato_dx', 'corridoio_o', 'corridoio_v', 'ciglio', 'ciglio_sx', 'ciglio_dx', 'nicchia', 'buca_1', 'buca_2',
           'pozza', 'bocca_1', 'bocca_2', 'imbocco', 'graffi', 'graffi_lunghi', 'ponte', 'ponte_sx', 'ponte_dx')
# dove i pezzi si attaccano al pavimento (misurati sui pezzi, gia' senza i 2 pixel di bordo): la riga dove comincia il
# pavimento nella parete, nelle bocche, nell'imbocco, dove finisce nel ciglio; la colonna dove comincia nel lato
# sinistro, dove finisce nel destro; le righe del pavimento nei cordoli dei corridoi
AGGANCI = {'muro': 77, 'bocca_1': 64, 'bocca_2': 64, 'imbocco': 48, 'ciglio': 15, 'lato_sx': 34, 'lato_dx': 5,
           'corridoio_o': (10, 31), 'corridoio_v': (9, 30), 'ponte_sx': 14, 'ponte_dx': 14, 'ponte_bordo': 13}


def pz(nome):
    if nome not in _PZ:
        a = np.asarray(Image.open(os.path.join(ART, GJ + nome + '.png')).convert('RGBA'))
        if nome in TESSERE:
            a = a[2:-2, 2:-2]
        _PZ[nome] = a
    return _PZ[nome]


def striscia_o(a, L, rng):
    """una striscia orizzontale lunga L coi pezzi della striscia a uno dopo l'altro: ogni pezzo riparte dalla colonna di
    a che somiglia di piu' a quella dove il pezzo prima si e' fermato, cosi' le pietre si attaccano senza cuciture"""
    h, w = a.shape[:2]
    out = np.zeros((h, L, 4), np.uint8)
    q = a.astype(int)
    x, fine = 0, None
    while x < L:
        if fine is None:
            s0 = int(rng.integers(0, max(1, w // 3)))
        else:
            d = np.abs(q[:, :w - 12] - fine[:, None]).sum((0, 2))
            cand = np.argsort(d)[:4]
            s0 = int(cand[int(rng.integers(len(cand)))]) + 1
        n = min(w - s0, L - x)
        if n > w // 3 and x + n < L:
            n = int(rng.integers(w // 3, n + 1))
        out[:, x:x + n] = a[:, s0:s0 + n]
        fine = q[:, s0 + n - 1]
        x += n
    return out


def striscia_v(a, L, rng):
    return striscia_o(np.ascontiguousarray(a.transpose(1, 0, 2)), L, rng).transpose(1, 0, 2)


def incolla(M, t, x0, y0, solo=None):
    """t (RGBA) sopra M (RGB) in (x0, y0), tagliato ai bordi della mappa; 'solo': dove si puo' dipingere"""
    H, W = M.shape[:2]
    h, w = t.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X0 >= X1 or Y0 >= Y1:
        return
    tt = t[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    al = tt[..., 3] > 127
    if solo is not None:
        al &= solo[Y0:Y1, X0:X1]
    reg = M[Y0:Y1, X0:X1]
    reg[al] = tt[..., :3][al]


def roccia():
    """il buio della roccia attorno alle gallerie: il colore piu' comune nelle prime righe del corridoio del foglio"""
    a = pz('corridoio_o')[:3].reshape(-1, 4)
    a = a[a[:, 3] > 0][:, :3]
    c, n = np.unique(a, axis=0, return_counts=True)
    return c[n.argmax()]


def gallerie(S, rng):
    """la mappa delle gallerie: -> M (RGB), pav (il pavimento), muri (pareti e cordoli), facce (la parete delle sale,
    per la luce). Le sale: sopra la parete di colonne d'ossidiana (il suo pavimento sopra il nostro), ai lati il lato
    spesso, sotto il ciglio con le colate; i corridoi: sopra e sotto i cordoli del corridoio orizzontale, ai lati quelli
    del verticale"""
    W, H = S['W'], S['H']
    P = S['pianta']
    ponte = S.get('ponte')
    pav = np.zeros((H, W), bool)
    sala = np.zeros((H, W), bool)
    for k, (x0, y0, x1, y1) in P.items():
        if k == ponte:
            continue
        pav[y0:y1, x0:x1] = True
        if min(x1 - x0, y1 - y0) > 96:
            sala[y0:y1, x0:x1] = True
    tutto = pav.copy()
    if ponte:
        x0, y0, x1, y1 = P[ponte]
        tutto[y0:y1, x0:x1] = True
    M = np.zeros((H, W, 3), np.uint8)
    M[:] = roccia()
    fonti = [pz('pavimento_%d' % i)[..., :3].astype(float) for i in (1, 2, 3, 4)]
    tr = tc.trama(fonti, W, H, rng, dove=pav, P=32, O=6, scelta=8)
    M[pav] = np.clip(np.round(tr), 0, 255).astype(np.uint8)[pav]
    A = AGGANCI
    LS, LD = pz('lato_sx'), pz('lato_dx')
    co, cv_ = pz('corridoio_o'), pz('corridoio_v')
    CN, CS = co[:A['corridoio_o'][0]], co[A['corridoio_o'][1]:]
    VS, VD = cv_[:, :A['corridoio_v'][0]], cv_[:, A['corridoio_v'][1]:]
    FA, FA_SX, FA_DX = pz('muro'), pz('muro_sx'), pz('muro_dx')
    CI = pz('ciglio')
    B = tc._bordi(tutto)

    def sul_ponte(x, y):
        if not ponte:
            return False
        x0, y0, x1, y1 = P[ponte]
        return x0 <= x < x1 and y0 <= y < y1

    def piena(x, y):
        return 0 <= x < W and 0 <= y < H and tutto[y, x]
    fuori = ~tutto
    facce = np.zeros((H, W), bool)
    fasce = {'muro': [], 'ciglio': [], 'lato': []}       # dove stanno pareti, lati e ciglio: li' cola il bitume
    fs = LS.shape[1] - A['lato_sx']                     # quanto del lato sta sul pavimento
    for (a, b, y) in B['giu']:                           # sotto: il ciglio delle sale, il cordolo basso dei corridoi
        if sul_ponte((a + b) // 2, y - 1):
            continue
        if sala[y - 1, (a + b) // 2]:
            a2 = a - (LS.shape[1] if not piena(a - 1, y - 1) else 0)
            b2 = b + (LD.shape[1] if not piena(b, y - 1) else 0)
            incolla(M, striscia_o(CI, b2 - a2, rng), a2, y - A['ciglio'])
            fasce['ciglio'].append((a2, b2, y))
        else:
            a2 = a - (VS.shape[1] if not piena(a - 1, y - 1) else 0)
            b2 = b + (VD.shape[1] if not piena(b, y - 1) else 0)
            incolla(M, striscia_o(CS, b2 - a2, rng), a2, y, fuori)
    for (a, b, x) in B['sx']:                            # i lati
        if sul_ponte(x, (a + b) // 2):
            continue
        if sala[(a + b) // 2, x]:
            incolla(M, striscia_v(LS, b - a + 6, rng), x - A['lato_sx'], a)
            fasce['lato'].append((x - A['lato_sx'], a, x - A['lato_sx'] + LS.shape[1], b + 6))
        else:
            incolla(M, striscia_v(VS, b - a, rng), x - VS.shape[1], a, fuori)
    for (a, b, x) in B['dx']:
        if sul_ponte(x - 1, (a + b) // 2):
            continue
        if sala[(a + b) // 2, x - 1]:
            incolla(M, striscia_v(LD, b - a + 6, rng), x - A['lato_dx'], a)
            fasce['lato'].append((x - A['lato_dx'], a, x - A['lato_dx'] + LD.shape[1], b + 6))
        else:
            incolla(M, striscia_v(VD, b - a, rng), x, a, fuori)
    for (a, b, y) in B['su']:                            # sopra: la parete delle sale, il cordolo alto dei corridoi
        if sul_ponte((a + b) // 2, y):
            continue
        conv_a, conv_b = not piena(a - 1, y), not piena(b, y)
        if sala[y, (a + b) // 2] and y >= A['muro']:
            a2 = a - (fs if conv_a else 0)
            b2 = b + (fs if conv_b else 0)
            t = striscia_o(FA, b2 - a2, rng)
            if conv_a:
                t[:, :FA_SX.shape[1]] = FA_SX[:, :min(FA_SX.shape[1], t.shape[1])]
            if conv_b:
                t[:, -FA_DX.shape[1]:] = FA_DX[:, max(0, FA_DX.shape[1] - t.shape[1]):]
            incolla(M, t, a2, y - A['muro'])
            facce[max(0, y - A['muro']):y, max(0, a2):min(W, b2)] = True
            fasce['muro'].append((a2, b2, y))
        else:
            a2 = a - (VS.shape[1] if conv_a else 0)
            b2 = b + (VD.shape[1] if conv_b else 0)
            incolla(M, striscia_o(CN, b2 - a2, rng), a2, y - CN.shape[0], fuori)
    if ponte:                                            # il ponte marcio: i due capi coi pali, le assi in mezzo
        x0, y0, x1, y1 = P[ponte]
        mezzo = pz('ponte')
        sx, dx = pz('ponte_sx'), pz('ponte_dx')
        yd = (y0 + y1) // 2 - mezzo.shape[0] // 2
        b = A['ponte_bordo']
        L = (x1 + b) - (x0 - b) - (sx.shape[1] - b) - (dx.shape[1] - b)
        incolla(M, striscia_o(mezzo, max(8, L + 8), rng), x0 - b + sx.shape[1] - b - 4, yd)
        incolla(M, sx, x0 - b, yd - A['ponte_sx'])
        incolla(M, dx, x1 + b - dx.shape[1], yd - A['ponte_dx'])
    muri = ~pav & (np.abs(M.astype(int) - roccia()).sum(-1) > 6)
    return M, pav, muri, facce, fasce


NERO = (6, 13, 15)          # il bitume del foglio delle gallerie: il tono piu' scuro delle colate e della pozza


def corse(riga):
    """le corse di True di una riga: [(a, b)], b escluso"""
    d = np.diff(np.concatenate([[0], riga.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))


def bitume_di(M, fasce, S):
    """dove il bitume si muove (Bru: "Proviamo ad animare il liquido nero"), per la pagina (bitume() in modello.html):
    'colate': le colate della parete, righe sottili del nero alte almeno 14: [riga di cima, x di ogni riga, la
    pozzetta alla base [riga, da, a] o 0]; 'gocce': le colate del ciglio che pendono nel buio: [x, riga sotto la punta,
    quanto puo' cadere]; 'pozze': la pozza di bitume: le sue righe dentro, i posti delle bolle, la riga del riflesso"""
    H, W = M.shape[:2]
    nero = np.all(M == NERO, -1)
    scuro = M.astype(int).sum(-1) < 40
    colate, gocce, pozze = [], [], []
    # quello che cola sui muri (Bru: "Bisogna animare anche quello che cola sui muri"): le righe sottili del nero sulla
    # parete di fondo e sui lati delle sale, ricucite in verticale dove passano dietro la pietra; per ogni riga il
    # primo pixel del nero e quanto e' largo (-1 dove la colata e' nascosta)
    zona = np.zeros((H, W), bool)
    parete = np.zeros((H, W), bool)
    for a2, b2, y in fasce['muro']:
        y0, y1 = max(0, y - AGGANCI['muro'] + 9), min(H, y + 4)
        zona[y0:y1, max(0, a2):min(W, b2)] = True
        parete[y0:y1, max(0, a2):min(W, b2)] = True
    for x0, y0, x1, y1 in fasce['lato']:
        zona[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = True
    sott = np.zeros((H, W), bool)
    for y in np.nonzero(zona.any(1))[0]:
        for p, q in corse(nero[y]):
            if q - p <= 8 and zona[y, p:q].all():
                sott[y, p:q] = True
    cuc = ndimage.binary_closing(sott, structure=np.ones((9, 1), bool)) | sott
    lab, n = ndimage.label(cuc, structure=np.ones((3, 3)))
    for k, sl in enumerate(ndimage.find_objects(lab)):
        m = (lab[sl] == k + 1) & sott[sl]
        h = m.shape[0]
        if h < 10 or m.shape[1] > 16:
            continue
        R, ult = [], None
        for r in range(h):
            xx = np.nonzero(m[r])[0]
            if len(xx):
                R += [int(xx[0]) + sl[1].start, int(xx[-1] - xx[0] + 1)]
                ult = int(xx[0] + xx[-1]) // 2 + sl[1].start
            else:
                R += [-1, 0]
        cima = sl[0].start
        fondo = cima + h - 1
        sulla_parete = bool(parete[fondo, sl[1].start:sl[1].stop].any())
        # la pozzetta: alla base della colata il nero si allarga; la sua riga piu' larga (vicino al fondo)
        pozza = 0
        if sulla_parete:
            x0c, x1c = sl[1].start - 2, sl[1].stop + 2
            meglio = 0
            for yy in range(max(0, fondo - 6), min(H, fondo + 5)):
                for p, q in corse(nero[yy]):
                    if q > x0c and p < x1c and q - p >= 4 and q - p > meglio and q - p <= 24:
                        meglio, pozza = q - p, [yy, p, q - 1]
        colate.append([int(cima), R, pozza, int(sulla_parete)])
    hc = pz('ciglio').shape[0]
    for a2, b2, y in fasce['ciglio']:
        yb = y - AGGANCI['ciglio'] + hc - 1          # l'ultima riga del ciglio, nel buio
        if yb + 1 >= H or yb - 6 < 0:
            continue
        a, b = max(1, a2), min(W - 1, b2)
        for p, q in corse(~scuro[yb, a:b]):
            if q - p > 4:
                continue
            x = a + (p + q - 1) // 2
            if sum(bool((~scuro[yb - r, x - 1:x + 2]).any()) for r in range(1, 6)) < 4:
                continue
            f = 0
            while yb + 1 + f < H and f < 90 and scuro[yb + 1 + f, x]:
                f += 1
            if f >= 12:
                gocce.append([int(x), int(yb + 1), int(f)])
    for nome, x, y in S.get('decali', []):
        if not nome.startswith('pozza'):
            continue
        t = pz(nome)
        h, w = t.shape[:2]
        dentro = np.zeros((h, w), bool)
        righe = []
        for r in range(h):
            for p, q in corse(nero[y + r, x:x + w] & (t[r, :, 3] > 0)):
                if q - p >= 5:
                    dentro[r, p:q] = True
                    righe.append([y + r, x + p, x + q - 1])
        posti = ndimage.binary_erosion(dentro, np.ones((3, 5), bool))
        ys, xs = np.nonzero(posti)
        rng = np.random.default_rng(7 + x)
        bolle = []
        for i in rng.permutation(len(ys)):
            if all(abs(int(xs[i]) - bx) + 2 * abs(int(ys[i]) - by) >= 8 for bx, by in bolle):
                bolle.append([int(xs[i]), int(ys[i])])
            if len(bolle) >= 8:
                break
        bolle = [[bx + x, by + y] for bx, by in bolle]
        lunga = max(righe, key=lambda r: r[2] - r[1])
        pozze.append({'dentro': righe, 'bolle': bolle, 'riga': lunga})
    return {'colate': colate, 'gocce': gocce, 'pozze': pozze}


def decali(M, S, rng):
    """le nicchie e i graffi sulle pareti (dei graffi solo i segni scuri), le buche per terra"""
    buche = np.zeros(M.shape[:2], bool)
    for nome, x, y in S.get('decali', []):
        t = pz(nome)
        if nome in ('bocca_1', 'bocca_2', 'imbocco'):     # sulla parete: x il centro, y la riga del pavimento
            x, y = x - t.shape[1] // 2, y - AGGANCI[nome]
        if nome.startswith('graffi'):                    # solo i segni, nel tono scuro della parete
            q = t[..., :3].astype(int).sum(-1)
            segni = (t[..., 3] > 0) & (q < np.median(q[t[..., 3] > 0]) - 60)
            tt = np.zeros_like(t)
            tt[segni] = (24, 16, 34, 255)
            incolla(M, tt, x, y)
        else:
            incolla(M, t, x, y)
            if nome.startswith(('buca', 'nicchia', 'pozza', 'braci')):     # non ci si cammina sopra
                h, w = t.shape[:2]
                buche[y:y + h, x:x + w] |= t[..., 3] > 0
    return buche


# le cose del foglio 104 che fanno luce: raggio, colore; la luce sta sulla fiamma (o sulla brace) del pezzo
BRACE = [255, 118, 76]
LUCI_COSE = {'lanterna': (150, CALDA), 'lanterna_muro': (170, CALDA), 'braciere': (210, CALDA),
             'braciere_appeso': (180, CALDA), 'faro': (200, [255, 176, 128]), 'altare': (150, CALDA),
             'lanterna_palo': (170, CALDA), 'carrello': (80, BRACE), 'carriola': (70, BRACE)}


def alto_fiamma(t):
    """quanto sopra il piede sta la luce del pezzo: il centro dei suoi pixel di fuoco (rossi-arancio chiari)"""
    q = t[..., :3].astype(int)
    fuoco = (t[..., 3] > 0) & (q[..., 0] > 200) & (q[..., 1] > 60) & (q[..., 0] - q[..., 2] > 80)
    h = t.shape[0]
    if not fuoco.any():
        return h // 2
    return int(round(h - 1 - np.nonzero(fuoco)[0].mean()))


def stanza(nome, S, prove=None):
    W, H = S['W'], S['H']
    rng = np.random.default_rng(100 + S['seme'])
    M, pav, muri, facce, fasce = gallerie(S, rng)
    buche = decali(M, S, rng)
    libero = pav & ~buche
    op = muri
    cose, pezzi, ostacoli, luci = [], [], [], []
    for i, (n, colori, x, y) in enumerate(S.get('cristalli', [])):
        a, piede = cv.ricolora(n, COLORI_CRISTALLO[colori], True)
        f = salva_pezzo('%s_cristallo_%d' % (nome[9:], i), a)
        cose.append(('cristallo', f, x, y, piede, (6, 4), True))
        pezzi.append([f, x, y, int(piede[0]), int(piede[1])])
        ostacoli.append((x - 10, y - 6, x + 10, y + 3))
    # le cose del foglio 74 (e le travi del 73), in piedi coi loro piedi; quelle che fanno luce, con la luce
    for item in S.get('oggetti', []):
        n, x, y = item[:3]
        luce_col = item[3] if len(item) > 3 else None
        t = pz(n)
        h, w = t.shape[:2]
        f = GJ + n + '.png'
        pezzi.append([f, x, y, w // 2, h - 1])
        if n not in ('lanterna_muro',):
            ostacoli.append((x - int(w * 0.4), y - min(14, max(6, h // 4)), x + int(w * 0.4), y + 3))
        if n in LUCI_COSE:
            r, col = LUCI_COSE[n]
            alto = alto_fiamma(t)
            luci.append({'x': x, 'y': y - alto, 'r': r, 'colore': luce_col or col,
                         'fase': round((len(luci) * 0.381) % 1, 3), 'pezzo': f})
    # le schegge d'ossidiana sparse per terra, poche
    sch = pz('sassi')
    lab, nn = ndimage.label(sch[..., 3] > 0, structure=np.ones((3, 3)))
    pezzetti = [sch[sl] * (lab[sl] == k + 1)[..., None] for k, sl in enumerate(ndimage.find_objects(lab))]
    pezzetti = [p for p in pezzetti if (p[..., 3] > 0).sum() >= 4]
    ys, xs = np.nonzero(cv.lontano(libero))
    for _ in range(S.get('schegge', 5) if len(ys) else 0):
        i = int(rng.integers(len(ys)))
        t = pezzetti[int(rng.integers(len(pezzetti)))]
        incolla(M, t, int(xs[i]), int(ys[i]), libero)
    cv.ombra_cose(M.astype(float), libero, cose)
    sassi = np.zeros((H, W), bool)
    # i segnaposto: in piedi sono pezzi, sul muro e per terra nella mappa
    os.makedirs(os.path.join(ART, REL, 'segnaposto'), exist_ok=True)
    elenco = []
    luci_sp = S.get('luci_segnaposto', {})
    for num, x, y in S.get('segnaposto', []):
        corto, descr, w, h, dove = cs.SEGNAPOSTO[num]
        b = cs.blocco(num, w, h, dove)
        elenco.append(num)
        if dove == 'in_piedi':
            f = REL + 'segnaposto/segnaposto_%02d.png' % num
            Image.fromarray(b).save(os.path.join(ART, f))
            pezzi.append([f, x, y, w // 2, h - 1])
            if num != 48:
                ostacoli.append((x - w // 2 + 2, y - min(30, max(8, h // 3)), x + w // 2 - 2, y + 3))
            if num in luci_sp:
                r, col = luci_sp[num]
                luci.append({'x': x, 'y': y - h // 2, 'r': r, 'colore': col, 'fase': round((len(luci) * 0.381) % 1, 3),
                             'pezzo': f})
        else:
            al = b[..., 3:4].astype(float) / 255
            M[y:y + h, x:x + w] = np.round(M[y:y + h, x:x + w] * (1 - al) + b[..., :3] * al).astype(np.uint8)
    for (x, y, r, col) in S.get('luci', []):
        luci.append({'x': x, 'y': y, 'r': r, 'colore': col, 'fase': round((len(luci) * 0.381) % 1, 3)})
    # le luci dei cristalli: come nella caverna segreta
    for L in cv.luci([('cristallo' + str(i), f, x, y, piede, imp, fa) for i, (n, f, x, y, piede, imp, fa)
                      in enumerate(cose)]):
        L['fase'] = round((len(luci) * 0.381) % 1, 3)
        luci.append(L)
    # dove si cammina: il pavimento scoperto lontano dalle pareti, non sui sassi, non ai piedi delle cose; sul ponte
    ok = cv.lontano(libero) & ~sassi
    if S.get('ponte'):                       # sul ponte: sulle assi, fra le corde
        x0, y0, x1, y1 = S['pianta'][S['ponte']]
        ok[y0 + 16:y1 - 10, x0 - 20:x1 + 20] = True
    for x0, y0, x1, y1 in ostacoli:
        ok[max(0, y0):y1, max(0, x0):x1] = False
    for num, x, y in S.get('segnaposto', []):
        if num == 48:                        # il varco: ci si arriva vicino, non ci si entra
            ok[y - 40:, x - 40:x + 40] = False
    lab, n = ndimage.label(ok)
    px, py = S['partenza']
    if prove:                                # per controllare: il cammino prima di tenere solo il pezzo della partenza
        os.makedirs(prove, exist_ok=True)
        vv = M.copy()
        vv[~ok] = (vv[~ok] * 0.5 + np.array([200, 0, 0]) * 0.5).astype(np.uint8)
        Image.fromarray(vv).save(os.path.join(prove, nome + '_tutto.png'))
    assert lab[py, px], (nome, 'partenza fuori dal cammino')
    ok = lab == lab[py, px]
    uscite = uscite_di(S)
    for k, u in uscite.items():
        x0, y0, x1, y1 = u['rett']
        assert ok[y0:y1, x0:x1].any(), (nome, k, 'uscita fuori dal cammino')
        ex, ey = u['entrata']
        assert ok[ey, ex], (nome, k, 'arrivo fuori dal cammino', u['entrata'])
    bitume = bitume_di(M, fasce, S)
    Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    Image.fromarray(np.round(255 * cv.dove_luce(op, libero)).astype(np.uint8), 'L').save(
        os.path.join(ART, nome + '_luce.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': sorted(pezzi, key=lambda q: q[2])}, f)
    buio = dict(BUIO, luci=luci)
    if S.get('fuori'):                       # all'aperto, sotto un cielo freddo: il buio molto piu' chiaro
        buio['ambiente'] = [150, 156, 184]
    if S.get('giorno'):
        g = dict(cv.BUIO['giorno'])
        g.update(S['giorno'])
        buio['giorno'] = g
    meta = {'_nota': S['titolo'] + ', nei Cunicoli di Jondoh: fatto da strumenti/livelli/cunicoli.py con le tessere '
                                   'della caverna nei colori dell\'ossidiana e i segnaposto degli elementi che mancano.',
            'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'luce': nome + '_luce.png', 'limiti': [0, 0, W, H],
            'partenza': list(S['partenza']), 'verso': list(S['verso']), 'nuvole': False, 'grotta': True,
            'buio': buio, 'bitume': bitume, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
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
    print(nome, (W, H), 'pezzi', len(pezzi), 'segnaposto', elenco, 'luci', len(luci), 'passi', int(ok.sum()),
          'colori', len(np.unique(M.reshape(-1, 3), axis=0)), 'bitume', len(bitume['colate']), len(bitume['gocce']),
          len(bitume['pozze']))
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
    with open(os.path.join(ART, 'cunicoli_collegamenti.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' Le uscite dei Cunicoli di Jondoh, aggiunte a quelle di costruisci.py.',
                   'uscite': coll}, f, indent=1, ensure_ascii=False)
    usati = {}
    for nome, S in STANZE.items():
        for num, x, y in S.get('segnaposto', []):
            usati.setdefault(num, S['titolo'])
    lista = [{'numero': n, 'nome': SEGNAPOSTO[n][1], 'stanza': usati.get(n, ''), 'larghezza': SEGNAPOSTO[n][2],
              'altezza': SEGNAPOSTO[n][3], 'dove': SEGNAPOSTO[n][4]} for n in sorted(SEGNAPOSTO)]
    with open(os.path.join(ART, 'cunicoli_segnaposto.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


if __name__ == '__main__':
    main()
