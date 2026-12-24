# Le parti restanti di Edge III headquarters (dicembre 2026). Bru: "puoi fare anche le parti restanti della base", dopo
# il resto della grande casa coi segnaposto (casa_stanze.py).
#
#   /usr/bin/python3 -I strumenti/livelli/base_stanze.py [cartella_anteprime]      (dalle mappe e dai pezzi, 15 s)
#
# Dietro le porte d'acciaio chiuse dei corridoi (due nel corridoio a destra, due nella svolta, una nel corridoio a
# sinistra) e in fondo a sinistra del corridoio a sinistra, sei stanze composte coi pezzi dei disegni di Bru: il muro di
# fondo, i pilastri, i pannelli, le luci e i citofoni del corridoio a destra (base_ala_destra, righe 167-334), le sue
# piastrelle nere (84x56) e i suoi bordi visti dall'alto (il profilo della fascia in basso, 21 righe), coi varchi da cui
# si entra; dentro i mobili che la base ha gia' (le capsule e i carrelli della degenza, letto, tavolo e sgabello della
# stanza della protagonista, poltrone, divani, tavolini, piante, casse, terminali e il boccione delle hall: quelli a
# fasce si spostano tutti insieme, ogni fascia col suo piede) e i segnaposto numerati di quel che manca (la lista per
# Bru, il seguito di quella della grande casa: dal 30). Le porte chiuse si aprono come quella della stanza (porte.py).
# La porta con l'occhio rosso, quella coi laser e la nicchia della hall di sotto restano come sono.
import json
import os
import re
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_stanze as cs          # noqa: E402
import bolle                       # noqa: E402

ART = cs.ART
NOTA = 'Scritto da strumenti/livelli/base_stanze.py: non toccare a mano.'
SEGNA = 'pezzi/base/segnaposto/'

# i segnaposto della base (come casa_stanze.SEGNAPOSTO: nome sul blocco, descrizione, larghezza e altezza in px sullo
# schermo, dove sta)
SEGNAPOSTO = {
    30: ('RASTRELLIERA', 'rastrelliera di armi appesa al muro (fucili, spade, scudi)', 150, 92, 'muro'),
    31: ('ARMADIETTI', 'fila di armadietti d\'acciaio', 160, 110, 'in_piedi'),
    32: ('BANCO', 'banco da lavoro con attrezzi e pezzi di armi', 140, 72, 'in_piedi'),
    33: ('MANICHINO', 'manichino con armatura o tuta da combattimento', 50, 92, 'in_piedi'),
    34: ('BANCO LAB', 'banco da laboratorio con provette, ampolle e un monitor', 150, 72, 'in_piedi'),
    35: ('MICROSCOPIO', 'microscopio su un tavolino', 52, 62, 'in_piedi'),
    36: ('FRIGO', 'frigorifero dei campioni con l\'anta di vetro', 62, 112, 'in_piedi'),
    37: ('SCHERMO', 'grande schermo sul muro con la mappa e i dati', 300, 112, 'muro'),
    38: ('CONSOLLE', 'consolle di comando curva con tastiere e schermi', 260, 72, 'in_piedi'),
    39: ('TAVOLO TATTICO', 'tavolo tattico olografico', 162, 82, 'in_piedi'),
    40: ('POLTRONA', 'poltrona del comandante', 52, 62, 'in_piedi'),
    41: ('ARMADIETTO', 'armadietto personale', 52, 102, 'in_piedi'),
    42: ('SCRIVANIA', 'scrivania con lampada e computer', 112, 70, 'in_piedi'),
    43: ('BANCONE', 'bancone del self-service con vassoi e cibo', 300, 82, 'in_piedi'),
    44: ('DISTRIBUTORE', 'distributore automatico di bibite e snack', 62, 112, 'in_piedi'),
    45: ('SCAFFALE', 'scaffale metallico con scatole e casse', 142, 122, 'in_piedi'),
    46: ('BIDONI', 'bidoni di metallo', 62, 56, 'in_piedi'),
    47: ('MULETTO', 'muletto (carrello elevatore) piccolo', 92, 82, 'in_piedi'),
}
STANZE_SP = {30: 'armeria', 31: 'armeria', 32: 'armeria', 33: 'armeria', 34: 'laboratorio', 35: 'laboratorio',
             36: 'laboratorio', 37: 'sala comandi', 38: 'sala comandi', 39: 'sala comandi', 40: 'sala comandi',
             41: 'alloggi', 42: 'alloggi', 43: 'mensa', 44: 'mensa', 45: 'magazzino', 46: 'magazzino',
             47: 'magazzino'}

