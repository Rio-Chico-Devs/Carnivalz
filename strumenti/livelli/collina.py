"""La salita rifatta e la cima della collina, ricalcate dai disegni di Bru (dicembre 2026: "adesso ti mando le sezioni
della collina, hai quella successiva e la collina").

  pianura -> (a destra) salita -> (il sentiero sale fra i terrazzi, in alto) cima

La salita: il disegno nuovo e' la salita di prima (in basso a sinistra uguale pixel per pixel) col sentiero che ora sale
coi gradini fra i terrazzi fino al bordo in alto; a destra il fianco della collina e il cielo. La cima: il prato in
cima alla collina col sentiero che sale dal fondo, i terrazzi coi nostri alberi ai lati, in fondo le montagne nella
nebbia. Il ricalco e' quello della pianura e della salita (pianura_salita.py): i disegni ridotti per aree alla stessa
scala (1280/1408: la cima 756x1134, i suoi alberi grandi come quelli della salita), il prato sui cinque toni del
nostro, il resto in una tavolozza sola dai due disegni; le nostre piante (piante138) dove il disegno le ha, e sotto il
disegno della pianta prende il terreno attorno.

  /usr/bin/python3 -I strumenti/livelli/collina.py SALITA.jpg CIMA.jpg [anteprime/]

Scrive art/livelli/{salita,cima}.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json. I disegni non vanno
nel repo.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import pozze as pz                # noqa: E402
import pasto_goblin as pg         # noqa: E402
import rammendo                   # noqa: E402

LIV = rr.LIV
LUM = pz.LUM
RAMPA = pz.RAMPA
SCALA = 1280 / 1408
COLORI = 64
ROSA = 2
P = 'pezzi/piante138/'

# le piante dei disegni (l'angolo in alto a sinistra del nostro pezzo, 1 se specchiato), trovate confrontando i
# nostri pezzi col disegno in scala (anche solo il tronco, per quelle con la chioma fuori dal disegno)
SCENE = {
    'salita': {
        'misura': (1280, 640),
        'piante': [('albero_alto_138', 16, 403, 0), ('albero_alto_138', 208, 411, 1), ('albero_alto_138', 0, -65, 0),
                   ('albero_alto_138', 230, -97, 1), ('albero_alto_138', 342, -72, 1),
                   ('albero_alto_138', -42, 195, 0), ('albero_alto_138', 1044, 83, 0),
                   ('albero_alto_138', 1124, 391, 1),
                   ('cespuglio_138_4', 348, 582, 0), ('cespuglio_138_8', 374, 193, 0),
                   ('cespuglio_138_6', 867, 552, 0), ('cespuglio_138_4', 203, 250, 0),
                   ('cespuglio_138_6', 701, 280, 0), ('cespuglio_138_3', 999, 220, 0),
                   ('cespuglio_138_8', 1073, 570, 0), ('cespuglio_138_8', 829, 270, 0),
                   ('cespuglio_138_3', 495, 103, 0)],
        # il sentiero: dal fondo sale, al bivio a sinistra i gradini del terrazzo in alto a sinistra, a destra i
        # gradini fino al bordo in alto (verso la cima)
        'sentiero': [[(678, 640), (662, 600), (668, 562), (648, 520), (648, 487), (634, 450), (604, 412), (566, 375),
                      (522, 337), (492, 306), (440, 292), (380, 290), (330, 280), (305, 262), (290, 230), (282, 195),
                      (270, 188), (200, 190), (150, 188), (145, 150), (150, 115), (220, 110), (300, 112), (305, 150),
                      (298, 185), (330, 215), (360, 236), (420, 240), (500, 238), (530, 228), (575, 205), (640, 190),
                      (700, 186), (745, 178), (755, 150), (765, 118), (760, 90), (740, 60), (735, 30), (740, 0),
                      (870, 0), (880, 40), (885, 80), (870, 110), (840, 140), (830, 175), (812, 205), (790, 220),
                      (720, 228), (650, 240), (600, 250), (590, 262), (606, 281), (625, 306), (662, 337), (694, 375),
                      (725, 412), (750, 450), (762, 487), (781, 519), (787, 562), (818, 600), (828, 640)]],
        # il cielo e le colline lontane a destra
        'pareti': [[(1185, 0), (1280, 0), (1280, 330), (1225, 325), (1195, 300), (1185, 200)]],
        # sotto le chiome dei due alberi in basso a sinistra continua la parete del terrazzo (solo sotto i pezzi, come
        # nella salita di prima: quella parte del disegno e' la stessa)
        'nascoste': [[(0, 390), (410, 390), (410, 440), (350, 440), (300, 445), (260, 455), (220, 470), (180, 482),
                      (120, 500), (60, 505), (0, 510)]],
        'apri': [('sinistra', 500, 640)],
        'anello': 6,
        # dietro l'albero a destra: il cielo e le colline lontane (si rifanno ognuno col suo)
        'sfondo': [[(1040, 0), (1280, 0), (1280, 190), (1245, 175), (1160, 215), (1100, 240), (1040, 240)],
                   [(1100, 240), (1160, 215), (1245, 175), (1280, 190), (1280, 330), (1225, 325), (1195, 300),
                    (1185, 240)]],
        'pianta': {"nome": "La salita", "partenza": [60, 590], "verso": [1, 0],
                   "_nota": "La salita, ricalcata dal disegno di Bru da strumenti/livelli/collina.py: il sentiero di terra "
                            "sale coi gradini fra i terrazzi della collina, dal prato in basso fino al bordo in alto (di "
                            "la' la cima); al bivio i gradini salgono al terrazzo in alto a sinistra.",
                   "stanze": [{"nome": "Il sentiero", "rett": [560, 0, 900, 640]},
                              {"nome": "La salita", "rett": [0, 0, 1280, 640]}]},
    },
    # la cima: gli alberi del disegno non sono i nostri pezzi pari pari (non combaciano): i nostri stanno sui loro
    # tronchi, nel verso piu' simile (posati a occhio, poi il confronto in una finestra di 24 pixel)
    'cima': {
        'misura': (756, 1134),
        'piante': [('albero_alto_138', 22, 113, 1), ('albero_alto_138', 543, 117, 0),
                   ('albero_alto_138', -46, 634, 0), ('albero_alto_138', 608, 633, 1),
                   ('albero_alto_138', 7, 906, 1), ('albero_alto_138', 563, 902, 1),
                   ('cespuglio_138_8', 5, 287, 0), ('cespuglio_138_5', 702, 280, 0), ('cespuglio_138_3', 228, 386, 0),
                   ('cespuglio_138_8', -1, 454, 0), ('cespuglio_138_8', 703, 447, 0), ('cespuglio_138_2', 404, 509, 0),
                   ('cespuglio_138_5', 405, 786, 0), ('cespuglio_138_5', 430, 965, 0), ('cespuglio_138_6', 679, 1052, 0),
                   ('cespuglio_138_4', 141, 1077, 0)],
        # il sentiero dal fondo fin nel prato (attorno e' prato: si cammina comunque)
        'sentiero': [[(370, 655), (452, 655), (472, 700), (442, 760), (422, 820), (404, 880), (412, 940), (432, 1000),
                      (472, 1060), (484, 1134), (288, 1134), (288, 1060), (298, 1000), (298, 940), (288, 880),
                      (298, 800), (318, 760), (348, 715)]],
        'pareti': [],
        'apri': [],
        'anello': 8,
        'sfondo': [[(0, 0), (756, 0), (756, 268), (0, 268)]],
        # la linea di Bru (lo screenshot del 17/12/2026, il centro del tratto): sopra c'e' il panorama, dove non si
        # cammina e non passano le ombre delle nuvole ("you should be able to walk only in the lower part", "cloud
        # shadows dont have to be seen in the landscape panorama")
        'panorama': [(0, 273), (7, 274), (39, 273), (58, 274), (95, 276), (110, 276), (117, 277), (122, 280),
                     (131, 293), (135, 297), (141, 299), (167, 303), (173, 306), (192, 321), (197, 329), (210, 367),
                     (215, 374), (219, 376), (229, 376), (272, 376), (279, 375), (292, 367), (306, 362), (330, 348),
                     (340, 345), (350, 344), (438, 344), (445, 346), (471, 361), (480, 364), (492, 367), (504, 368),
                     (518, 366), (551, 365), (554, 362), (564, 339), (567, 334), (582, 318), (591, 310), (598, 305),
                     (602, 304), (621, 301), (642, 290), (649, 286), (666, 283), (683, 278), (703, 272), (727, 267),
                     (755, 266)],
        'pianta': {"nome": "La cima della collina", "partenza": [380, 1080], "verso": [0, -1],
                   "_nota": "La cima della collina, ricalcata dal disegno di Bru da strumenti/livelli/collina.py: il "
                            "prato in cima col sentiero che sale dal fondo (di la' la salita), i terrazzi coi nostri "
                            "alberi ai lati, in fondo le montagne nella nebbia.",
                   "stanze": [{"nome": "Il belvedere", "rett": [150, 250, 610, 450]},
                              {"nome": "La cima", "rett": [0, 0, 756, 1134]}]},
    },
}


def ricalchi(disegni, misure):
    """le mappe: il prato sulla nostra rampa, il resto i disegni ridotti per aree in una tavolozza sola (come
    pianura_salita.py, ma ogni disegno alla sua misura)"""
    fatti = []
    for disegno, (W, H) in zip(disegni, misure):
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
        fatti.append((prato, tono, b))
    rng = np.random.default_rng(5)
    campioni = [b[~p][rng.choice((~p).sum(), 40000, replace=False)] for (p, _, b) in fatti]
    tav = pz.kmeans(np.concatenate(campioni), COLORI)
    rosa = lambda b: (b[..., 0] - b[..., 1] > 45) & (b[..., 2] - b[..., 1] > 5)
    tav = np.concatenate([tav, pz.kmeans(np.concatenate([b[rosa(b)] for (_, _, b) in fatti]), ROSA)])
    colori = np.concatenate([RAMPA, tav])
    mappe = []
    for (prato, tono, b) in fatti:
        q0 = pz.vicino(b, tav) + len(RAMPA)
        q0[prato] = tono[prato]
        q = pz.moda(q0, 2, 1)
        fiori = q0 >= len(colori) - ROSA
        q[fiori] = q0[fiori]
        mappe.append((q, prato, b))
    return mappe, colori


def sagoma(n, x, y, sp, W, H):
    """dove il nostro pezzo copre la scena, e il suo piede"""
    a = np.asarray(Image.open(os.path.join(LIV, P + n + '.png')).convert('RGBA'))[..., 3] > 0
    with open(os.path.join(LIV, P + n + '.json')) as f:
        px, py = json.load(f)['piede']
    h, w = a.shape
    if sp:
        a, px = a[:, ::-1], w - 1 - px
    m = np.zeros((H, W), bool)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    m[ya:yb, xa:xb] = a[ya - y:yb - y, xa - x:xb - x]
    return m, (x + px, y + py)


def panorama(cfg, W):
    """per ogni colonna la prima riga sotto la linea del panorama (None se la scena non ce l'ha)"""
    pts = cfg.get('panorama')
    if not pts:
        return None
    return np.floor(np.interp(np.arange(W), [p[0] for p in pts], [p[1] for p in pts]) + 0.5).astype(int)


def poligono(punti, W, H):
    im = Image.new('L', (W, H), 0)
    if punti:
        ImageDraw.Draw(im).polygon(punti, fill=1)
    return np.asarray(im) > 0


def spostamenti(q, colori, buco, fonte, margine=160):
    """il buco riempito a pezzi interi copiati dal resto della mappa vicina e cuciti dove si somigliano (lo shift-map
    di OpenCV, come il bosco delle pozze): le pareti e i prati continuano. I pixel restano quelli della tavolozza"""
    cv2 = pz._cv2()
    H, W = q.shape
    ys, xs = np.nonzero(buco)
    y0, y1 = max(0, ys.min() - margine), min(H, ys.max() + 1 + margine)
    x0, x1 = max(0, xs.min() - margine), min(W, xs.max() + 1 + margine)
    a = np.ascontiguousarray(np.clip(np.rint(colori[q[y0:y1, x0:x1]]), 0, 255).astype(np.uint8)[..., ::-1])
    d = np.zeros_like(a)
    cv2.xphoto.inpaint(a, ((fonte & ~buco)[y0:y1, x0:x1] * 255).astype(np.uint8), d, cv2.xphoto.INPAINT_SHIFTMAP)
    chiave = lambda c: (c[..., 0].astype(np.int64) << 16) | (c[..., 1].astype(np.int64) << 8) | c[..., 2]
    indice = {}
    for i, k in enumerate(chiave(np.clip(np.rint(colori), 0, 255).astype(np.int64)).tolist()):
        indice.setdefault(k, i)
    q = q.copy()
    m = buco[y0:y1, x0:x1]
    pezzo = q[y0:y1, x0:x1]
    pezzo[m] = [indice.get(k, -1) for k in chiave(d[..., ::-1][m].astype(np.int64)).tolist()]
    if (pezzo < 0).any():                        # nessuno spostamento ci arriva: il pixel buono piu' vicino
        _, (iy, ix) = ndimage.distance_transform_edt(pezzo < 0, return_indices=True)
        pezzo = pezzo[iy, ix]
    q[y0:y1, x0:x1] = pezzo
    return np.where(buco, pz.moda(q), q)                    # i pixel soli del rattoppo: il colore piu' comune attorno


def scena(nome, q, prato, colori, anteprima):
    cfg = SCENE[nome]
    W, H = cfg['misura']
    # le piante del disegno sono i nostri pezzi (piante138) in piedi negli stessi posti; sotto, il disegno della pianta
    # va via (anche l'orlo fino a 6 pixel che ha i suoi colori: chiome, tronchi viola, fiori) e prende il terreno
    c = colori.astype(int)
    albero = ((c[:, 1] - c[:, 0] >= 8) & (c[:, 1] >= c[:, 2])) | ((c[:, 0] > c[:, 1]) & (c[:, 2] >= c[:, 1] - 8))
    albero[:len(RAMPA)] = False
    albero[len(c) - ROSA:] = True
    piante = []
    tolto = np.zeros((H, W), bool)
    senza = np.zeros((H, W), bool)
    # 'via': le piante del disegno che vanno tolte senza metterci il nostro pezzo: il buco si vede tutto, si riempie
    # a pezzi interi copiati dalla mappa (spostamenti, piu' sotto)
    for (n, x, y, sp) in cfg.get('via', []) + cfg['piante']:
        m, piede = sagoma(n, x, y, sp, W, H)
        via = m.copy()
        for _ in range(cfg['anello']):
            via |= pz.gonfia(via, 1) & albero[q]
        if (n, x, y, sp) in cfg.get('via', []):
            # fino a 12 pixel attorno anche i fili scuri del disegno della pianta (i contorni dei rami): il nero
            # verdastro ovunque, gli scuri fuori dalle pareti dei terrazzi (le loro crepe restano)
            if 'pareti_m' not in locals():
                pareti_m = np.zeros((H, W), bool)
                for poli in cfg['pareti']:
                    pareti_m |= poligono(poli, W, H)
                lum_q, cq = (colori @ LUM)[q], c[q]
                nero = (lum_q < 25) & (cq[..., 1] >= cq[..., 0])
                filo = nero | ((lum_q < 50) & ~pareti_m)
            via |= pz.gonfia(via, 12) & filo
            senza |= via
            continue
        tolto |= via
        w = Image.open(os.path.join(LIV, P + n + '.png')).size[0]
        piante.append((n, sp, m, piede, rr.impronta(n, w, 0), w))
    # il buco: dove si vede (l'orlo fuori dai nostri pezzi) col rammendo (pezzetti veri della mappa); sotto i pezzi,
    # che non si vede, il pixel piu' vicino
    sagome = np.zeros((H, W), bool)
    for (_, _, m, _, _, _) in piante:
        sagome |= m
    if senza.any():
        q = spostamenti(q, colori, senza & ~tolto, ~(senza | pz.gonfia(tolto, 2) | sagome))
    if tolto.any():
        _, (iy, ix) = ndimage.distance_transform_edt(tolto, return_indices=True)
        vicino = q[iy, ix]
        orlo = tolto & ~pz.stringi(sagome, 2)
        # le fonti: il cielo e le montagne dietro le chiome si rifanno col cielo, il resto col resto
        zona = np.zeros((H, W), int)
        for k, poli in enumerate(cfg['sfondo']):
            zona[poligono(poli, W, H)] = k + 1
        fonti = np.stack([~pz.gonfia(tolto, 4) & (zona == z) for z in range(len(cfg['sfondo']) + 1)])
        # il rammendo dimezza tre volte: la mappa si allarga a multipli di 8 (la cima e' 756x1134) e poi si taglia
        pad = ((0, -H % 8), (0, -W % 8))
        q = rammendo.rammenda(np.pad(vicino, pad, mode='edge'), colori, np.pad(orlo, pad), np.pad(~tolto, pad),
                              np.pad(zona, pad, mode='edge'), np.pad(fonti, ((0, 0),) + pad), lato=7)[:H, :W]
    # le ombre ai piedi: sul prato lungo la sua rampa, sul resto un tono piu' scuro
    yy, xx = np.mgrid[0:H, 0:W]
    giu = np.zeros((H, W), int)
    for (n, sp, m, (fx, fy), _, w) in piante:
        rx = max(5.0, 0.32 * w); ry = max(2.5, rx * 0.32)
        if 'albero_alto' in n:
            rx, ry = max(13.0, 0.13 * w), 6.0
        e = ((xx - fx - 3) / rx) ** 2 + ((yy - fy + 1) / ry) ** 2
        giu += np.where(e < 0.55, 2, np.where(e <= 1, 1, 0))
    out = pg.scendi(colori[q].astype(float), giu)
    lum_c = colori @ LUM
    scuro = np.array([int(np.argmin(np.where(lum_c < lum_c[i] - 6, ((colori - colori[i] * 0.78) ** 2).sum(-1), 1e9)))
                      if lum_c[i] > lum_c.min() + 6 else i for i in range(len(colori))])
    fuori = (giu > 0) & (q >= len(RAMPA))
    q2 = q.copy()
    for k in range(2):
        q2 = np.where(fuori & (giu > k), scuro[q2], q2)
    out[fuori] = colori[q2][fuori]
    # dove si cammina: il prato e il sentiero; non le pareti dei terrazzi, le rocce, il cielo
    verde = ps_verdi(colori)[q]
    coperto = sagome
    terra = np.full((H, W), 3)
    terra[verde] = 0
    for poli in cfg['sentiero']:
        terra[poligono(poli, W, H)] = 1
    if cfg.get('sentiero_maschera') is not None:     # il sentiero trovato dai colori (valle.py)
        terra[cfg['sentiero_maschera']] = 1
    if coperto.any():
        _, (iy, ix) = ndimage.distance_transform_edt(coperto, return_indices=True)
        terra = terra[iy, ix]
    for poli in cfg['pareti']:
        terra[poligono(poli, W, H)] = 3
    for poli in cfg.get('nascoste', []):
        terra[coperto & poligono(poli, W, H)] = 3
    ok = terra < 3
    ok |= ~ok & pz.pezzetti(~ok, 80)          # i puntini (sassolini, ciuffi) dentro dove si cammina
    # le chiazze di terra nel prato (chiuse dal prato o dal sentiero) si camminano: niente ostacoli invisibili;
    # i sassi (grigi) e le pareti (bruno scuro) no
    tan = (lum_c >= 125) & (c[:, 0] > c[:, 1]) & (c[:, 1] > c[:, 2]) & (c[:, 0] - c[:, 2] >= 70)
    tan[:len(RAMPA)] = False
    lab, nl = ndimage.label(~ok)
    if nl:
        idx = np.arange(1, nl + 1)
        quanti = ndimage.sum(np.ones((H, W)), lab, idx)
        quota = ndimage.mean(tan[q].astype(float), lab, idx)
        bordo = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        for i, (nq, qt) in enumerate(zip(quanti, quota)):
            if i + 1 not in bordo and nq < 6000 and qt >= 0.5:
                ok[lab == i + 1] = True
    yy, xx = np.ogrid[:H, :W]
    for (n, _, m, (fx, fy), (rx, ry), _) in piante:
        ok &= ((xx - fx) / rx) ** 2 + ((yy - fy) / ry) ** 2 > 1
    cielo = panorama(cfg, W)
    if cielo is not None:
        ok &= yy >= cielo[None, :]
    ok[:76] = False
    ok[:, :22] = ok[:, -22:] = False
    ok[-6:] = False
    for (lato, y0, y1) in cfg['apri']:
        ok = pz.apri(ok, lato, y0, y1)
    ok = pz.principale(ok)
    # i pezzi: i nostri, in piedi
    pezzi = []
    for (n, sp, m, (fx, fy), _, _) in piante:
        nf = n + ('_specchio' if sp else '')
        if sp and not os.path.exists(os.path.join(LIV, P + nf + '.png')):
            raise SystemExit('manca ' + nf)
        with open(os.path.join(LIV, P + nf + '.json')) as f:
            px, py = json.load(f)['piede']
        pezzi.append([P + nf + '.png', int(fx), int(fy), int(px), int(py)])
    pezzi.sort(key=lambda p: p[2])
    rr._salva(out, os.path.join(LIV, nome + '.png'))
    cammino = np.zeros((H, W, 4), np.uint8)
    cammino[ok] = (255, 255, 255, 255)
    rr._salva(cammino, os.path.join(LIV, nome + '_passi.png'))
    pr = np.zeros((H, W, 4), np.uint8)
    pr[prato & ~sagome] = (255, 255, 255, 255)
    rr._salva(pr, os.path.join(LIV, nome + '_prato.png'))
    nota = "Scritto da strumenti/livelli/%s: non toccare a mano." % cfg.get('script', 'collina.py')
    with open(os.path.join(LIV, nome + '_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": []}, f)
        f.write('\n')
    with open(os.path.join(LIV, nome + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede "
                                   "nel disegno]. Le nostre piante (piante138) dove il disegno le ha.",
                   "pezzi": pezzi}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    pianta = dict(cfg['pianta'])
    pianta.update({"mappa": nome + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2,
                   "pezzi": nome + "_pezzi.json", "passi": nome + "_passi.png", "prato": nome + "_prato.png",
                   "fiori": nome + "_fiori.json", "limiti": [0, 0, W, H]})
    if cielo is not None:
        # a tratti: [x, y] = da questa colonna in poi il panorama finisce alla riga y (sopra niente ombre di nuvole)
        pianta['panorama'] = [[int(x), int(cielo[x])] for x in range(W) if x == 0 or cielo[x] != cielo[x - 1]]
    with open(os.path.join(LIV, nome + '.json'), 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if anteprima:
        im = Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).convert('RGBA')
        for p_ in pezzi:
            s = Image.open(os.path.join(LIV, p_[0])).convert('RGBA')
            im.alpha_composite(s, (p_[1] - p_[3], p_[2] - p_[4])) if (p_[1] - p_[3] >= 0 and p_[2] - p_[4] >= 0) \
                else im.paste(s, (p_[1] - p_[3], p_[2] - p_[4]), s)
        im.convert('RGB').save(os.path.join(anteprima, nome + '.png'))
        v = np.asarray(im.convert('RGB')).astype(float)
        v[~ok] = v[~ok] * 0.45 + np.array([200, 0, 0]) * 0.55
        Image.fromarray(v.astype(np.uint8)).save(os.path.join(anteprima, nome + '_passi.png'))
    return out, ok, pezzi


def ps_verdi(c):
    """i colori del prato e dell'erba (anche le ombre scure sul prato)"""
    c = c.astype(int)
    return (c[:, 1] - c[:, 0] >= 12) & (c[:, 1] >= c[:, 2]) & (c @ LUM >= 40)


def main(salita, cima, anteprima=None, scrivi=True):
    if anteprima:
        os.makedirs(anteprima, exist_ok=True)
    nomi = ('salita', 'cima')
    mappe, colori = ricalchi([salita, cima], [SCENE[n]['misura'] for n in nomi])
    if anteprima:
        for n, (q, _, _) in zip(nomi, mappe):
            Image.fromarray(np.clip(np.rint(colori[q]), 0, 255).astype(np.uint8)).save(
                os.path.join(anteprima, n + '_ricalco.png'))
    for n, (q, prato, _) in zip(nomi, mappe):
        out, ok, pezzi = scena(n, q, prato, colori, anteprima)
        print('%s: %d pezzi, %d pixel dove si cammina' % (n, len(pezzi), ok.sum()))


if __name__ == '__main__':
    main(*sys.argv[1:])
