"""Mette dentro la pagina della prova i fogli di Lei e una o piu' zone (il ruscello, il pasto del goblin): per ognuna
la mappa, la maschera dei passi, i pezzi che stanno in piedi, i fiori, e dove si esce per andare in un'altra (tutto in
data URI). L'acqua che si muove c'e' solo al ruscello; le altre zone possono avere pezzi a fotogrammi che si muovono
sempre (il goblin che mangia). Con piu' zone, la prima e' quella dove si comincia; le uscite portano solo alle zone
che sono nella pagina.

uso: costruisci.py modello.html uscita.html cartella_acqua [zona ...]     (zone: ruscello, se mancano; o comparsa,
     guida, pasto)
"""
import base64
import re
import collections
import hashlib
import html
import io
import json
import os
import sys

import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'strumenti', 'livelli'))
from prato import TINTE                                     # noqa: E402  (i colori del prato della mappa)
MODELLO, USCITA, ACQUA = sys.argv[1:4]
ZONE = sys.argv[4:] or ['ruscello']
ZONA = ZONE[0]                                              # quella dove si comincia
LEI = os.path.join(REPO, 'strumenti/protagonisti/lei_chibi')
LIV = os.path.join(REPO, 'art/livelli')


def uri(percorso):
    with open(percorso, 'rb') as f:
        tipo = 'image/webp' if percorso.endswith('.webp') else 'image/png'
        return 'data:' + tipo + ';base64,' + base64.b64encode(f.read()).decode('ascii')


CIFRE = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_-'


def corse_di(percorso):
    """una maschera di si' e no (dove si cammina) come testo invece che come immagine, una per zona: ogni riga dice solo
    dove cambia da quella sopra, e si scrivono le lunghezze delle corse (cifre di 5 bit, il sesto dice che continua)"""
    m = np.asarray(Image.open(percorso).convert('RGBA'))[..., 3] > 127
    h, w = m.shape
    d = m.copy(); d[1:] ^= m[:-1]
    q = np.concatenate([[False], d.ravel()])
    c = np.concatenate([np.nonzero(q[1:] != q[:-1])[0], [w * h]])
    out = []
    for n in np.diff(np.concatenate([[0], c])).tolist():
        while n > 31:
            out.append(CIFRE[32 | n & 31]); n >>= 5
        out.append(CIFRE[n])
    return [w, h, ''.join(out)]


def prato_di(percorso):
    """la maschera del prato, o None se la zona non ha prato (tutta trasparente): un'immagine in meno nella pagina"""
    if not Image.open(percorso).convert('RGBA').getchannel('A').getbbox():
        return None
    return uri(percorso)