# Il corridoio a destra: le misure del kit (righe e colonne della mappa base_ala_destra)
MURO = (167, 335)              # dalla cima del muro all'ombra in fondo al battiscopa (168 righe)
COLONNA = 480                  # una colonna di muro liscio (fra il pilastro e il pannello)
PILASTRO = (426, 462, 346)     # colonne del pilastro, e fin dove scende il suo piede sul pavimento
PANNELLO = {'righe': (200, 300), 'sx': (1229, 1254), 'mezzo': 760, 'dx': (800, 828)}
LAMPADA = (207, 205, 252, 300)  # x0, y0, x1, y1: la lampada col suo alone
CITOFONO = (358, 276, 380, 304)
CELLA = (335, 434)             # una piastrella liscia (84x56 con la sua fuga in alto e a sinistra)
PIASTRELLA = (84, 56)
FUGA_Y = 322                   # una fuga orizzontale del corridoio (le altre ogni 56 righe)
BORDO = (506, 527, 700)        # il bordo in basso visto dall'alto: righe e una colonna
VUOTO = (1, 9, 14)

# Le stanze: misure della mappa, il varco ('sotto': colonne; 'destra': righe), le campate del muro (fra un pilastro e
# l'altro: 'pannello', 'lampade', 'citofono' o un segnaposto sul muro), i pezzi in piedi ('pezzo': un file di
# pezzi/base; 'mobile': zona/nome di un mobile delle hall, a fasce), i segnaposto
STANZE = {
    'base_armeria': {
        'titolo': "L'armeria", 'W': 1024, 'H': 640, 'varco': ('sotto', 452, 572), 'campate': 4,
        'muro': [('segnaposto', 0, 30), ('lampade', 1), ('pannello', 1), ('segnaposto', 2, 30), ('lampade', 3),
                 ('citofono', 3)],
        'in_piedi': [('segnaposto', 31, 870, 214, (156, 20)), ('segnaposto', 32, 470, 400, (136, 26)),
                     ('segnaposto', 33, 300, 300, (40, 14)), ('segnaposto', 33, 640, 300, (40, 14)),
                     ('mobile', 'base_sotto/casse', 110, 540, (120, 26)), ('pezzo', 'comodino', 760, 214, (34, 10)),
                     ('mobile', 'base_sotto/panca', 870, 300, (110, 14)),
                     ('mobile', 'base_corridoi/fioriera_sx', 960, 540, (40, 14))],
        'partenza': (512, 600), 'verso': (0, -1),
    },
    'base_laboratorio': {
        'titolo': 'Il laboratorio', 'W': 1024, 'H': 640, 'varco': ('sotto', 452, 572), 'campate': 4,
        'muro': [('lampade', 0), ('lampade', 1), ('pannello', 2), ('lampade', 3), ('citofono', 2)],
        'in_piedi': [('pezzo', 'capsula_crio', 110, 226, (80, 26)), ('pezzo', 'capsula_crio', 210, 226, (80, 26)),
                     ('pezzo', 'capsula_crio', 310, 226, (80, 26)), ('pezzo', 'pannello_tubi', 400, 214, (60, 12)),
                     ('pezzo', 'terminale', 760, 216, (40, 12)), ('pezzo', 'monitor_cavi', 820, 214, (60, 12)),
                     ('segnaposto', 36, 920, 214, (58, 18)),
                     ('segnaposto', 34, 420, 420, (146, 26)), ('segnaposto', 34, 640, 420, (146, 26)),
                     ('segnaposto', 35, 820, 440, (48, 16)), ('pezzo', 'carrello_flaconi', 230, 470, (50, 14)),
                     ('pezzo', 'macchina', 600, 214, (40, 12)), ('pezzo', 'cestino', 960, 540, (30, 10))],
        'partenza': (512, 600), 'verso': (0, -1),
    },
    'base_comando': {
        'titolo': 'La sala comandi', 'W': 1024, 'H': 640, 'varco': ('sotto', 452, 572), 'campate': 3,
        'muro': [('lampade', 0), ('segnaposto', 1, 37), ('lampade', 2), ('citofono', 0)],
        'in_piedi': [('segnaposto', 38, 512, 300, (256, 26)), ('segnaposto', 39, 512, 450, (158, 30)),
                     ('segnaposto', 40, 512, 350, (48, 16)), ('mobile', 'base_hall/terminale', 110, 214, (40, 12)),
                     ('mobile', 'base_sotto/terminale', 914, 214, (40, 12)),
                     ('mobile', 'base_hall/poltrona_a1', 360, 330, (44, 16)),
                     ('mobile', 'base_hall/poltrona_a3', 664, 330, (44, 16)),
                     ('mobile', 'base_corridoi/fioriera_sx', 70, 540, (40, 14)), ('mobile', 'base_corridoi/fioriera_sx', 954, 540, (40, 14))],
        'partenza': (512, 600), 'verso': (0, -1),
    },
    'base_alloggi': {
        'titolo': 'Gli alloggi', 'W': 1024, 'H': 640, 'varco': ('sotto', 452, 572), 'campate': 4,
        'muro': [('lampade', 0), ('pannello', 1), ('lampade', 2), ('pannello', 3), ('citofono', 1)],
        'in_piedi': [('stanza', 'letto', 150, 300, (96, 50)), ('stanza', 'letto', 874, 300, (96, 50)),
                     ('pezzo', 'comodino', 250, 214, (34, 10)), ('pezzo', 'comodino', 774, 214, (34, 10)),
                     ('segnaposto', 41, 340, 214, (48, 18)), ('segnaposto', 41, 684, 214, (48, 18)),
                     ('stanza', 'tavolo', 512, 420, (90, 30)), ('stanza', 'sgabello', 440, 430, (28, 10)),
                     ('stanza', 'sgabello', 584, 430, (28, 10)), ('segnaposto', 42, 512, 222, (108, 18)),
                     ('mobile', 'base_corridoi/boccione', 960, 540, (34, 12))],
        'partenza': (512, 600), 'verso': (0, -1),
    },
    'base_mensa': {
        'titolo': 'La mensa', 'W': 1024, 'H': 640, 'varco': ('sotto', 452, 572), 'campate': 4,
        'muro': [('lampade', 0), ('lampade', 3), ('citofono', 3)],
        'in_piedi': [('segnaposto', 43, 420, 232, (296, 30)), ('segnaposto', 44, 800, 214, (58, 18)),
                     ('segnaposto', 44, 870, 214, (58, 18)),
                     ('stanza', 'tavolo', 300, 400, (90, 30)), ('stanza', 'tavolo', 512, 400, (90, 30)),
                     ('stanza', 'tavolo', 724, 400, (90, 30)), ('stanza', 'tavolo', 300, 520, (90, 30)),
                     ('stanza', 'tavolo', 724, 520, (90, 30)),
                     ('stanza', 'sgabello', 236, 410, (28, 10)), ('stanza', 'sgabello', 364, 410, (28, 10)),
                     ('stanza', 'sgabello', 448, 410, (28, 10)), ('stanza', 'sgabello', 576, 410, (28, 10)),
                     ('stanza', 'sgabello', 660, 410, (28, 10)), ('stanza', 'sgabello', 788, 410, (28, 10)),
                     ('stanza', 'sgabello', 236, 530, (28, 10)), ('stanza', 'sgabello', 364, 530, (28, 10)),
                     ('stanza', 'sgabello', 660, 530, (28, 10)), ('stanza', 'sgabello', 788, 530, (28, 10)),
                     ('mobile', 'base_corridoi/boccione', 960, 300, (34, 12)),
                     ('mobile', 'base_corridoi/fioriera_sx', 70, 300, (40, 14))],
        'partenza': (512, 600), 'verso': (0, -1),
    },
    'base_magazzino': {
        'titolo': 'Il magazzino', 'W': 1024, 'H': 640, 'varco': ('destra', 420, 540), 'campate': 4,
        'muro': [('lampade', 1), ('lampade', 3)],
        'in_piedi': [('segnaposto', 45, 130, 220, (138, 22)), ('segnaposto', 45, 300, 220, (138, 22)),
                     ('segnaposto', 45, 640, 220, (138, 22)),
                     ('mobile', 'base_sotto/casse', 470, 330, (120, 26)), ('mobile', 'base_sotto/casse', 200, 470, (120, 26)),
                     ('mobile', 'base_sotto/casse', 640, 540, (120, 26)), ('segnaposto', 46, 860, 300, (58, 16)),
                     ('segnaposto', 46, 380, 560, (58, 16)), ('segnaposto', 47, 820, 420, (88, 26))],
        'partenza': (960, 480), 'verso': (-1, 0),
    },
}

