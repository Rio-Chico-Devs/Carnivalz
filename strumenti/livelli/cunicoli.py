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
    49: ('Nicchia', 'nicchia scavata a mano nella roccia', 56, 60, 'muro'),
    50: ('Graffi', 'graffi sulla parete di ossidiana', 96, 40, 'muro'),
    51: ('Il fondo della fossa', 'il fondo della fossa oscura (un buco piu\' buio, per terra)', 200, 112, 'terra'),
    52: ('Zaino', 'zaino di qualcuno piu\' sfortunato', 28, 24, 'in_piedi'),
    53: ('Luccica', 'qualcosa che luccica incastrato fra due sporgenze di ossidiana', 40, 40, 'muro'),
    54: ('Sacco cucito', 'sacco cucito in modo primitivo', 40, 44, 'in_piedi'),
    55: ('Cadaveri', 'cadaveri disposti in fila (per terra)', 120, 56, 'terra'),
    56: ('Macerie', 'macerie con una fiala intatta', 72, 40, 'in_piedi'),
    57: ('Graffi alti', 'pareti coperte di graffi fino all\'altezza di un braccio', 200, 48, 'muro'),
    58: ('Pergamene', 'pergamene incomprensibili per terra', 56, 28, 'terra'),
    59: ('Sostegni', 'travi di legno che reggono la volta del cunicolo', 48, 72, 'muro'),
    60: ('Torcia', 'torcia accesa infilata nella roccia', 16, 56, 'in_piedi'),
    61: ('Yara', 'Yara, la sopravvissuta (in piedi, la schiena contro la roccia)', 40, 74, 'in_piedi'),
    62: ('Brilla', 'l\'oggetto brillante per terra (la bomba artigianale)', 20, 14, 'terra'),
    63: ('Cargo', 'cargo arrugginito, mezzo sepolto nella sabbia nera', 320, 150, 'in_piedi'),
    64: ('Casse', 'casse sfondate', 64, 48, 'in_piedi'),
    65: ('Provviste', 'provviste dimenticate', 48, 36, 'in_piedi'),
    66: ('Il grande ponte marcio', 'il grande ponte marcio di assi e corde, teso sul baratro', 416, 64, 'terra'),
    67: ('L\'abominio', 'l\'abominio che cammina nella cripta senza arrivare da nessuna parte', 64, 96, 'in_piedi'),
    68: ('Altare', 'altare scavato nella pietra nera, cera colata sopra cera', 160, 88, 'in_piedi'),
    69: ('Candele', 'candele consumate fino alla base', 24, 28, 'in_piedi'),
    70: ('Scalinata', 'scalinata che scende verso una luce rossastra (per terra)', 64, 112, 'terra'),
    71: ('Il trono marcio', 'il trono marcio', 160, 170, 'in_piedi'),
    72: ('Jongo Dongo', 'Jongo Dongo, il capo maledetto', 80, 110, 'in_piedi'),
    73: ('Braciere', 'braciere di luce rossastra', 40, 48, 'in_piedi'),
}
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
BUIO = dict(cv.BUIO, ambiente=[80, 84, 116], morbida=True)    # le luci sfumano, senza anelli (Bru li odia)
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
        'luci': [(416, 600, 150, FREDDA)],
        'giorno': {'bocca': [384, 448, 512, 640], 'colore': [196, 220, 255]},
        'partenza': (416, 470), 'verso': (0, -1)},
    'cunicoli_corridoio': {
        'titolo': 'Il corridoio di ossidiana', 'W': 1024, 'H': 672, 'seme': 2,
        'pianta': {'galleria': (0, 288, 1024, 512), 'giu': (480, 512, 544, 672)},
        'uscite': {'sinistra': 'galleria', 'destra': 'galleria', 'giu': 'giu'},
        'segnaposto': [(49, 196, 216), (49, 456, 216), (49, 772, 216), (50, 300, 236), (50, 616, 236)],
        'partenza': (512, 620), 'verso': (0, -1)},
    'cunicoli_fossa': {
        'titolo': 'La fossa oscura', 'W': 896, 'H': 672, 'seme': 3,
        'pianta': {'fossa': (128, 320, 640, 608), 'su': (448, 64, 512, 320), 'a_destra': (448, 64, 896, 128)},
        'uscite': {'destra': 'a_destra'},
        'segnaposto': [(51, 236, 420), (52, 300, 566), (53, 170, 262)],
        'cristalli': [('caverna_38', 'blu', 176, 396), ('caverna_30', 'blu', 588, 590), ('caverna_39', 'lilla', 600, 396),
                      ('caverna_38', 'lilla', 170, 590)],
        'luci': [(190, 282, 60, [214, 232, 255])],
        'partenza': (860, 100), 'verso': (-1, 0)},
    'cunicoli_raccolto': {
        'titolo': 'La sala del raccolto', 'W': 1024, 'H': 640, 'seme': 4,
        'pianta': {'sala': (192, 320, 832, 576), 'su_sx': (384, 64, 448, 320), 'a_sinistra': (0, 64, 448, 128),
                   'su': (576, 0, 640, 320)},
        'uscite': {'sinistra': 'a_sinistra', 'su': 'su'},
        'segnaposto': [(54, 260, 392), (54, 770, 404), (54, 300, 560), (54, 730, 556), (55, 400, 430), (55, 570, 488),
                       (56, 516, 394)],
        'partenza': (40, 100), 'verso': (1, 0)},
    'cunicoli_lamento': {
        'titolo': 'La sala del lamento', 'W': 1024, 'H': 704, 'seme': 5,
        'pianta': {'sala': (192, 320, 832, 576), 'giu': (576, 576, 640, 704), 'su_sx': (384, 64, 448, 320),
                   'a_sinistra': (0, 64, 448, 128), 'su': (576, 0, 640, 320)},
        'uscite': {'giu': 'giu', 'sinistra': 'a_sinistra', 'su': 'su'},
        'segnaposto': [(57, 180, 256), (57, 650, 256), (58, 470, 470)],
        'partenza': (608, 660), 'verso': (0, -1)},
    'cunicoli_ponte': {
        'titolo': 'Il grande ponte marcio', 'W': 1280, 'H': 640, 'seme': 6,
        'pianta': {'vicino': (832, 224, 1280, 512), 'su': (1024, 0, 1088, 224), 'ponte': (288, 320, 832, 384),
                   'lontano': (0, 224, 288, 512)},
        'ponte': 'ponte',
        'uscite': {'destra': 'vicino', 'su': 'su', 'sinistra': 'lontano'},
        'segnaposto': [(66, 352, 320)],
        'partenza': (1240, 400), 'verso': (-1, 0)},
    'cunicoli_bivio': {
        'titolo': 'Il bivio dei cunicoli', 'W': 1024, 'H': 768, 'seme': 7,
        'pianta': {'camera': (192, 288, 832, 448), 'su_a': (384, 0, 448, 288), 'su_b': (576, 0, 640, 288),
                   'giu': (384, 448, 448, 768), 'giu_dx': (640, 448, 704, 640), 'a_destra': (640, 640, 1024, 704)},
        'uscite': {'sinistra_su': 'su_a', 'destra_su': 'su_b', 'giu': 'giu', 'destra': 'a_destra'},
        'segnaposto': [(59, 250, 214), (59, 722, 214)],
        'cristalli': [('caverna_39', 'blu', 230, 360)],
        'partenza': (416, 720), 'verso': (0, -1)},
    'cunicoli_sinistra': {
        'titolo': 'Il cunicolo di sinistra', 'W': 1024, 'H': 640, 'seme': 8,
        'pianta': {'giu': (656, 448, 720, 640), 'camera': (256, 320, 832, 448), 'su': (448, 64, 512, 320),
                   'a_sinistra': (0, 64, 512, 128)},
        'uscite': {'giu': 'giu', 'sinistra': 'a_sinistra'},
        'luci': [(10, 96, 170, CALDA)],
        'partenza': (688, 600), 'verso': (0, -1)},
    'cunicoli_destra': {
        'titolo': 'Il cunicolo di destra', 'W': 1024, 'H': 640, 'seme': 9,
        'pianta': {'giu': (384, 448, 448, 640), 'camera': (192, 288, 832, 448), 'su': (576, 0, 640, 288)},
        'uscite': {'giu': 'giu', 'su': 'su'},
        'segnaposto': [(59, 280, 210), (59, 700, 210)],
        'luci': [(608, 10, 190, FREDDA)],
        'partenza': (416, 600), 'verso': (0, -1)},
    'cunicoli_piazza': {
        'titolo': 'La piazza sotterranea', 'W': 1024, 'H': 704, 'seme': 10,
        'pianta': {'piazza': (128, 320, 896, 640), 'su': (640, 64, 704, 320), 'a_destra': (640, 64, 1024, 128)},
        'uscite': {'destra': 'a_destra'},
        'segnaposto': [(60, 220, 356), (60, 520, 356), (60, 220, 624), (60, 820, 624), (61, 300, 500),
                       (62, 560, 520)],
        'luci_segnaposto': {60: (210, CALDA)},
        'partenza': (990, 100), 'verso': (-1, 0)},
    'cunicoli_cargo': {
        'titolo': 'Il cargo abbandonato', 'W': 1024, 'H': 640, 'seme': 11, 'fuori': True,
        'pianta': {'spiazzo': (128, 160, 896, 512), 'giu': (448, 512, 512, 640)},
        'uscite': {'giu': 'giu'},
        'segnaposto': [(63, 520, 360), (64, 250, 300), (64, 760, 450), (65, 300, 460)],
        'partenza': (480, 600), 'verso': (0, -1)},
    'cunicoli_cripta': {
        'titolo': 'La cripta', 'W': 1024, 'H': 640, 'seme': 12,
        'pianta': {'galleria': (192, 288, 1024, 448), 'giu': (384, 448, 448, 640)},
        'uscite': {'destra': 'galleria', 'giu': 'giu'},
        'segnaposto': [(67, 640, 400)],
        'cristalli': [('caverna_38', 'lilla', 236, 330)],
        'partenza': (990, 380), 'verso': (-1, 0)},
    'cunicoli_altare': {
        'titolo': "L'altare dei sacrifici", 'W': 1024, 'H': 704, 'seme': 13,
        'pianta': {'su': (448, 0, 512, 256), 'sala': (192, 256, 832, 544), 'giu': (448, 544, 512, 704)},
        'uscite': {'su': 'su', 'giu': 'giu'},
        'segnaposto': [(68, 640, 360), (69, 560, 380), (69, 724, 380), (69, 600, 300), (69, 690, 300),
                       (70, 448, 576)],
        'luci_segnaposto': {69: (120, CALDA)},
        'luci': [(480, 704, 200, ROSSA)],
        'partenza': (480, 40), 'verso': (0, 1)},
    'cunicoli_trono': {
        'titolo': 'Il trono marcio', 'W': 1024, 'H': 704, 'seme': 14,
        'pianta': {'su': (448, 0, 512, 224), 'sala': (128, 224, 896, 608)},
        'uscite': {'su': 'su'},
        'segnaposto': [(71, 512, 380), (72, 512, 500), (73, 330, 360), (73, 694, 360)],
        'luci_segnaposto': {73: (230, ROSSA), 71: (260, ROSSA)},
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


def stanza(nome, S, prove=None):
    W, H = S['W'], S['H']
    rng = np.random.default_rng(100 + S['seme'])
    pav, muro, piedi = tc.caverna(S['pianta'], W, H, seme=200 + S['seme'])
    muro = tc.orli(muro, pav, np.random.default_rng(300 + S['seme']))
    op = muro[..., 3] > 0
    if S.get('ponte'):                       # il ponte: sopra e sotto il vuoto, niente parete ne' ciglio
        x0, y0, x1, y1 = S['pianta'][S['ponte']]
        q = np.zeros((H, W), bool)
        q[:, x0 + tc.FASCIA + tc.ORLO:x1 - tc.FASCIA - tc.ORLO] = True
        q &= ~pav
        muro[q] = 0
        op = muro[..., 3] > 0
    libero = pav & ~op
    out = np.zeros((H, W, 3))
    out[:] = tc.NERO
    fonti = [tc.pavimento_pulito(n)[3:-3, 3:-3] for n in ('pavimento_1', 'pavimento_2')]
    out[pav] = tc.trama(fonti, W, H, rng, dove=pav)[pav]
    tc.ombra_piede(out, libero, tc.roccia_grande(op))
    out[op] = muro[op, :3]
    tc.sfumatura(out, op, ~pav & ~op)
    # le cose in piedi: i cristalli (coi colori del foglio) e i segnaposto in piedi
    cose, pezzi, ostacoli, luci = [], [], [], []
    for i, (n, colori, x, y) in enumerate(S.get('cristalli', [])):
        a, piede = cv.ricolora(n, COLORI_CRISTALLO[colori], True)
        f = salva_pezzo('%s_cristallo_%d' % (nome[9:], i), a)
        cose.append(('cristallo', f, x, y, piede, (6, 4), True))
        pezzi.append([f, x, y, int(piede[0]), int(piede[1])])
        ostacoli.append((x - 10, y - 6, x + 10, y + 3))
    vicino = np.zeros((H, W), bool)
    for (n, f, x, y, piede, imp, fa) in cose:
        vicino[max(0, y - 40):y + 12, max(0, x - 30):x + 30] = True
    in_piedi = []
    for num, x, y in S.get('segnaposto', []):
        corto, descr, w, h, dove = cs.SEGNAPOSTO[num]
        if dove == 'in_piedi':
            vicino[max(0, y - 30):y + 12, max(0, x - w // 2 - 10):x + w // 2 + 10] = True
            in_piedi.append((num, x, y))
        elif dove == 'terra':
            vicino[max(0, y - 8):y + h + 8, max(0, x - 8):x + w + 8] = True
    sassi = tc.spargi(out, libero, rng, {'sasso': 4, 'sassolino': 90}, evita=vicino)
    sassi |= tc.spargi_piedi(out, libero & ~sassi, rng, piedi, evita=vicino)
    cv.ombra_cose(out, libero, cose)
    M = ossidiana(out, pav)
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
    if S.get('ponte'):
        x0, y0, x1, y1 = S['pianta'][S['ponte']]
        ok[y0 + 10:y1 - 8, x0:x1] = libero[y0 + 10:y1 - 8, x0:x1]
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
            'buio': buio, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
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