def atlante(percorsi):
    """piu' immagini in una (una sotto l'altra): meno immagini nella pagina. Il dato e le y di ciascuna"""
    ims = [Image.open(q).convert('RGBA') for q in percorsi]
    tela = Image.new('RGBA', (max(i.width for i in ims), sum(i.height for i in ims)), (0, 0, 0, 0))
    ys, y = [], 0
    for i in ims:
        tela.paste(i, (0, y)); ys.append(y); y += i.height
    b = io.BytesIO()
    tela.save(b, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode('ascii'), ys


def atlante_scaffali(percorsi):
    """piu' immagini in una, a scaffali (le piu' alte prima, una accanto all'altra fino alla piu' larga): il dato e la
    (x, y) di ciascuna"""
    ims = [Image.open(q).convert('RGBA') for q in percorsi]
    L = max(i.width for i in ims)
    ordine = sorted(range(len(ims)), key=lambda i: -ims[i].height)
    pos, scaffali = [None] * len(ims), []           # ogni scaffale: [y, altezza, x libera]
    y = 0
    for i in ordine:
        im = ims[i]
        for sc in scaffali:
            if sc[2] + im.width <= L and im.height <= sc[1]:
                pos[i] = (sc[2], sc[0]); sc[2] += im.width
                break
        else:
            scaffali.append([y, im.height, im.width]); pos[i] = (0, y); y += im.height
    tela = Image.new('RGBA', (L, y), (0, 0, 0, 0))
    for im, (x, yy) in zip(ims, pos):
        tela.paste(im, (x, yy))
    b = io.BytesIO()
    tela.save(b, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode('ascii'), pos


def uri_mappa(percorso):
    """la mappa come WebP senza perdite (circa un terzo dei byte del PNG: la pagina sta sotto i 16 MiB), controllato
    pixel per pixel; tenuto nella cartella di lavoro per le volte dopo"""
    with open(percorso, 'rb') as f:
        dati = f.read()
    cache = os.path.join(ACQUA, 'mappe_webp', hashlib.sha1(dati).hexdigest() + '.webp')
    if not os.path.exists(cache):
        im = Image.open(io.BytesIO(dati))
        im = im.convert('RGBA' if 'A' in im.mode or im.mode == 'P' else 'RGB')
        b = io.BytesIO()
        im.save(b, 'WEBP', lossless=True, quality=100, method=6, exact=True)
        assert np.array_equal(np.asarray(Image.open(io.BytesIO(b.getvalue())).convert(im.mode)), np.asarray(im)), percorso
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, 'wb') as f:
            f.write(b.getvalue())
    with open(cache, 'rb') as f:
        w = f.read()
    if len(w) >= len(dati):
        return uri(percorso)
    return 'data:image/webp;base64,' + base64.b64encode(w).decode('ascii')


def scalda_mappe(zone):
    """le mappe nuove o cambiate diventano WebP quattro alla volta (una alla volta: un minuto e mezzo); uri_mappa poi le
    trova gia' pronte"""
    from multiprocessing import Pool
    ff = []
    for z in zone:
        with open(os.path.join(LIV, z + '.json'), encoding='utf-8') as f:
            p = json.load(f)
        ff += [os.path.join(LIV, z + '_fondo.png' if p.get('vita') else p['mappa']), os.path.join(LIV, z + '_notte.png')]
    ff = [f for f in ff if os.path.exists(f)]
    with Pool(4) as pool:
        pool.map(uri_mappa, ff, chunksize=1)


# dove si esce da una zona e dove si entra nell'altra. Le mappe sono larghe uguali (1280) e si attaccano in fila da
# sud a nord: il prato dell'arrivo (dove appare Lei), la radura della Guida, il pasto del goblin, il ruscello; Lei
# tiene la sua x ('entrata' con x null) e cambia solo la y. Fra le prime tre si passa nella fascia di mezzo (x
# 440-840, strumenti/livelli/arrivo.py); fra il pasto e il ruscello le due strade di mattoni si attaccano: quella del
# pasto lascia la mappa in alto dove quella del ruscello entra in basso, alla stessa x (pasto_goblin.py, STRADA_X0).
# Dopo il ruscello la strada sale all'albero (e poi al masso, al bivio...: una scena dopo l'altra).
# 'rett' e' dove sono i piedi quando si esce
COLLEGAMENTI = {
    'comparsa': [{'rett': [440, 0, 840, 92], 'zona': 'guida', 'entrata': [None, 616], 'verso': [0, -1]}],
    'guida': [{'rett': [440, 0, 840, 92], 'zona': 'pasto', 'entrata': [None, 774], 'verso': [0, -1]},
              {'rett': [440, 630, 840, 640], 'zona': 'comparsa', 'entrata': [None, 100], 'verso': [0, 1]}],
    'pasto': [{'rett': [600, 0, 680, 92], 'zona': 'ruscello', 'entrata': [None, 700], 'verso': [0, -1]},
              {'rett': [440, 790, 840, 800], 'zona': 'guida', 'entrata': [None, 100], 'verso': [0, 1]}],
    'ruscello': [{'rett': [600, 709, 680, 720], 'zona': 'pasto', 'entrata': [None, 104], 'verso': [0, 1]},
                 {'rett': [560, 0, 680, 10], 'zona': 'albero', 'entrata': [None, 696], 'verso': [0, -1]}],
    # le scene dopo il ruscello (strumenti/livelli/scene_pianure.py): la strada continua da una all'altra
    'albero': [{'rett': [560, 712, 680, 720], 'zona': 'ruscello', 'entrata': [None, 24], 'verso': [0, 1]},
               # la bocca della grotta nella parete dietro il grande albero (x 857-887): ci si entra camminando in su
               {'rett': [744, 284, 777, 298], 'zona': 'caverna', 'entrata': [512, 1096], 'verso': [0, -1]},
               # in cima la strada sale al masso (strumenti/livelli/scene_pianure.py, 'masso')
               {'rett': [470, 0, 540, 92], 'zona': 'masso', 'entrata': [None, 690], 'verso': [0, -1]}],
    'masso': [{'rett': [450, 710, 560, 720], 'zona': 'albero', 'entrata': [None, 100], 'verso': [0, 1]},
              # in cima la strada esce verso le pozze (strumenti/livelli/pozze.py)
              {'rett': [470, 0, 560, 92], 'zona': 'pozze', 'entrata': [None, 628], 'verso': [0, -1]}],
    # le pozze (l'entrata della palude), ricalcate dal disegno di Bru: in fondo si torna in cima al masso; guadando la
    # pozza in fondo si va nella palude (strumenti/livelli/palude.py): l'ingresso, le pozze delle rane, la pozza della
    # tartaruga; a destra la pianura (strumenti/livelli/pianura_salita.py): Lei tiene la sua y
    'pozze': [{'rett': [470, 632, 560, 640], 'zona': 'masso', 'entrata': [None, 100], 'verso': [0, 1]},
              {'rett': [590, 98, 700, 110], 'zona': 'palude_ingresso', 'entrata': [[540, 745], 690], 'verso': [0, -1]},
              {'rett': [1266, 250, 1280, 640], 'zona': 'pianura', 'entrata': [34, [256, 628]], 'verso': [1, 0]}],
    # la pianura: a sinistra si torna nelle pozze, a destra (sotto il terrazzo piu' basso) la salita
    'pianura': [{'rett': [0, 240, 14, 640], 'zona': 'pozze', 'entrata': [1246, [262, 628]], 'verso': [-1, 0]},
                {'rett': [1266, 455, 1280, 640], 'zona': 'salita', 'entrata': [34, [520, 628]], 'verso': [1, 0]}],
    # la salita (strumenti/livelli/collina.py): a sinistra in basso si torna nella pianura; il sentiero sale coi
    # gradini fino al bordo in alto: di la' la cima della collina (larga 756, il suo sentiero entra dal fondo)
    'salita': [{'rett': [0, 500, 14, 640], 'zona': 'pianura', 'entrata': [1246, [470, 628]], 'verso': [-1, 0]},
               {'rett': [735, 0, 885, 92], 'zona': 'cima', 'entrata': [[300, 470], 1100], 'verso': [0, -1]}],
    'cima': [{'rett': [288, 1108, 484, 1134], 'zona': 'salita', 'entrata': [[765, 860], 100], 'verso': [0, 1]}],
    'palude_ingresso': [{'rett': [500, 700, 780, 720], 'zona': 'pozze', 'entrata': [[615, 665], 118], 'verso': [0, 1]},
                        {'rett': [500, 0, 840, 30], 'zona': 'palude_rane', 'entrata': [[535, 745], 690],
                         'verso': [0, -1]}],
    'palude_rane': [{'rett': [500, 700, 780, 720], 'zona': 'palude_ingresso', 'entrata': [[592, 800], 84],
                     'verso': [0, 1]},
                    {'rett': [540, 0, 850, 30], 'zona': 'palude_tartaruga', 'entrata': [[545, 740], 690],
                     'verso': [0, -1]}],
    # in fondo alla pozza della tartaruga la grotta: l'uscita (la tartaruga la blocchera', il suo disegno verra'):
    # guadando dentro il buco si esce nella valle (strumenti/livelli/valle.py), in fondo al sentiero
    'palude_tartaruga': [{'rett': [500, 700, 780, 720], 'zona': 'palude_rane', 'entrata': [[622, 815], 84],
                          'verso': [0, 1]},
                         {'rett': [600, 136, 686, 156], 'zona': 'valle', 'entrata': [[565, 745], 690],
                          'verso': [0, -1]}],
    # la valle: dal fondo del sentiero si torna nel buco della pozza della tartaruga; in cima al sentiero l'arena del
    # boss (strumenti/livelli/arena.py)
    'valle': [{'rett': [540, 700, 770, 720], 'zona': 'palude_tartaruga', 'entrata': [[614, 668], 192],
               'verso': [0, 1]},
              {'rett': [480, 76, 880, 100], 'zona': 'arena', 'entrata': [[430, 870], 690], 'verso': [0, -1]}],
    'arena': [{'rett': [420, 700, 880, 720], 'zona': 'valle', 'entrata': [[600, 690], 112], 'verso': [0, 1]}],
    # la base (strumenti/livelli/base.py), per ora raggiunta dal pannello "Vai a": dal corridoio su per l'arco la sala
    # proiezione, la porta a destra la sala combattimento, quella a sinistra l'infermeria; la porta in basso unisce il
    # corridoio e l'atrio davanti a lei. Dalle sale si torna dal varco in basso.
    'base_corridoio': [{'rett': [628, 100, 717, 112], 'zona': 'base_proiezione', 'entrata': [672, 736], 'verso': [0, -1]},
                       {'rett': [55, 309, 140, 317], 'zona': 'base_infermeria', 'entrata': [672, 736], 'verso': [0, -1]},
                       {'rett': [1200, 309, 1290, 317], 'zona': 'base_combattimento', 'entrata': [672, 736],
                        'verso': [0, -1]},
                       # la porta in fondo: dall'altra parte ci sono i corridoi nuovi (strumenti/livelli/hall.py)
                       {'rett': [590, 546, 754, 552], 'zona': 'base_corridoi', 'entrata': [[632, 712], 214],
                        'verso': [0, 1]},
                       {'rett': [625, 697, 716, 705], 'zona': 'base_corridoio', 'entrata': [672, 538], 'verso': [0, -1]}],
    'base_proiezione': [{'rett': [590, 748, 754, 756], 'zona': 'base_corridoio', 'entrata': [[632, 712], 214],
                         'verso': [0, 1]}],
    # dall'infermeria la porta in fondo porta alla degenza (strumenti/livelli/degenza.py), che ha la porta in basso
    'base_infermeria': [{'rett': [590, 748, 754, 756], 'zona': 'base_corridoio', 'entrata': [97, 338], 'verso': [0, 1]},
                        {'rett': [628, 198, 717, 206], 'zona': 'base_degenza', 'entrata': [671, 730],
                         'verso': [0, -1]}],
    'base_degenza': [{'rett': [614, 748, 728, 756], 'zona': 'base_infermeria', 'entrata': [672, 216], 'verso': [0, 1]}],
    # sotto il corridoio (strumenti/livelli/hall.py): i corridoi, la porta in alto torna al corridoio, il passaggio in
    # basso scende alla hall; dalla hall l'arco torna su ai corridoi e il tubo (l'ascensore) scende alla hall di sotto
    'base_corridoi': [{'rett': [628, 198, 717, 206], 'zona': 'base_corridoio', 'entrata': [672, 538], 'verso': [0, -1]},
                      {'rett': [607, 748, 736, 756], 'zona': 'base_hall', 'entrata': [[632, 712], 214],
                       'verso': [0, 1]},
                      # ai lati (strumenti/livelli/ali.py): a destra il corridoio dritto, la svolta e su la porta rossa;
                      # a sinistra il corridoio col gradino (il suo capo sinistro per ora e' chiuso)
                      {'rett': [0, 320, 10, 440], 'zona': 'base_ala_sinistra', 'entrata': [1324, [330, 434, 207, 290]],
                       'verso': [-1, 0]},
                      {'rett': [1334, 320, 1344, 440], 'zona': 'base_ala_destra', 'entrata': [20, [330, 497]],
                       'verso': [1, 0]}],
    'base_ala_destra': [{'rett': [0, 320, 10, 505], 'zona': 'base_corridoi', 'entrata': [1324, [330, 434]],
                         'verso': [-1, 0]},
                        {'rett': [1334, 320, 1344, 505], 'zona': 'base_svolta', 'entrata': [20, [330, 497]],
                         'verso': [1, 0]}],
    'base_svolta': [{'rett': [0, 320, 10, 505], 'zona': 'base_ala_destra', 'entrata': [1324, [330, 497]],
                     'verso': [-1, 0]},
                    {'rett': [1005, 0, 1176, 10], 'zona': 'base_porta_rossa', 'entrata': [673, 740], 'verso': [0, -1]}],
    'base_porta_rossa': [{'rett': [520, 748, 828, 756], 'zona': 'base_svolta', 'entrata': [1091, 20], 'verso': [0, 1]}],
    'base_ala_sinistra': [{'rett': [1334, 195, 1344, 300], 'zona': 'base_corridoi', 'entrata': [20, [207, 290, 330, 434]],
                           'verso': [1, 0]},
                          # la porta vicino all'angolo: la stanza della protagonista (strumenti/livelli/stanza.py)
                          {'rett': [772, 205, 846, 212], 'zona': 'base_stanza', 'entrata': [484, 467], 'verso': [0, -1]}],
    'base_stanza': [{'rett': [461, 487, 507, 497], 'zona': 'base_ala_sinistra', 'entrata': [809, 226], 'verso': [0, 1]}],
    'base_hall': [{'rett': [628, 100, 717, 112], 'zona': 'base_corridoi', 'entrata': [[632, 712], 740], 'verso': [0, -1]},
                  {'rett': [988, 340, 1033, 366], 'zona': 'base_sotto', 'entrata': [1009, 346], 'verso': [0, 1],
                   'tubo': True}],
    # il tubo (Bru: "devono aprirsi le porte poi il personaggio entra si chiudono le porte ... appari dall'altra parte
    # dentro il tubo che apre la porta fa uscire il personaggio e richiude le porte"): entrando nel vano con le ante
    # aperte la corsa va da sola (TUBO in modello.html), e di la' Lei e' dentro l'altro tubo, nel punto 'entrata'
    'base_sotto': [{'rett': [988, 340, 1033, 366], 'zona': 'base_hall', 'entrata': [1009, 346], 'verso': [0, 1],
                    'tubo': True}],
    'base_combattimento': [{'rett': [590, 748, 754, 756], 'zona': 'base_corridoio', 'entrata': [1245, 338],
                            'verso': [0, 1]}],
    # la caverna segreta (strumenti/livelli/caverna.py): dalla bocca in fondo si torna sotto la grotta dell'albero
    'caverna': [{'rett': [480, 1108, 544, 1120], 'zona': 'albero', 'entrata': [760, 312], 'verso': [0, 1]}],
    # la grande casa (v175, casa_interni.py): dalla scala in cima al giardino si entra nell'atrio dalla sua porta in
    # basso; uscendo da quella porta si torna ai piedi della scala
    'casa_arrivo': [{'rett': [604, 142, 676, 160], 'zona': 'casa_atrio', 'entrata': [512, 598], 'verso': [0, -1]}],
    'casa_atrio': [{'rett': [482, 628, 542, 640], 'zona': 'casa_arrivo', 'entrata': [640, 170], 'verso': [0, 1]},
                   # v182: a sinistra l'atrio e' aperto sul corridoio (Bru: "se vai verso sinistra trovi il corridoio
                   # ... poi sempre piu verso sinistra la porta e infine l'angolo che poi porta alle macerie")
                   {'rett': [0, 248, 16, 536], 'zona': 'casa_corridoio', 'entrata': [940, [248, 536, 264, 540]],
                    'verso': [-1, 0]}],
    # (le strisce d'uscita larghe 16 px: Lei va a passi di 9 e si ferma dove il passo dopo e' fuori)
    'casa_corridoio': [{'rett': [952, 264, 968, 544], 'zona': 'casa_atrio', 'entrata': [28, [264, 540, 248, 536]],
                        'verso': [1, 0]},
                       {'rett': [0, 264, 16, 544], 'zona': 'casa_porta', 'entrata': [940, None], 'verso': [-1, 0]}],
    'casa_porta': [{'rett': [952, 264, 968, 544], 'zona': 'casa_corridoio', 'entrata': [28, None], 'verso': [1, 0]},
                   {'rett': [0, 264, 16, 544], 'zona': 'casa_angolo', 'entrata': [940, [264, 540, 264, 438]],
                    'verso': [-1, 0]}],
    'casa_angolo': [{'rett': [952, 264, 968, 441], 'zona': 'casa_porta', 'entrata': [28, [264, 438, 264, 540]],
                     'verso': [1, 0]},
                    {'rett': [233, 0, 468, 16], 'zona': 'casa_macerie', 'entrata': [[233, 468, 360, 590], 516],
                     'verso': [0, -1]}],
    'casa_macerie': [{'rett': [356, 528, 593, 544], 'zona': 'casa_angolo', 'entrata': [[356, 593, 236, 465], 28],
                      'verso': [0, 1]}],
}

# le stanze della grande casa composte coi pezzi e i segnaposto (strumenti/livelli/casa_stanze.py, Bru: "Puoi creare
# il tutto e mettere dei placeholder nei punti dove ti serve qualcosa?"): le loro uscite, e quelle nuove dell'atrio (a
# destra il salotto) e di casa_porta (la porta intagliata: la sala da pranzo), scritte da casa_stanze.py
# e allo stesso modo le stanze nuove della base (strumenti/livelli/base_stanze.py, Bru: "puoi fare anche le parti
# restanti della base"): dietro le porte d'acciaio dei corridoi e in fondo al corridoio a sinistra
for _nome in ('casa_collegamenti.json', 'base_collegamenti.json', 'cunicoli_collegamenti.json',
              'meridia_collegamenti.json', 'squarcio_collegamenti.json', 'vuoto_collegamenti.json'):
    with open(os.path.join(LIV, _nome), encoding='utf-8') as _f:
        for _z, _u in json.load(_f)['uscite'].items():
            COLLEGAMENTI.setdefault(_z, []).extend(_u)

# chi cammina da solo (Bru, disegni 30 e 31: "possiamo provare questi frame di camminata su e giu' per yhvina?"):
# avanti e indietro sulla colonna x fra y0 e y1 (il piede), i fogli di 12 fotogrammi 40x74 col piede sulla riga 72 e
# le pose ferme (strumenti/protagonisti/yhvina_cammino.py), vel in px/s, ms per fotogramma; i piedi sono un ostacolo
# per Lei
# Per ora nessuno (Bru: "lascia stare la camminata nella stanza infermeria, metteremo lei idle pose per testarla").
# Yhvina va e viene nell'infermeria (Bru, dicembre 2026: "implementiamo la camminata verso sinistra di yhvina", il loro
# GIF di 12 fotogrammi, yhvina_lato.py): ai due capi resta in attesa (fluttua, il loro foglio dell'attesa), poi cammina
# di lato fino all'altro capo; il disegno la mostra rivolta a destra, verso sinistra la pagina la specchia. Il piede:
# nella camminata il mezzo dei piedi (riga 77, la piu' bassa: fluttua anche camminando), nell'attesa (24, 80). Dalla
# v163 (Bru: "ingrandiscila tu") la camminata e' ingrandita di 8/7, alla misura dell'attesa: fotogrammi 49x79
def _anim(nome):
    """un'animazione di Bru riportata a 1:1 (strumenti/protagonisti/animazione_gif.py): striscia e tempi"""
    with open(os.path.join(LIV, 'pezzi', 'personaggi', nome + '.json'), encoding='utf-8') as f:
        return json.load(f)


def _posa(file, fw, fh, px, py, seq, da=0, a=0, giro=None):
    """una posa di quando resta ferma un po': la striscia, il fotogramma, il piede e la sequenza [fotogramma, ms]; da =
    il fotogramma della idle da cui parte, a = quello da cui la idle riprende quando finisce, giro = il tratto della
    sequenza che si ripete quando la posa gira di continuo (tutta)"""
    return {'file': file, 'fw': fw, 'fh': fh, 'px': px, 'py': py, 'seq': seq, 'da': da, 'a': a,
            'giro': giro or [0, len(seq)]}


_YA2, _YA3, _VGA = _anim('yhvina_attesa_2'), _anim('yhvina_attesa_3'), _anim('veronica_guardia_alta')
# le pose di quando resta ferma un po', una a caso a ogni sosta (mai la stessa due volte di fila). Bru: "ecco le altre
# animazioni da implementare per i personaggi quando restano troppo tempo fermi" (le loro GIF 62, 63, 64 a 3x e 4x):
# Yhvina sbadiglia; Yhvina legge (compare lo sgabello, si siede, compare il libro e gira le pagine coi tempi di Bru;
# il disegno finisce seduta: si rialza rifacendo al contrario lo sgabello e il libro); Veronica in guardia alta (i
# guantoni davanti al viso, due colpi), due giri. v200 (Bru: "ho corretto le animazioni di yhvina che sbadiglia e che
# legge", le loro GIF 89 e 90 a 3x): partono dalla sua nuova idle di fronte (yhvina_ferma_davanti, il piede 24,78):
# lo sbadiglio (85 fotogrammi) dal suo fotogramma 1 al 32, la lettura (133) dal 17, poi la idle per 17 fotogrammi,
# lo sgabello e il libro fino al 63, le pagine. v217 (Bru: "le animazioni di yhvina non vanno in loop continuo si
# interrompono come mai?"): niente si taglia piu' a meta' giro. Ogni posa parte quando la idle arriva al fotogramma da
# cui il disegno la continua ('da') e la idle riprende da quello dopo ('a'); giocando con lei la posa si ripete finche'
# non si muove, come quelle di Lei: la lettura da seduta (il fotogramma 133 e' uguale al 75: gira dal 76 al 133, 9 s,
# una pagina a giro)
_SEDUTA_DA, _INIZIO_LETTURA, _GIRO_LETTURA = 17, 63, 75    # la fine della idle, le pagine, il giro da seduta
POSE_YHVINA = [
    _posa('pezzi/personaggi/yhvina_posa_aura.png', 44, 86, 21, 82, [[k, 80] for k in range(16)] * 4),
    _posa('pezzi/personaggi/yhvina_attesa_3.png', 48, 91, 24, 78, [[k, _YA3['tempi'][k]] for k in range(_YA3['n'])]),
    _posa('pezzi/personaggi/yhvina_attesa_2.png', 48, 91, 24, 78,
          [[k, _YA2['tempi'][k]] for k in range(_YA2['n'])]
          + [[k, _YA2['tempi'][k]] for k in range(_INIZIO_LETTURA - 1, _SEDUTA_DA - 1, -1)],
          da=16, a=2, giro=[_GIRO_LETTURA, _YA2['n']]),
    # la levitazione di fronte (la sua vecchia attesa) non c'e' piu': Bru l'ha eliminata dall'editor (v202)
]
# ferma di spalle da un po': la levitazione di spalle (Bru, la striscia 78, 24 fotogrammi)
POSE_YHVINA_SU = [_posa('pezzi/personaggi/yhvina_levita_dietro.png', 48, 91, 24, 80, [[k, 50] for k in range(24)] * 3)]
PATTUGLIA_YHVINA = {'tipo': 'lato', 'chi': 'yhvina', 'y': 455, 'x0': 540, 'x1': 745,
                    'vel': (745 - 540) / (6 * 12 * 0.07),    # sei giri interi da un capo all'altro
                    # ai capi: due giri interi della idle, poi una posa; onda = i fotogrammi della idle in un su e giu'
                    'giri': 2, 'onda': 16,
                    'lato': 'pezzi/personaggi/yhvina_vola_destra.png', 'n': 12, 'ms': 70, 'fw': 64, 'fh': 91,
                    'px': 40, 'py': 78, 'lato_sx': 'pezzi/personaggi/yhvina_vola_sinistra.png', 'pxs': 23,
                    'attesa': 'pezzi/personaggi/yhvina_ferma_davanti.png', 'an': 32, 'ams': 90,
                    'afw': 48, 'afh': 91, 'apx': 24, 'apy': 78,
                    # la posa quando resta ferma un po' (Bru: "implementiamo la posa di yhvina quando rimane ferma per
                    # un po come abbiamo fatto per la protagonista", il loro GIF 46, yhvina_lato.py --posa): a ogni capo
                    # del giro, dopo l'attesa, quattro giri della posa (16 fotogrammi, 80 ms), poi riparte. Con l'aura
                    # arancio come quella di Lei nella posa JoJo (Bru: "puoi metterle l'aura come quella del
                    # protagonista ma arancione?"): la tela 44x86, la posa a x 5, y 10
                    'pose': POSE_YHVINA}
# Veronica nella sala combattimento (Bru, la loro striscia 56: "ecco le altre animazioni da implementare per i
# personaggi quando restano troppo tempo fermi"; strumenti/protagonisti/veronica_guardia.py): un camminatore 'fermo',
# che non cammina: la posa ferma per 'sosta' secondi, poi la guardia (16 fotogrammi 48x76, 80 ms, rivolta a sinistra
# verso l'arena) pgiri volte, poi di nuovo ferma. Il piede: il mezzo delle suole, la riga piu' bassa
GUARDIA_VERONICA = {'tipo': 'fermo', 'x': 1085, 'y': 475, 'sosta': 5.0,
                    'ferma': 'pezzi/personaggi/veronica.png', 'fw': 40, 'fh': 74, 'px': 20, 'py': 72,
                    'pose': [_posa('pezzi/personaggi/veronica_guardia.png', 48, 76, 22, 74,
                                   [[k, 80] for k in range(16)] * 3),
                             _posa('pezzi/personaggi/veronica_guardia_alta.png', _VGA['fw'], _VGA['fh'],
                                   _VGA['piede'][0], _VGA['piede'][1],
                                   [[k, _VGA['tempi'][k]] for k in range(_VGA['n'])] * 2)]}
# Dal v183 Veronica corre (Bru, il foglio 71: "implementiamo i frame per i movimenti nelle 4 direzioni di veronica";
# strumenti/protagonisti/veronica_cammino.py, 12 fotogrammi 48x80 per verso, 50 ms come la loro GIF): un camminatore
# 'giro' che fa un rettangolo sul lato destro della sala, accanto all'arena: su, a destra, giu', a sinistra. Al suo
# posto (il primo punto, rivolta all'arena) resta ferma 4 s e fa una delle pose di guardia; negli angoli non si ferma.
# GUARDIA_VERONICA resta per rimetterla ferma.
GIRO_VERONICA = {'tipo': 'giro', 'chi': 'veronica', 'vel': 56,
                 'punti': [[1085, 475, 4.0, True], [1085, 300, 0, False], [1180, 300, 0, False], [1180, 475, 0, False]],
                 'ferma': 'pezzi/personaggi/veronica.png', 'fw': 40, 'fh': 74, 'px': 20, 'py': 72,
                 'giu': 'pezzi/personaggi/veronica_giu.png', 'su': 'pezzi/personaggi/veronica_su.png',
                 'destra': 'pezzi/personaggi/veronica_destra.png', 'sinistra': 'pezzi/personaggi/veronica_sinistra.png',
                 'n': 12, 'ms': 50, 'cfw': 48, 'cfh': 80,
                 'piedi': {'giu': [23, 78], 'su': [23, 78], 'destra': [22, 78], 'sinistra': [25, 78]},
                 'pose': GUARDIA_VERONICA['pose']}
CAMMINATORI = {'base_infermeria': [PATTUGLIA_YHVINA], 'base_combattimento': [GIRO_VERONICA]}

# I personaggi da provare (Bru: "puoi mettere un pulsante con il quale cambio personaggio cosi provo anche gli altri
# due"): oltre a Lei, Veronica e Yhvina coi loro fogli. Per verso la corsa e la posa ferma (n > 1: un'attesa animata;
# k il fotogramma coi piedi piu' vicini), le pose di quando resta ferma un po' (dopo quanto si annoia Lei, il cursore),
# 'continua': la posa scelta si ripete finche' non si muove (se no una dopo l'altra), 'onda': chi fluttua, i fotogrammi
# di un su e giu' in volo e da ferma (un orologio solo, che non riparte mai: avanzaPG in modello.html), 'vel' rispetto
# alla velocita' di Lei: 1 (Bru: "Veloci come Lei"). Il passo dei loro disegni sarebbe 0.38 per Veronica (circa 62
# px/s, misurato sul piede a terra nei fotogrammi di lato, per 1,15 il ritmo delle gambe) e 0.25 per Yhvina (40 come
# nel suo giro): alla velocita' di Lei i fotogrammi restano coi loro tempi e i piedi scivolano. Nella sala dove sta, il suo doppione ('chi') non si vede.
def _pg(file, n, ms, fw, fh, px, py, k=0, specchio=False):
    return {'file': 'pezzi/personaggi/' + file, 'n': n, 'ms': ms, 'fw': fw, 'fh': fh, 'px': px, 'py': py, 'k': k,
            'specchio': specchio}
PG = {
    'veronica': {'nome': 'Veronica', 'vel': 1.0, 'pose': GUARDIA_VERONICA['pose'],
                 'corsa': {'giu': _pg('veronica_giu.png', 12, 50, 48, 80, 23, 78),
                           'su': _pg('veronica_su.png', 12, 50, 48, 80, 23, 78),
                           'destra': _pg('veronica_destra.png', 12, 50, 48, 80, 22, 78),
                           'sinistra': _pg('veronica_sinistra.png', 12, 50, 48, 80, 25, 78)},
                 'ferma': {'giu': _pg('veronica.png', 1, 0, 40, 74, 20, 72),
                           'su': _pg('veronica_su.png', 1, 0, 48, 80, 23, 78, k=3),
                           'destra': _pg('veronica_destra.png', 1, 0, 48, 80, 22, 78),
                           'sinistra': _pg('veronica_sinistra.png', 1, 0, 48, 80, 25, 78)}},
    'yhvina': {'nome': 'Yhvina', 'vel': 1.0, 'continua': True, 'onda': [12, 16], 'pose': POSE_YHVINA,
               'pose_su': POSE_YHVINA_SU,
               # come si muove (dicembre 2026, Bru: "Implementiamo le modifiche a yhvina che si muova a destra
               # sinistra sotto e sopra", la loro GIF coi quattro versi, strisce_yhvina.py --vola): 12 fotogrammi 64x91
               # a 70 ms per verso, di lato scivola in avanti; il piede tiene la testa dov'e' nella idle dello stesso
               # verso, cosi' fra ferma e in moto la testa non salta
               'corsa': {'giu': _pg('yhvina_vola_giu.png', 12, 70, 64, 91, 32, 82),
                         'su': _pg('yhvina_vola_su.png', 12, 70, 64, 91, 32, 79),
                         'destra': _pg('yhvina_vola_destra.png', 12, 70, 64, 91, 40, 78),
                         'sinistra': _pg('yhvina_vola_sinistra.png', 12, 70, 64, 91, 23, 78)},
               # ferma: le sue idle di Bru (strisce 77, 76, 80 e la GIF 82, 32 fotogrammi 48x91 a 90 ms; strisce_yhvina.py
               # e animazione_gif.py), una per verso: si muovono tutte
               'ferma': {'giu': _pg('yhvina_ferma_davanti.png', 32, 90, 48, 91, 24, 78),
                         'su': _pg('yhvina_ferma_dietro.png', 32, 90, 48, 91, 24, 78),
                         'destra': _pg('yhvina_ferma_destra.png', 32, 90, 48, 91, 21, 78),
                         'sinistra': _pg('yhvina_ferma_sinistra.png', 32, 90, 48, 91, 26, 78)}},
}

# le porte della base che si aprono quando Lei si avvicina (strumenti/livelli/porte.py: i fotogrammi da chiusa ad
# aperta, dove stanno, il riquadro dove Lei le apre; la porta della stanza e' un pezzo, coi fotogrammi al posto suo)
with open(os.path.join(LIV, 'porte.json'), encoding='utf-8') as _f:
    PORTE = _f.read()
PORTE = json.loads(PORTE)['porte']
with open(os.path.join(LIV, 'casa_porte.json'), encoding='utf-8') as _f:      # la porta blindata fra lo studio e il cammino (casa_blindata.py)
    PORTE.update(json.load(_f)['porte'])
# la sala teletrasporto (strumenti/livelli/teletrasporto.py): la piattaforma che si accende dal computer
with open(os.path.join(LIV, 'teletrasporto.json'), encoding='utf-8') as _f:
    TELE = json.load(_f)
# le porte e la sala teletrasporto in due immagini sole (la pagina ha gia' tante immagini): le loro y nell'atlante
# (il tubo delle due hall: anche il riflesso delle ante sul pavimento e il vetro da mettere sopra Lei quando e' dentro)
_PF = sorted({os.path.join(LIV, q[k]) for v in PORTE.values() for q in v for k in ('file', 'dietro') if q.get(k)}
             | {os.path.join(LIV, q[k]['file']) for v in PORTE.values() for q in v for k in ('rif', 'vetro') if q.get(k)})
PORTE_ATL, _ys = atlante(_PF)
PORTE_Y = dict(zip(_PF, _ys))
for v in PORTE.values():
    for q in v:
        im_ = Image.open(os.path.join(LIV, q['file']))
        q['w'], q['h'] = im_.width // q['n'], im_.height
        q['ya'] = PORTE_Y[os.path.join(LIV, q['file'])]
        q['yd'] = PORTE_Y[os.path.join(LIV, q['dietro'])] if q.get('dietro') else None
        for k in ('rif', 'vetro'):
            if q.get(k):
                f_ = os.path.join(LIV, q[k].pop('file'))
                im_ = Image.open(f_)
                q[k].update({'w': im_.width // q['n'], 'h': im_.height, 'ya': PORTE_Y[f_]})
_TP = [(TELE['disco'], 'accensione', '_acc'), (TELE['disco'], 'giro', '_giro'),
       (TELE['ologramma'], 'apre', '_ap'), (TELE['ologramma'], 'giro', '_giro'),
       (TELE['lente'], 'file', '')] + [(c, 'file', '') for c in TELE['consoli']] + \
      [(a, 'file', '') for a in TELE.get('artigli', [])]
TELE_ATL, _tp = atlante_scaffali([os.path.join(LIV, d[k]) for d, k, _ in _TP])
for (d, k, suf), (x_, y_) in zip(_TP, _tp):
    d['xa' + suf], d['ya' + suf] = x_, y_


def vapore_di(nome):
    """il vapore freddo ai piedi dei tubi criogenici (strumenti/livelli/base_effetti.py): i veli e la maschera"""
    f = os.path.join(LIV, 'base_effetti.json')
    if not os.path.exists(f):
        return None
    with open(f, encoding='utf-8') as g:
        v = json.load(g)['zone'].get(nome, {}).get('vapore')
    if not v:
        return None
    v = dict(v)
    v['img'] = uri_mappa(os.path.join(LIV, v.pop('file')))
    return v


def notte_di(nome):
    f = os.path.join(LIV, nome + '_notte.json')
    if not os.path.exists(f):
        return None
    with open(f, encoding='utf-8') as g:
        n = json.load(g)
    n.pop('_nota', None)
    n['img'] = uri_mappa(os.path.join(LIV, n.pop('file')))       # WebP senza perdite: la pagina resta sotto i 16 MiB
    if n.get('fronde'):                                          # la cucina: le ombre delle chiome nella luna per terra
        n['fronde'] = {'voci': n['fronde']['voci'], 'img': uri_mappa(os.path.join(LIV, n['fronde']['file']))}
    return n


def vento_di(pianta):
    """le foglie che si muovono fuori dalla finestra (casa_cucina.py)"""
    v = pianta.get('vento')
    return dict({k: v[k] for k in ('x', 'y', 'toni', 'volo', 'masse')},
                img=uri_mappa(os.path.join(LIV, v['file']))) if v else None


def fondo_di(pianta):
    """il colore di fuori mappa: quello della zona, o quello che riempie il bordo del disegno (la base, le caverne)"""
    if pianta.get('fondo'):
        return pianta['fondo']
    a = np.asarray(Image.open(os.path.join(LIV, pianta['mappa'])).convert('RGB')).astype(int)
    b = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    c, n = np.unique(b, axis=0, return_counts=True)
    m = c[n.argmax()]
    return [int(v) for v in m] if (np.abs(b - m).max(1) <= 4).mean() > 0.55 and m.max() < 40 else None


def prove_di(pianta):
    p = pianta.get('prove')
    if not p:
        return None
    img = {'crolli': ('lastra',), 'vampe': ('vampa', 'fiammella'), 'torce': ('torcia', 'fiammella'), 'cancello': ('sbarre',)}
    nomi = sorted({n for k in p if k in img for n in img[k]})
    if p.get('solido'):
        p = dict(p, solido=uri(os.path.join(LIV, p['solido'])))
    return dict(p, img={n: uri(os.path.join(LIV, 'pezzi', 'vuoto', n + '.png')) for n in nomi})


def zona(nome):
    """i dati di una zona per la pagina; e le immagini dei suoi pezzi (file -> data URI)"""
    with open(os.path.join(LIV, nome + '.json'), encoding='utf-8') as f:
        pianta = json.load(f)
    with open(os.path.join(LIV, pianta['pezzi']), encoding='utf-8') as f:
        pezzi = json.load(f)['pezzi']
    assert pianta.get('scala', 1) == 1 and pianta.get('pixel', 1) == 1
    with open(os.path.join(LIV, pianta['fiori']), encoding='utf-8') as f:
        fiori = json.load(f)['fiori']
    # la vita della palude (strumenti/livelli/vita_palude.py): la mappa senza le piante sull'acqua, che la pagina
    # disegna cullate sopra; dove l'acqua si muove; i raggi di luce
    vita = None
    if pianta.get('vita'):
        with open(os.path.join(LIV, pianta['vita']), encoding='utf-8') as f:
            v = json.load(f)
        vita = {'acqua': uri(os.path.join(LIV, v['acqua'])), 'ninfee': uri(os.path.join(LIV, v['ninfee'])),
                'piante': v['piante'], 'raggi': uri(os.path.join(LIV, v['raggi'])), 'lampi': v['lampi']}
        if v.get('nebbia'):                         # la nebbiolina sull'acqua
            vita['nebbia'] = uri(os.path.join(LIV, v['nebbia'])); vita['foschia'] = v['foschia']
        vita['lucciole'] = v.get('lucciole')        # quante lucciole (se no, dalla misura della scena)
    z = {
        'nome': pianta['nome'],
        'mappa': uri_mappa(os.path.join(LIV, vita and v['fondo'] or pianta['mappa'])),
        'vita': vita,
        'passi': corse_di(os.path.join(LIV, pianta['passi'])),
        'prato': prato_di(os.path.join(LIV, pianta['prato'])),
        'pezzi': [[p[0], int(p[1]), int(p[2]), int(p[3]), int(p[4])] for p in pezzi],
        'limiti': pianta['limiti'],
        'vista': pianta.get('vista', 1),                 # le scene coi pixel di Lei, meta' delle altre: mostrate a 2x
        'partenza': pianta['partenza'],
        'verso': pianta['verso'],
        'stanze': [{'nome': s['nome'], 'rett': s['rett']} for s in pianta['stanze']],
        'grotta': bool(pianta.get('grotta')) or pianta.get('nuvole') is False,   # sotto terra (o senza nuvole: il
                                                          # giardino della grande casa): niente ombre di nuvole
        'buio': pianta.get('buio'),
        'bitume': pianta.get('bitume'),
        'aria': pianta.get('aria'),                       # lo Squarcio: la polvere sottile nell'aria (squarcio.py)
        'getti': pianta.get('getti'),                     # lo Squarcio: i getti di vapore dalle giunture                   # i Cunicoli di Jondoh: dove il bitume cola (cunicoli.py)                       # sotto terra: il buio e le luci (caverna.py)
        'luce': uri(os.path.join(LIV, pianta['luce'])) if pianta.get('luce') else None,   # dove arriva la luce
        'guado': uri(os.path.join(LIV, pianta['guado'])) if pianta.get('guado') else None,  # dove Lei guada
        # il pavimento nero lucido della base (base.py): li' Lei e i personaggi si riflettono
        'specchio': uri(os.path.join(LIV, pianta['specchio'])) if pianta.get('specchio') else None,
        'prospettiva': pianta.get('prospettiva'),        # dove Lei rimpicciolisce andando lontano (le pozze)
        'panorama': pianta.get('panorama'),              # sopra questa linea il paesaggio lontano (la cima)
        # l'apparizione di Lei (la comparsa): il prato che si torce, a fotogrammi (strumenti/livelli/apparizione.py)
        'apparizione': (dict({k: pianta['apparizione'][k] for k in ('n', 'rett', 'colonne', 't', 'durata')},
                             img=uri(os.path.join(LIV, pianta['apparizione']['file'])))
                        if pianta.get('apparizione') else None),
        # fuori dalla mappa lo stesso colore del bordo: il bordo dell'immagine non si vede (Bru, dicembre 2026)
        'fondo': fondo_di(pianta),
        'velo': uri(os.path.join(LIV, pianta['velo'])) if pianta.get('velo') else None,     # la palude (velo.py)
        'rampe': pianta.get('rampe'),                    # le scale che salgono di lato (casa_scale.py)
        'prove': prove_di(pianta),                       # le prove del Vuoto (vuoto_ardente.py)
        'fiori': fiori,
        'acqua': None, 'pozza': None, 'animati': {},
        'uscite': [u for u in COLLEGAMENTI.get(nome, []) if u['zona'] in ZONE],
        'camminatori': CAMMINATORI.get(nome, []),
        'porte': [{k: v for k, v in q.items() if k not in ('file', 'dietro')} for q in PORTE.get(nome, [])],
        'tele': dict(TELE) if TELE['zona'] == nome else None,
        # la notte (strumenti/livelli/notte.py, la grande casa fuori): la luce della notte e i tremolii dei lumi
        'notte': notte_di(nome),
        'vapore': vapore_di(nome),
        'vento': vento_di(pianta),
        'tappeto': pianta.get('tappeto'),                # la stanza dei peluche: il tappeto sulla botola (casa_tappeto.py)
        'porta_nascosta': pianta.get('porta_nascosta'),  # la sala con la rampa: la porta sotto la scala (casa_rampa.py)
        'ascensore': pianta.get('ascensore'),            # la cabina: le ante e il quadrante dei piani (casa_stanze.py)
        # le cantine (casa_cantina.py, casa_cantina_sotto.py): il buio pesto e il pulsante della luce per le prove, il
        # diario nel buco, il vino che si muove, i due tesori, El Rechazado e le botti dove ci si nasconde
        **{k: pianta.get(k) for k in ('buio_pesto', 'luce_prova', 'diario', 'vino', 'tesori', 'rechazado', 'nascondigli')},
        # sotto la botola (casa_botola.py, casa_altare.py e le altre): l'anta, le candele che si accendono al passaggio, gli occhi
        # dietro le finestre del cammino, le cose da leggere, la vista che sale verso l'altare
        **{k: pianta.get(k) for k in ('botola', 'candele', 'occhi', 'leggere', 'alza', 'sbuca')},
        # lungo la scala le visioni nel vuoto (casa_visioni.py)
        'visioni': dict(pianta['visioni'], vuoto=uri_mappa(os.path.join(LIV, pianta['visioni']['vuoto']))) if pianta.get('visioni') else None,
    }
    immagini = {f: uri(os.path.join(LIV, f)) for f in sorted(set(p[0] for p in pezzi)
                                                               | {c[k] for c in CAMMINATORI.get(nome, []) for k in ('giu', 'su', 'giu_ferma', 'su_ferma', 'lato', 'lato_sx', 'attesa', 'ferma', 'destra', 'sinistra') if k in c}
                                                               | {p['file'] for c in CAMMINATORI.get(nome, []) for p in c.get('pose', [])})}
    if z['tappeto']:
        immagini[z['tappeto']['file']] = uri(os.path.join(LIV, z['tappeto']['file']))
    for q in (z['occhi'] or []) + ([z['botola']] if z['botola'] else []):
        immagini[q['file']] = uri(os.path.join(LIV, q['file']))
    if z['visioni']:
        v_ = z['visioni']
        for q in (v_['mano']['file'], v_['tv']['file'], v_['ombra']['file'], *(k['file'] for k in v_['fogli']), *v_['figura'].values()):
            immagini[q] = uri(os.path.join(LIV, q))
    for c, k in (('porta_nascosta', 'luce'), ('ascensore', 'quadrante')):
        if z[c]:
            for q in (z[c], z[c][k]):
                immagini[q['file']] = uri(os.path.join(LIV, q['file']))
    for f in {q['file'] for q in (z['luce_prova'], z['vino'], (z['vino'] or {}).get('luna'), z['rechazado'], z['nascondigli'], *(z['tesori'] or [])) if q} | {q[0] for q in (z['vino'] or {}).get('galleggia', [])}:
        immagini[f] = uri(os.path.join(LIV, f))
    # l'acqua (solo al ruscello): i dati per pixel, la tessera, il filo del ruscello; i pezzi con l'acqua a
    # fotogrammi e la pozza
    if nome == 'ruscello':
        with open(os.path.join(ACQUA, 'dati', 'acqua_info.json'), encoding='utf-8') as f:
            acqua = json.load(f)
        acqua.pop('conti', None)
        acqua['dati'] = uri(os.path.join(ACQUA, 'dati', 'acqua_dati.png'))
        acqua['frazioni'] = uri(os.path.join(ACQUA, 'dati', 'acqua_dati_frazioni.png'))
        acqua['luci'] = uri(os.path.join(ACQUA, 'dati', 'acqua_dati_luci.png'))       # le luci sul fondo
        acqua['tessera'] = uri(os.path.join(LIV, 'terreni', 'acqua_radenna_tavolozza.png'))   # coi colori nuovi
        # le ninfee, a pezzi: non sono nella mappa, la pagina le culla sopra l'acqua (acque.py)
        nf = os.path.join(LIV, 'pezzi', 'ruscello', 'ninfee_cullate.json')
        with open(nf, encoding='utf-8') as f:
            nj = json.load(f)
        acqua['ninfee'] = {'img': uri(nf.replace('.json', '.png')), 'pezzi': nj['pezzi'], 'pesce': nj['pesce']}
        z['acqua'] = acqua
        with open(os.path.join(ACQUA, 'pezzi', 'pezzi_anim.json'), encoding='utf-8') as f:
            anim = json.load(f)
        for k, v in anim.items():
            v = dict(v)
            v['img'] = uri(os.path.join(ACQUA, 'pezzi', v.pop('file')))
            if k == 'pozza':
                z['pozza'] = v
            else:
                assert k in immagini, k
                z['animati'][k] = v
    # i pezzi della zona a fotogrammi che si muovono sempre (non solo con l'acqua): il goblin che mangia, la preda
    for k, v in pianta.get('animati', {}).items():
        assert k in immagini, k
        z['animati'][k] = {'img': uri(os.path.join(LIV, v['file'])), 'n': v['n'], 'ms': v['ms'], 'sempre': True,
                           'sfasa': bool(v.get('sfasa'))}
    return z, immagini


dati = {
    'fogli': {
        'fronte': uri(os.path.join(LEI, 'davanti_corsa.png')),
        'spalle': uri(os.path.join(LEI, 'dietro_corsa.png')),
        'spalleFerma': uri(os.path.join(LEI, 'dietro_ferma.png')),
        'lato': uri(os.path.join(LEI, 'lato_corsa.png')),
        'latoSx': uri(os.path.join(LEI, 'lato_sinistro_corsa.png')),
    },
    'zone': {}, 'inizio': ZONA, 'immagini': {},
    'porteAtlante': PORTE_ATL, 'teleAtlante': TELE_ATL,
}
scalda_mappe(ZONE)
for n in ZONE:
    dati['zone'][n], imm = zona(n)
    dati['immagini'].update(imm)
# i fogli dei personaggi da provare: in ogni zona (quelli di Yhvina finiscono nell'atlante qui sotto)
dati['pg'] = PG
for _p in PG.values():
    for _f in ([v['file'] for g in ('corsa', 'ferma') for v in _p[g].values()]
               + [q['file'] for q in _p['pose'] + _p.get('pose_su', [])]):
        if _f not in dati['immagini']:
            dati['immagini'][_f] = uri(os.path.join(LIV, _f))
# i pezzi della grande casa (casa.py) e i fogli di Yhvina che va e viene (l'attesa, la camminata, la posa): tutti in
# un atlante, cosi' le immagini nella pagina restano poche; la pagina li ritaglia in tele separate all'avvio
# v175: anche i pezzi della base (i mobili delle hall tagliati a fasce di 8 righe sono quasi duecento immagini): la
# pagina conta le immagini diverse, e sopra le circa 510 chi e' fuori dall'organizzazione non la apre
_casa = sorted(f for f in dati['immagini'] if f.startswith(('pezzi/casa/', 'pezzi/base/', 'pezzi/cunicoli/',
                                                               'pezzi/meridia/', 'pezzi/squarcio/', 'pezzi/vuoto/',
                                                               'pezzi/jondoh/'))
               or f.startswith('pezzi/personaggi/yhvina_'))
dati['atlantePezzi'] = None
if _casa:
    _atl, _pos = atlante_scaffali([os.path.join(LIV, f) for f in _casa])
    dati['atlantePezzi'] = {'img': _atl, 'rett': {f: [x, y] + list(Image.open(os.path.join(LIV, f)).size)
                                                  for f, (x, y) in zip(_casa, _pos)}}
    for f in _casa:
        del dati['immagini'][f]
# Lei ferma: l'attesa appena si ferma (nelle quattro direzioni); se resta ferma a lungo, una delle animazioni da
# ferma scelta a caso (il salto della corda, il sonno in piedi, la posa JoJo). Il salto di gioia (tre salti) e' quella
# di fine livello: una volta sola, come il rialzo.
# Il punto per terra sta due righe sopra le suole, come nelle corse (suole alla riga 80, punto alla 78)
with open(os.path.join(LEI, 'corsa.json'), encoding='utf-8') as f:
    durate = json.load(f)['durate_ms']


def ferma(foglio, nome, w):
    a = np.asarray(Image.open(os.path.join(LEI, nome + '.png')).convert('RGBA'))[..., 3] > 0
    n = a.shape[1] // w
    assert a.shape[1] == n * w and len(durate[nome]) == n, nome
    suole = int(np.nonzero(a.any(axis=1))[0].max())
    dati['fogli'][foglio] = uri(os.path.join(LEI, nome + '.png'))
    return {'foglio': foglio, 'n': n, 'w': w, 'h': int(a.shape[0]), 'px': w // 2, 'py': suole - 2,
            'durate': durate[nome]}


dati['ferme'] = {'attese': {'giu': ferma('attesa', 'davanti_attesa', 40), 'su': ferma('attesaSu', 'dietro_attesa', 40),
                            'destra': ferma('attesaDx', 'lato_attesa', 40),
                            'sinistra': ferma('attesaSx', 'lato_sinistro_attesa', 40)},
                 'corda': ferma('corda', 'davanti_corda', 64),
                 'dorme': ferma('dorme', 'davanti_dorme', 40),
                 'jojo': ferma('jojo', 'davanti_jojo', 48),
                 'salto': ferma('salto', 'davanti_salto', 64),
                 'rialzo': ferma('rialzo', 'davanti_rialzo', 64)}
# i testi della pagina per le zone che non sono il ruscello (quelli del ruscello sono gia' nella pagina): messi nella
# pagina qui, al posto di quelli del ruscello; e dove non c'e' acqua, i comandi dell'acqua nascosti
TESTI = {
    'comparsa': {'titolo': "L'arrivo nelle pianure",
                 'sotto': "Lei appare qui, dove la lascia il proiettore: attorno ai suoi piedi il prato e' torto, "
                          "come se lo spazio li' si fosse avvitato (le macchie dell'erba girano a spirale e si "
                          "stringono verso di lei). A nord la radura vuota dove Lei si ferma e la Guida le "
                          "spiega la mappa, poi il pasto del goblin e, su per la strada di mattoni, il ruscello di "
                          "Radenna: in cima a ogni zona si passa alla successiva, in fondo si torna indietro. Come "
                          "altrove: le nuvole e le macchie di sole, i fiori e il prato al vento, l'erba che si muove "
                          "ai passi; se Lei resta ferma si annoia.",
                 'aria': "L'arrivo nelle pianure: clicca e usa le frecce per far correre Lei",
                 'carico': "Carico il prato dell'arrivo…"},
    'guida': {'titolo': 'La radura della Guida',
              'sotto': "Uno spazio vuoto, una radura di prato con gli alberi solo attorno: qui Lei si ferma e la "
                       "Guida, dal data pad, le spiega le basi della mappa. A nord il pasto del goblin, a sud il prato "
                       "dove Lei e' apparsa.",
              'aria': "La radura della Guida: clicca e usa le frecce per far correre Lei",
              'carico': "Carico la radura…"},
    'pasto': {'titolo': 'Il pasto del goblin',
              'sotto': "Lei arriva dal prato, da sud. In mezzo alla radura il goblin, di spalle, divora a morsi "
                       "furiosi la preda che ha appena ucciso, un cinghiale, sui resti della piazza antica mangiati "
                       "dall'erba. Dietro di lui la strada di mattoni sale a nord verso la pianura aperta: in cima la "
                       "scena passa al ruscello di Radenna, e dalla strada in fondo al ruscello si torna qui. Come al "
                       "ruscello: le nuvole e le macchie di sole, i fiori al vento, l'erba che si muove ai passi (sui "
                       "mattoni e sulle lastre no); se Lei resta ferma si annoia.",
              'aria': "Il pasto del goblin: clicca e usa le frecce per far correre Lei",
              'carico': "Carico la radura del goblin…"},
}
# le ombre delle nuvole che passano: la tessera (strumenti/livelli/luci.py) e il vento, in pixel al secondo
with open(os.path.join(LIV, 'fiamme_spettro.json'), encoding='utf-8') as _f:      # le fiammelle blu della grande casa
    _fs = json.load(_f)
dati['spettro'] = {'img': uri(os.path.join(LIV, _fs['file'])), 'n': _fs['n'], 'ms': _fs['ms'], 'forme': _fs['forme']}
dati['luci'] = {'ombra': uri(os.path.join(LIV, 'terreni', 'nuvole_ombra.png')), 'vento': [14, 5]}


# l'erba ai passi: quando un piede tocca terra nella corsa. E' il fotogramma in cui la suola arriva sull'ultima riga
# (la 80) e nel fotogramma prima li' non c'era niente (il piede era in aria) o c'era l'altro piede (nessuna colonna in
# comune). Per ognuno: il fotogramma, la colonna di mezzo della suola dal punto per terra (colonna 20) e la larghezza
def appoggi(nome, n, w=40):
    a = np.asarray(Image.open(os.path.join(LEI, nome + '.png')).convert('RGBA'))[..., 3] > 0
    assert a.shape == (81, n * w), nome
    suola = [a[80, i * w:(i + 1) * w] for i in range(n)]
    out = []
    for i in range(n):
        if suola[i].any() and not (suola[i] & suola[i - 1]).any():
            c = np.nonzero(suola[i])[0]
            out.append([i, int((c.min() + c.max()) // 2) - w // 2, int(c.max() - c.min() + 1)])
    assert len(out) == 2, (nome, out)          # un appoggio per piede a ogni giro
    return out


dati['appoggi'] = {'fronte': appoggi('davanti_corsa', 12), 'spalle': appoggi('dietro_corsa', 9),
                   'lato': appoggi('lato_corsa', 12), 'latoSx': appoggi('lato_sinistro_corsa', 12)}
# i fiori in piedi che si muovono col vento: le pose (strumenti/livelli/fiori.py) e dove stanno (ruscello_radenna.py)
with open(os.path.join(LIV, 'terreni', 'fiori.json'), encoding='utf-8') as f:
    _fj = json.load(f)
dati['fiori'] = {'img': uri(os.path.join(LIV, 'terreni', 'fiori.png')), 'w': _fj['w'], 'h': _fj['h'], 'px': _fj['px'],
                 'py': _fj['py'], 'pieghe': _fj['pieghe'], 'specie': _fj['specie']}      # dove stanno: in ogni zona
# i colori del prato della mappa (ruscello_radenna.PRATO): la rampa dal piu' scuro al piu' chiaro e i fiori
_P = TINTE['A']
dati['erba'] = {'rampa': [_P[k] for k in ('profondo', 'scuro', 'medio', 'base', 'luce')],
                'fiori': [_P['petalo'], _P['cuore']]}
# il menu di pausa: il titolo del gioco a misure fisse (font_pausa.py; licenza OFL-Archivo.txt)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pausa_titolo.ttf'), 'rb') as f:
    dati['pausaFont'] = 'data:font/ttf;base64,' + base64.b64encode(f.read()).decode('ascii')
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dialoghi.ttf'), 'rb') as f:      # il riquadro del testo
    dati['dialogoFont'] = 'data:font/ttf;base64,' + base64.b64encode(f.read()).decode('ascii')
print('appoggi', dati['appoggi'])
testo = json.dumps(dati, ensure_ascii=False, separators=(',', ':'))
assert '</' not in testo
# le immagini in file accanto alla pagina (v191, dicembre 2026: coi Cunicoli di Jondoh e Meridia la pagina non stava piu'
# nei 16 MiB). I file propri dell'artefatto si caricano per percorso relativo: ogni immagine diversa (e il font) e'
# scritta una volta sola in self.CARNIVALZ_U, in file u_<hash>.js di al piu' circa 12 MB e 150 immagini l'uno (oltre
# qualche centinaio di immagini in un file chi e' fuori dall'organizzazione non lo apre), caricati prima dello script
# della pagina; i dati le chiamano U[i]. La pagina resta il codice e i dati senza immagini
_RE_URI = r'"(data:(?:image|font)/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=]+)"'
_uri = re.findall(_RE_URI, testo)
_tutte = list(collections.Counter(_uri))           # le diverse, in ordine di comparsa
_indice = {u: i for i, u in enumerate(_tutte)}
testo = re.sub(_RE_URI, lambda m: 'U[%d]' % _indice[m.group(1)], testo)
testo = '(function(U){return ' + testo + ';})(self.CARNIVALZ_U)'
print('immagini nei dati', len(_uri), 'diverse', len(_tutte))
_CARTELLA = os.path.dirname(os.path.abspath(USCITA))
for _f in os.listdir(_CARTELLA):
    if _f.startswith('u_') and _f.endswith('.js'):
        os.remove(os.path.join(_CARTELLA, _f))
FILE_IMMAGINI = []
_gruppo, _peso = [], 0


def _scrivi_gruppo(gruppo):
    corpo = '(self.CARNIVALZ_U=self.CARNIVALZ_U||[]).push(' + ','.join('"' + u + '"' for u in gruppo) + ');\n'
    nome = 'u_' + hashlib.sha1(corpo.encode('ascii')).hexdigest()[:12] + '.js'
    with open(os.path.join(_CARTELLA, nome), 'w', encoding='ascii') as f:
        f.write(corpo)
    FILE_IMMAGINI.append((nome, len(corpo), len(gruppo)))


for _u in _tutte:
    if _gruppo and (_peso + len(_u) > 12_000_000 or len(_gruppo) >= 150):
        _scrivi_gruppo(_gruppo)
        _gruppo, _peso = [], 0
    _gruppo.append(_u)
    _peso += len(_u)
if _gruppo:
    _scrivi_gruppo(_gruppo)
with open(os.path.join(_CARTELLA, 'file_pagina.json'), 'w', encoding='utf-8') as f:
    json.dump({'pagina': os.path.basename(USCITA), 'immagini': [n for n, _, _ in FILE_IMMAGINI]}, f)
with open(MODELLO, encoding='utf-8') as f:
    pagina = f.read()
assert pagina.count('/*DATI*/null') == 1
pagina = pagina.replace('/*DATI*/null', testo)
# i file delle immagini, prima dello script della pagina (in ordine: U e' gia' pieno quando lo script parte)
_i = pagina.rfind('<script', 0, pagina.index(testo))
pagina = pagina[:_i] + ''.join('<script src="%s"></script>\n' % n for n, _, _ in FILE_IMMAGINI) + pagina[_i:]


def cambia(pagina, vecchio, nuovo):
    assert pagina.count(vecchio) == 1, vecchio
    return pagina.replace(vecchio, nuovo)


if ZONA in TESTI:
    T = {k: html.escape(v, quote=True) for k, v in TESTI[ZONA].items()}
    pagina = cambia(pagina, '<title>Prova corsa Lei</title>', '<title>%s</title>' % T['titolo'])
    pagina = cambia(pagina, '<h1>Prova corsa</h1>', '<h1>%s</h1>' % T['titolo'])
    i = pagina.index('<p class="sotto lungo">') + len('<p class="sotto lungo">')
    pagina = pagina[:i] + T['sotto'] + pagina[pagina.index('</p>', i):]
    pagina = cambia(pagina, 'aria-label="Il ruscello di Radenna: clicca e usa le frecce per far correre Lei"',
                    'aria-label="%s"' % T['aria'])
    pagina = cambia(pagina, 'Carico il ruscello…', T['carico'])
if not any(z['acqua'] for z in dati['zone'].values()):
    pagina = cambia(pagina, '<label>Corrente del ruscello', '<label hidden>Corrente del ruscello')
    pagina = cambia(pagina, '<div class="fila" role="group" aria-label="Acqua">',
                    '<div class="fila" role="group" aria-label="Acqua" hidden>')
with open(USCITA, 'w', encoding='utf-8') as f:
    f.write(pagina)
print('zone', ', '.join('%s (%d pezzi, uscite %d)' % (n, len(z['pezzi']), len(z['uscite']))
                         for n, z in dati['zone'].items()),
      '- immagini', len(dati['immagini']), '- pagina %.0f KB' % (len(pagina) / 1024),
      '- file delle immagini', ', '.join('%s %.0f KB (%d)' % (n, b / 1024, k) for n, b, k in FILE_IMMAGINI))