# Le uscite: (zona, chiave) <-> (zona, chiave). Le porte dei corridoi: la porta della stanza della protagonista
# (base_ala_sinistra, uscita [772, 205, 846, 212], arrivo [809, 226]) spostata dove l'abbiamo trovata con la sua copia
# (cv2.matchTemplate: le porte d'acciaio sono uguali)
PORTE_CORRIDOI = {('base_ala_destra', 'porta1'): (-493, 128), ('base_ala_destra', 'porta2'): (223, 128),
                  ('base_svolta', 'porta1'): (-493, 128), ('base_svolta', 'porta2'): (0, 128),
                  ('base_ala_sinistra', 'porta2'): (233, 0)}
LEGAMI = [(('base_ala_destra', 'porta1'), ('base_armeria', 'sotto')),
          (('base_ala_destra', 'porta2'), ('base_laboratorio', 'sotto')),
          (('base_svolta', 'porta1'), ('base_comando', 'sotto')),
          (('base_svolta', 'porta2'), ('base_alloggi', 'sotto')),
          (('base_ala_sinistra', 'porta2'), ('base_mensa', 'sotto')),
          (('base_ala_sinistra', 'fondo'), ('base_magazzino', 'destra'))]
# in fondo a sinistra il corridoio a sinistra continua (righe 474-575 calpestabili al bordo)
FISSI = {('base_ala_sinistra', 'fondo'): {'rett': [0, 474, 10, 575], 'entrata': [20, [474, 575]], 'verso': [1, 0]}}


def kit():
    """i pezzi del kit, dal corridoio a destra"""
    A = np.asarray(Image.open(os.path.join(ART, 'base_ala_destra.png')).convert('RGB'))
    y0, y1 = MURO
    k = {'colonna': A[y0:y1, COLONNA].copy()}
    # il pilastro: dove differisce dal muro liscio (sopra) o dal pavimento (sotto: il piede chiaro)
    x0, x1, yp = PILASTRO
    p = np.zeros((yp - y0, x1 - x0, 4), np.uint8)
    p[..., :3] = A[y0:yp, x0:x1]
    piano = k['colonna'][:, None, :].astype(int)
    diff = np.abs(A[y0:y1, x0:x1].astype(int) - piano).sum(2) > 18
    p[:y1 - y0, :, 3] = np.where(diff, 255, 0)
    giu = A[y1:yp, x0:x1].astype(int).sum(2) > 190
    p[y1 - y0:, :, 3] = np.where(giu, 255, 0)
    k['pilastro'] = p
    r0, r1 = PANNELLO['righe']
    k['pannello'] = (A[r0:r1, PANNELLO['sx'][0]:PANNELLO['sx'][1]].copy(), A[r0:r1, PANNELLO['mezzo']].copy(),
                     A[r0:r1, PANNELLO['dx'][0]:PANNELLO['dx'][1]].copy())
    a, b, c, d = LAMPADA
    k['lampada'] = A[b:d, a:c].copy()
    a, b, c, d = CITOFONO
    k['citofono'] = A[b:d, a:c].copy()
    cx, cy = CELLA
    k['cella'] = A[cy:cy + PIASTRELLA[1], cx:cx + PIASTRELLA[0]].copy()
    k['bordo'] = A[BORDO[0]:BORDO[1], BORDO[2]].copy()          # dal pavimento al vuoto
    return k


def mobili():
    """i mobili a fasce delle hall e degli altri disegni: zona/nome -> pezzi [file, x, y, px, py], il loro riquadro"""
    out = {}
    for z in ('base_hall', 'base_sotto', 'base_corridoi', 'base_stanza', 'base_porta_rossa'):
        for f, x, y, px, py in json.load(open(os.path.join(ART, z + '_pezzi.json')))['pezzi']:
            nome = re.sub(r'_[0-9]+$', '', os.path.basename(f)[:-4])
            out.setdefault(z + '/' + nome, []).append([f, x, y, px, py])
    return out


def piazza(parti, x, y):
    """sposta un mobile (tutte le sue fasce) col mezzo del suo fondo in (x, y)"""
    xs0 = min(q[1] - q[3] for q in parti)
    xs1 = max(q[1] - q[3] + Image.open(os.path.join(ART, q[0])).width for q in parti)
    yb = max(q[2] for q in parti)
    dx, dy = x - (xs0 + xs1) // 2, y - yb
    return [[q[0], q[1] + dx, q[2] + dy, q[3], q[4]] for q in parti]


def bordi(M, interno, K, top):
    """i bordi visti dall'alto attorno all'interno (pavimento e muro): il profilo del bordo del corridoio secondo la
    distanza dall'interno, a scacchiera (angoli dritti); sopra la cima del muro niente bordo"""
    prof = K['bordo']
    n = len(prof)
    fuori = ~interno
    d = ndimage.distance_transform_cdt(fuori, metric='chessboard')
    H, W = interno.shape
    zona = fuori & (d >= 1) & (d <= n) & (np.arange(H)[:, None] >= top)
    ys, xs = np.nonzero(zona)
    M[ys, xs] = prof[d[ys, xs] - 1]
    # la cima dei bordi ai lati: l'orlo dorato del bordo (le sue ultime righe), come il filo in cima al muro
    for r in range(3):
        riga = zona[top + r]
        M[top + r][riga] = prof[n - 1 - r] if r else prof[n - 2]
    return zona


def stanza(nome, S, K, M_, prove=None):
    W, H = S['W'], S['H']
    altezza = MURO[1] - MURO[0]
    nb = len(K['bordo'])
    x0, x1 = 24 + nb, W - 24 - nb               # l'interno fra i bordi
    top = 24                                    # la cima del muro
    yf = top + altezza                          # dove comincia il pavimento
    yb = H - 84                                 # dove comincia il bordo in basso
    M = np.zeros((H, W, 3), np.uint8); M[:] = VUOTO
    interno = np.zeros((H, W), bool)
    interno[top:yb, x0:x1] = True
    tipo, a, b = S['varco']
    if tipo == 'sotto':
        interno[yb:, a:b] = True
    else:
        interno[a:b, x1:] = True
    # il pavimento: la piastrella liscia, la griglia come nel corridoio (le fughe orizzontali ogni 56 righe a partire
    # da una nascosta sotto il battiscopa)
    pw, ph = PIASTRELLA
    gy = yf - (MURO[1] - FUGA_Y)
    for y in range(gy, H, ph):
        for x in range(x0 - pw, W, pw):
            yy0, xx0 = max(y, 0), max(x, 0)
            q = K['cella'][yy0 - y:, xx0 - x:]
            q = q[:max(0, H - yy0), :max(0, W - xx0)]
            M[yy0:yy0 + q.shape[0], xx0:xx0 + q.shape[1]] = q
    pav = interno.copy(); pav[:yf] = False
    # il muro di fondo: la colonna liscia, i pilastri alle estremita' e fra le campate, pannelli, luci, citofoni
    M[top:yf, x0:x1] = K['colonna'][:, None, :]
    nc = S['campate']
    pil_w = K['pilastro'].shape[1]
    bordi_campate = [int(round(x0 + (x1 - x0) * i / nc)) for i in range(nc + 1)]
    campate = [(bordi_campate[i] + (pil_w // 2 if i else pil_w), bordi_campate[i + 1] - (pil_w // 2 if i < nc - 1 else pil_w))
               for i in range(nc)]
    pezzi, ostacoli = [], []
    for voce in S['muro']:
        c0, c1 = campate[voce[1]]
        cm = (c0 + c1) // 2
        if voce[0] == 'pannello':
            sx, mz, dx_ = K['pannello']
            r0 = top + PANNELLO['righe'][0] - MURO[0]
            a0, a1 = c0 + 26, c1 - 26
            M[r0:r0 + sx.shape[0], a0:a0 + sx.shape[1]] = sx
            M[r0:r0 + mz.shape[0], a0 + sx.shape[1]:a1 - dx_.shape[1]] = mz[:, None, :]
            M[r0:r0 + dx_.shape[0], a1 - dx_.shape[1]:a1] = dx_
        elif voce[0] == 'lampade':
            t = K['lampada']; r0 = top + LAMPADA[1] - MURO[0]
            for xc in (c0 + 40, c1 - 40):
                M[r0:r0 + t.shape[0], xc - t.shape[1] // 2:xc - t.shape[1] // 2 + t.shape[1]] = t
        elif voce[0] == 'citofono':
            t = K['citofono']; r0 = top + CITOFONO[1] - MURO[0]
            M[r0:r0 + t.shape[0], cm - t.shape[1] // 2:cm - t.shape[1] // 2 + t.shape[1]] = t
        elif voce[0] == 'segnaposto':
            num = voce[2]
            corto, descr, w, h, dove = cs.SEGNAPOSTO[num]
            cs.ci._metti(M, cs.blocco(num, w, h, dove), cm - w // 2, top + 42)
    for xp in bordi_campate:
        t = K['pilastro']
        xl = min(max(x0, xp - pil_w // 2), x1 - pil_w)
        cs.ci._metti(M, t, xl, top)
    # i bordi visti dall'alto e il varco
    zona_bordi = bordi(M, interno, K, top)
    M[~interno & ~zona_bordi] = VUOTO              # fuori dalla stanza il buio (le piastrelle andavano dappertutto)
    # i pezzi in piedi
    os.makedirs(os.path.join(ART, SEGNA), exist_ok=True)
    elenco = []
    for voce in S['in_piedi']:
        tipo_p, chi, x, y, osta = voce
        if tipo_p == 'segnaposto':
            corto, descr, w, h, dove = cs.SEGNAPOSTO[chi]
            f = SEGNA + 'segnaposto_%02d.png' % chi
            Image.fromarray(cs.blocco(chi, w, h, dove)).save(os.path.join(ART, f))
            pezzi.append([f, x, y, w // 2, h - 1])
            elenco.append(chi)
        elif tipo_p == 'pezzo':
            f = 'pezzi/base/%s.png' % chi
            im = Image.open(os.path.join(ART, f))
            pezzi.append([f, x, y, im.width // 2, im.height - 1])
        elif tipo_p == 'stanza':
            pezzi += piazza(M_['base_stanza/' + chi], x, y)
        else:
            pezzi += piazza(M_[chi], x, y)
        if osta:
            w_, d_ = osta
            ostacoli.append((x - w_ // 2, y - d_, x + w_ // 2, y + 3))
    # dove si cammina: il pavimento lontano dal muro e dai bordi, il varco fino al bordo della mappa
    ok = np.zeros((H, W), bool)
    ok[yf + 6:yb - 4, x0 + 4:x1 - 4] = True
    uscite = {}
    if tipo == 'sotto':
        ok[yb - 4:, a + 4:b - 4] = True
        uscite['sotto'] = {'rett': [a + 4, H - 12, b - 4, H], 'entrata': [(a + b) // 2, H - 40], 'verso': [0, -1]}
    else:
        ok[a + 4:b - 4, x1 - 4:] = True
        uscite['destra'] = {'rett': [W - 10, a + 4, W, b - 4], 'entrata': [W - 30, [a + 4, b - 4]], 'verso': [-1, 0]}
    for xa, ya, xb, yb_ in ostacoli:
        ok[max(0, ya):yb_, max(0, xa):xb] = False
    lab, n = ndimage.label(ok)
    px, py = S['partenza']
    if lab[py, px]:
        ok = lab == lab[py, px]
    # lo specchio: il pavimento nero senza le fughe (la piastrella: le sue righe e colonne scure)
    cella = K['cella'].astype(int).sum(2)
    fughe_c = np.zeros((ph, pw), bool)
    fughe_c[cella < np.median(cella) - 12] = True
    sp = pav.copy()
    for y in range(gy, H, ph):
        for x in range(x0 - pw, W, pw):
            yy0, xx0 = max(y, 0), max(x, 0)
            q = fughe_c[yy0 - y:, xx0 - x:][:max(0, H - yy0), :max(0, W - xx0)]
            sp[yy0:yy0 + q.shape[0], xx0:xx0 + q.shape[1]] &= ~q
    Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
    for suff, mm in (('_passi', ok), ('_specchio', sp)):
        im = np.zeros((H, W, 4), np.uint8); im[mm] = 255
        Image.fromarray(im).save(os.path.join(ART, nome + suff + '.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': pezzi}, f)
    meta = {'_nota': S['titolo'] + ' di Edge III headquarters, fatta da strumenti/livelli/base_stanze.py coi pezzi dei '
                                   'disegni di Bru e i segnaposto di quel che manca.',
            'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
            'verso': list(S['verso']), 'grotta': True, 'specchio': nome + '_specchio.png',
            'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
    if any(q[0] == bolle.TUBO for q in pezzi):    # i tubi criogenici con le bollicine che salgono (bolle.py)
        meta['animati'] = {bolle.TUBO: {'file': bolle.STRISCIA, 'n': bolle.N, 'ms': bolle.MS, 'sfasa': True}}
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
            ax, ay, bx, by = u['rett']
            vv[ay:by, ax:bx] = (vv[ay:by, ax:bx] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(vv).save(os.path.join(prove, nome + '_passi.png'))
    print(nome, (W, H), 'pezzi', len(pezzi), 'segnaposto', elenco, 'passi', int(ok.sum()), 'colori',
          len(np.unique(M.reshape(-1, 3), axis=0)))
    return uscite


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    cs.SEGNAPOSTO.update(SEGNAPOSTO)
    K = kit()
    M_ = mobili()
    uscite = dict(FISSI)
    for (z, chiave), (dx, dy) in PORTE_CORRIDOI.items():
        uscite[(z, chiave)] = {'rett': [772 + dx, 205 + dy, 846 + dx, 212 + dy], 'entrata': [809 + dx, 226 + dy],
                               'verso': [0, 1]}
    for nome, S in STANZE.items():
        for chiave, u in stanza(nome, S, K, M_, prove).items():
            uscite[(nome, chiave)] = u
    coll = {}
    for a, b in LEGAMI:
        for da, a_ in ((a, b), (b, a)):
            r = uscite[da]['rett']
            entrata = list(uscite[a_]['entrata'])
            if isinstance(entrata[1], list) and (r[0] == 0 or r[2] >= 1000):    # da un varco di lato a un altro
                entrata[1] = [r[1], r[3]] + entrata[1][-2:]
            coll.setdefault(da[0], []).append({'rett': r, 'zona': a_[0], 'entrata': entrata,
                                               'verso': uscite[a_]['verso']})
    with open(os.path.join(ART, 'base_collegamenti.json'), 'w') as f:
        json.dump({'_nota': NOTA + " Le uscite delle stanze nuove della base, aggiunte a quelle di costruisci.py.",
                   'uscite': coll}, f, indent=1, ensure_ascii=False)
    lista = [{'numero': n, 'nome': SEGNAPOSTO[n][1], 'stanza': STANZE_SP[n], 'larghezza': SEGNAPOSTO[n][2],
              'altezza': SEGNAPOSTO[n][3], 'dove': SEGNAPOSTO[n][4]} for n in sorted(SEGNAPOSTO)]
    with open(os.path.join(ART, 'base_segnaposto.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


if __name__ == '__main__':
    main()
