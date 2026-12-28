#!/usr/bin/env python3
"""La prateria (la valle) senza alberi (dicembre 2026, Bru: "nella prateria rimuovi gli alberi, devono esserci solo le
cime di albero nella parte inferiore, sposta l'arbusto che vedi a destra in modo che non vada in conflitto con il
sasso").

I cinque alberi_alto_138 sono tolti e i cespugli addosso ai sassi spostati; sotto le piante la mappa di valle.py era
riempita alla buona (non si vedeva): qui muro, montagna e prato continuano con pezzi interi di roccia ed erba vere, presi
dalla valle, dall'arena e dalla salita (stessa mano, stessi colori) e cuciti lungo le crepe (rattoppo.py).

  /usr/bin/python3 -I strumenti/livelli/valle_prateria.py [anteprime/]        (1 minuto, 4 processi)

Parte dalla valle del commit BASE; scrive valle.png, _pezzi.json, _passi.png, _prato.png. Dopo valle.py va rilanciato
(cambiando BASE).
"""
import io
import json
import os
import subprocess
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2                       # noqa: E402
import numpy as np               # noqa: E402
from PIL import Image            # noqa: E402
from scipy import ndimage        # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import rattoppo as ra            # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
BASE = '9b234c2'
W, H = 1280, 720
ERBA, MURO, MONTE, CHIARO = 1, 2, 3, 4

# i cespugli che si spostano: posto di prima (piede) -> posto nuovo
SPOSTA = {(1060, 490): (968, 486), (940, 295): (916, 299), (400, 233): (386, 241)}

# le sorgenti nelle altre scene: scena, riquadro, e dentro cosa non si copia (ceppi, sassi, tronchi)
FOGLI = [('arena', (0, 196, 216, 314), [(68, 284, 110, 314), (142, 276, 196, 314), (206, 240, 216, 314)]),
         ('arena', (0, 452, 126, 572), [(100, 516, 126, 572), (72, 530, 83, 541)]),
         ('arena', (1012, 176, 1280, 306), [(1012, 176, 1036, 306), (1078, 288, 1126, 306), (1140, 292, 1280, 306)]),
         ('arena', (1066, 428, 1280, 560), [(1066, 428, 1132, 514), (1066, 520, 1072, 560)]),
         ('salita', (574, 112, 716, 196), [(574, 150, 640, 196), (640, 172, 716, 196)]),
         ('salita', (892, 340, 1122, 452), [(892, 340, 900, 452), (964, 440, 1002, 452), (1118, 390, 1122, 452)])]
# dove non si copia nella valle: sassi, legni, ciuffi isolati, chiazze di terra, il sentiero, il cielo, le siepi
FUORI = [(425, 178, 458, 208), (450, 163, 478, 184), (578, 143, 606, 162), (760, 143, 790, 162), (784, 183, 806, 200),
         (782, 236, 812, 254), (962, 243, 1040, 302), (946, 336, 976, 360), (1195, 338, 1250, 376),
         (1028, 116, 1048, 132), (1186, 160, 1218, 182), (1224, 190, 1280, 226), (146, 280, 196, 320),
         (183, 366, 219, 392), (0, 386, 50, 434), (112, 538, 148, 562), (430, 566, 514, 622), (390, 602, 414, 620),
         (540, 505, 584, 535), (941, 535, 1066, 592), (1072, 436, 1202, 512), (340, 72, 360, 94), (276, 303, 322, 336),
         (130, 376, 170, 412), (1000, 302, 1050, 338), (148, 166, 184, 192), (248, 338, 392, 402), (772, 286, 886, 334),
         (936, 386, 1070, 430), (180, 130, 276, 192), (1022, 142, 1116, 186), (1140, 250, 1262, 372), (224, 418, 254, 446),
         (300, 442, 330, 478), (204, 82, 248, 112), (845, 52, 925, 108), (1262, 100, 1280, 164), (128, 330, 246, 372),
         (0, 140, 40, 156), (398, 108, 420, 156), (840, 160, 860, 250), (560, 0, 1000, 92), (0, 436, 340, 720),
         (0, 590, 1280, 720), (1220, 460, 1280, 720), (482, 318, 494, 346)]
SENTIERO = [(560, 720), (470, 380), (560, 330), (640, 270), (550, 214), (560, 180), (640, 160), (570, 120), (630, 76),
            (700, 76), (730, 160), (640, 205), (750, 265), (610, 370), (740, 450), (700, 500), (850, 545), (700, 640),
            (760, 720)]
MONTAGNA = [(470, 0), (574, 0), (610, 50), (640, 74), (600, 92), (560, 98), (470, 104)]
CHIARI = [[(820, 0), (850, 0), (850, 50), (846, 90), (820, 90)], [(1036, 0), (1070, 0), (1118, 60), (1118, 104),
                                                                 (1034, 108), (1030, 40)]]

# dove il muro bruno finisce contro la montagna grigia: lungo una crepa vera della montagna
CREPA = [(316, 0), (323, 17), (332, 30), (337, 50), (331, 62), (333, 78), (338, 92)]
# i buchi in piu' (ombre ai piedi, resti dei disegni delle piante) e la guida: cosa c'e' dietro, dal basso dell'ordine
PEZZE = {
    'sinistra': {'box': (0, 0, 236, 400), 'meno': [(197, 246, 276, 310), (204, 78, 236, 114)],
                 'buchi': [[(0, 335), (168, 335), (172, 392), (52, 394), (50, 386), (0, 384)], [(8, 300), (70, 300), (70, 345), (8, 345)],
                           [(140, 132), (208, 138), (206, 174), (140, 180)], [(16, 90), (46, 90), (46, 108), (16, 108)]],
                 'guida': [(ERBA, None), (MURO, [(0, 0), (236, 0), (236, 104), (183, 107), (95, 118), (60, 116), (0, 118)]),
                           (MURO, [(0, 226), (80, 221), (164, 209), (190, 200), (190, 300), (150, 306), (0, 306)])]},
    # fra il muro bruno e la montagna grigia: la roccia continua, il piede a riga 100 circa
    'mezzo': {'box': (204, 0, 476, 172), 'meno': [(204, 0, 236, 78), (204, 114, 236, 172)],
              'buchi': [[(204, 80), (262, 80), (262, 110), (204, 110)], [(296, 0), (466, 0), (468, 104), (296, 112)], [(258, 98), (390, 98), (390, 138), (258, 138)],
                        [(386, 106), (420, 106), (450, 148), (450, 170), (426, 170), (404, 138), (392, 124)]],
              'guida': [(ERBA, None), (MURO, [(204, 0), (330, 0), (338, 94), (300, 104), (250, 107), (204, 108)]),
                        (MONTE, CREPA + [(400, 97), (476, 98), (476, 0)]),
                        (MURO, [(366, 128), (398, 128), (432, 186), (366, 186)])],
              # accanto alla crepa la montagna e' quella vera, 178 pixel piu' a destra
              'posati': [(CREPA + [(x + 14, y) for x, y in CREPA[::-1]], (178, 0))]},
    'destra': {'box': (834, 0, 1062, 190),
               'buchi': [[(885, 134), (1000, 134), (1000, 176), (890, 176)],
                         [(846, 40), (930, 40), (930, 110), (834, 102), (834, 66)],    # il cespuglietto mozzato sul muro
                         [(1028, 114), (1050, 114), (1050, 134), (1028, 134)]],
               'guida': [(ERBA, None), (CHIARO, [(834, 0), (1062, 0), (1062, 100), (1037, 103), (1000, 114),
                                                 (960, 126), (935, 129), (834, 129)])]},
    'angolo': {'box': (1056, 0, 1280, 200),
               'buchi': [[(1120, 150), (1246, 150), (1246, 190), (1120, 190)],
                         [(1246, 96), (1280, 96), (1280, 168), (1246, 168)]],
               'guida': [(ERBA, None), (CHIARO, [(1056, 0), (1280, 0), (1280, 95), (1265, 94), (1180, 90), (1114, 91),
                                                 (1062, 101), (1056, 101)])]},
    'c235': {'box': (180, 236, 290, 320),
             'guida': [(ERBA, None), (MURO, [(180, 236), (290, 236), (275, 262), (235, 283), (195, 300), (180, 302)])]},
    'c400': {'box': (352, 180, 446, 250),
             'guida': [(ERBA, None), (MURO, [(352, 180), (427, 180), (430, 200), (400, 222), (366, 232), (352, 236)])]},
    'c816': {'box': (766, 80, 866, 146), 'guida': [(ERBA, None), (CHIARO, [(766, 80), (866, 80), (866, 126), (851, 126),
                                                                           (820, 116), (782, 98), (766, 96)])]},
    'c940': {'box': (894, 236, 990, 314),
             'guida': [(ERBA, None), (MURO, [(894, 236), (990, 236), (990, 280), (940, 273), (905, 263), (894, 260)])]},
    'c1090': {'box': (1034, 254, 1150, 344),
              'guida': [(ERBA, None), (MURO, [(1034, 254), (1150, 254), (1150, 306), (1090, 291), (1045, 283),
                                              (1034, 282)])]},
    'c1060': {'box': (1008, 422, 1118, 514), 'guida': [(ERBA, None)]},
}


def di_base(nome):
    return io.BytesIO(subprocess.run(['git', '-C', QUI, 'show', '%s:art/livelli/%s' % (BASE, nome)],
                                     capture_output=True, check=True).stdout)


def rgb(nome):
    return np.asarray(Image.open(di_base(nome)).convert('RGB'))


def poligono(p):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(p, np.int32)], 1)
    return m.astype(bool)


def sagoma(f, x, y, px, py):
    a = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))[..., 3] > 0
    m = np.zeros((H + 600, W + 600), bool)
    m[300 + y - py:300 + y - py + a.shape[0], 300 + x - px:300 + x - px + a.shape[1]] = a
    return m[300:-300, 300:-300]


def verde(a):
    a = a.astype(int)
    return a[..., 1] >= a[..., 0]


def erba_o_roccia(a):
    v = cv2.medianBlur(verde(a).astype(np.uint8), 5) > 0
    return np.where(v, ERBA, MURO)


def alla_tavolozza(a, tav):
    """ogni colore al piu' vicino della tavolozza (Lab)"""
    c, inv = np.unique(a.reshape(-1, 3), axis=0, return_inverse=True)
    d = ((ra.lab(c)[:, None] - ra.lab(tav)[None]) ** 2).sum(-1)
    return tav[np.argmin(d, 1)][inv.reshape(-1)].reshape(a.shape)


def schiarisci(a, dove, chiari):
    """i colori della roccia 'dove' portati, per quantili di luce, sulla rampa della parete chiara in fondo"""
    lum = np.array([0.3, 0.59, 0.11])
    c, inv, n = np.unique(a[dove], axis=0, return_inverse=True, return_counts=True)
    c2, n2 = np.unique(chiari, axis=0, return_counts=True)
    c2 = c2[n2 > n2.sum() * 0.012]; n2 = n2[n2 > n2.sum() * 0.012]
    o, o2 = np.argsort(c @ lum), np.argsort(c2 @ lum)
    q = (np.cumsum(n[o]) - n[o] / 2) / n.sum()
    q2 = np.cumsum(n2[o2]) / n2.sum()
    nuovo = np.empty_like(c)
    nuovo[o] = c2[o2][np.clip(np.searchsorted(q2, q), 0, len(c2) - 1)]
    r = a.copy()
    r[dove] = nuovo[inv.reshape(-1)]
    return r


def prepara():
    M = rgb('valle.png')
    tav = np.unique(M.reshape(-1, 3), axis=0)
    pezzi = json.load(di_base('valle_pezzi.json'))
    P = pezzi['pezzi']
    buco = np.zeros((H, W), bool)
    for f, x, y, px, py in P:
        s = sagoma(f, x, y, px, py)
        buco |= ndimage.binary_dilation(s, np.ones((3, 3)), iterations=8 if 'albero' in f else 5)
    for z in PEZZE.values():
        for p in z.get('buchi', []):
            buco |= poligono(p)
    # i grigi dei sassi accanto ai cespugli restano (il buco del cespuglio ci entrava)
    a = M.astype(int)
    grigio = (a.max(-1) - a.min(-1) < 48) & (a.sum(-1) > 150) & (a[..., 0] >= a[..., 1])
    sotto = np.zeros((H, W), bool)
    for f, x, y, px, py in P:
        sotto |= ndimage.binary_dilation(sagoma(f, x, y, px, py), np.ones((3, 3)), iterations=1)
    for x0, y0, x1, y1 in ((962, 243, 1040, 302), (1076, 436, 1202, 512), (425, 178, 458, 208)):
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
        buco &= ~(m & grigio & ~sotto)
    buco |= ndimage.binary_fill_holes(buco) & ~ndimage.binary_opening(ndimage.binary_fill_holes(buco) & ~buco, np.ones((12, 12)))
    # il foglio delle sorgenti: la valle, poi in colonna i pezzi delle altre scene
    FW = W + 10 + 270
    F = np.zeros((H, FW, 3), np.uint8)
    buono = np.zeros((H, FW), bool)
    cl = np.zeros((H, FW), int)
    F[:, :W] = M
    b = ~ndimage.binary_dilation(buco, np.ones((3, 3)), iterations=1)
    for x0, y0, x1, y1 in FUORI:
        b[y0:y1, x0:x1] = False
    b &= ~ndimage.binary_dilation(poligono(SENTIERO), np.ones((3, 3)), iterations=14)
    cl[:, :W] = erba_o_roccia(M)
    mo = poligono(MONTAGNA)
    b |= mo
    cl[:, :W][mo & (cl[:, :W] == MURO)] = MONTE
    ch = np.zeros((H, W), bool)
    for p in CHIARI:
        ch |= poligono(p)
    b |= ch & ~ndimage.binary_dilation(buco, np.ones((3, 3)), iterations=1)
    chiari = ch & (cl[:, :W] == MURO) & ~buco
    cl[:, :W][ch & (cl[:, :W] == MURO)] = CHIARO
    buono[:, :W] = b
    y = 0
    for nome, (x0, y0, x1, y1), no in FOGLI:
        q = alla_tavolozza(rgb(nome + '.png')[y0:y1, x0:x1], tav)
        h, w = q.shape[:2]
        F[y:y + h, W + 10:W + 10 + w] = q
        v = np.ones((h, w), bool)
        for a0, b0, a1, b1 in no:
            v[max(0, b0 - y0):b1 - y0, max(0, a0 - x0):a1 - x0] = False
        buono[y:y + h, W + 10:W + 10 + w] = v
        cl[y:y + h, W + 10:W + 10 + w] = erba_o_roccia(q)
        y += h + 3
    # il foglio per la parete chiara: le stesse rocce sulla rampa di quella parete
    m = buono & (cl == MURO) & ~verde(F)
    FC = schiarisci(F, m, M[chiari])
    clC = np.where(cl == MURO, CHIARO, cl)
    return M, buco, P, pezzi, F, buono, cl, FC, clC, tav


def pezza(nome):
    M, buco, P, _, F, buono, cl, FC, clC, _ = prepara()
    Z = PEZZE[nome]
    x0, y0, x1, y1 = Z['box']
    guida = np.zeros((H, W), int)
    for k, p in Z['guida']:
        guida[poligono(p) if p else slice(None)] = k
    chiaro = any(k == CHIARO for k, _ in Z['guida'])
    monte = any(k == MONTE for k, _ in Z['guida'])
    if chiaro:
        F, cl = FC, clC
    elif not monte:
        buono = buono & (cl != MONTE)
    lato = ndimage.label(buco)[0]
    mio = np.zeros((H, W), bool); mio[y0:y1, x0:x1] = True
    b = buco & mio
    for a0, b0, a1, b1 in Z.get('meno', []):
        b[b0:b1, a0:a1] = False
    # la finestra della mappa, con un margine di disegno vero attorno
    m = 40
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    s = (slice(Y0, Y1), slice(X0, X1))
    noto = ~buco[s]
    clM = np.where(noto, 0, guida[s])
    FL = ra.lab(F)
    rng = np.random.default_rng(sum(map(ord, nome)))
    grande = b.sum() > 8000
    sp = set()
    vicino = 30
    # (gli spostamenti sono rispetto alla finestra)
    for mezzo, quanti in ((20, 44), (12, 30)) if grande else ((10, 40), (6, 30)):
        L = ra.lab(M)[s]
        sp |= set(ra.candidati(L, clM, noto, b[s], FL, buono, cl, quanti, mezzo, rng, vicino, solo=True))
    sp = sorted(q for q in sp if abs(q[0] - X0) + abs(q[1] - Y0) > vicino)
    posati = [(poligono(p)[s], (dx + X0, dy + Y0)) for p, (dx, dy) in Z.get('posati', [])]
    et, sp2, zona = ra.cuci(M[s], b[s], np.where(b[s], guida[s], 0), FL, buono, cl, sp, giri=3, posati=posati,
                            pura=ERBA, intoccabile=buco[s] & ~b[s], dice=nome)
    R, cuc = ra.copia(M[s], et, sp2, zona, F)
    print(nome, 'pixel', int(b.sum()), 'spostamenti', len(sp), flush=True)
    return nome, s, R, zona, cuc


def tutto(anteprime=None, solo=None):
    from multiprocessing import Pool
    M, buco, P, pezzi, F, buono, cl, FC, clC, tav = prepara()
    if anteprime:
        os.makedirs(anteprime, exist_ok=True)
        v = M.copy(); v[buco] = (255, 0, 255)
        Image.fromarray(v).save(os.path.join(anteprime, 'buchi.png'))
        v = F.copy(); v[~buono] = (255, 0, 255)
        Image.fromarray(v).save(os.path.join(anteprime, 'foglio.png'))
        v = FC.copy(); v[~buono] = (255, 0, 255)
        Image.fromarray(v[:, W:]).save(os.path.join(anteprime, 'foglio_chiaro.png'))
    nomi = solo or list(PEZZE)
    out = M.copy()
    cuciture = np.zeros((H, W), bool)
    with Pool(4) as pool:
        fatte = list(pool.imap_unordered(pezza, nomi, chunksize=1))
    for nome in PEZZE:
        f = os.path.join(anteprime, 'pezza_%s.npz' % nome) if anteprime else None
        q = next((t for t in fatte if t[0] == nome), None)
        if q is None:
            z = np.load(f)
            q = (nome, (slice(*z['s'][0]), slice(*z['s'][1])), z['R'], z['zona'], z['cuc'])
        _, s, R, zona, cuc = q
        if f:
            np.savez(f, s=[(t.start, t.stop) for t in s], R=R, zona=zona, cuc=cuc)
        out[s][zona] = R[zona]
        cuciture[s] |= cuc & zona
    # le briciole nere del cespuglietto tolto ai piedi del muro (fra due pezze): il colore piu' comune attorno
    x0, y0, x1, y1 = 186, 98, 208, 114
    lum = out.astype(int).sum(-1)
    for y, x in np.argwhere(lum[y0:y1, x0:x1] < 90) + (y0, x0):
        q = out[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3)
        q = q[q.astype(int).sum(-1) >= 90]
        if len(q):
            c, n = np.unique(q, axis=0, return_counts=True)
            out[y, x] = c[np.argmax(n)]
    if anteprime:
        Image.fromarray(out).save(os.path.join(anteprime, 'mappa.png'))
        v = out.copy(); v[cuciture] = (255, 0, 0)
        Image.fromarray(v).save(os.path.join(anteprime, 'cuciture.png'))
    return out, buco, P, pezzi


def finisci(M, buco, P, pezzi, anteprime=None):
    """gli arbusti al loro posto con l'ombra ai piedi, dove si cammina, il prato che si muove; scrive i file"""
    import ruscello_radenna as rr
    import pasto_goblin as pg
    from pozze import RAMPA
    prima = [p for p in P]
    dopo = []
    for f, x, y, px, py in P:
        if 'albero' in f:
            continue
        x, y = SPOSTA.get((x, y), (x, y))
        dopo.append([f, x, y, px, py])
    dopo.sort(key=lambda p: p[2])
    yy, xx = np.mgrid[:H, :W]
    largo = {f: Image.open(os.path.join(ART, f)).size[0] for f, *_ in dopo}
    giu = np.zeros((H, W), int)
    for f, x, y, _, _ in dopo:
        rx = max(5.0, 0.32 * largo[f]); ry = max(2.5, rx * 0.32)
        e = ((xx - x - 3) / rx) ** 2 + ((yy - y + 1) / ry) ** 2
        giu = np.maximum(giu, np.where(e < 0.55, 2, np.where(e <= 1, 1, 0)))
    out = np.clip(np.rint(pg.scendi(M.astype(float), giu)), 0, 255).astype(np.uint8)
    # dove si cammina: com'era, piu' l'erba che le piante tolte o spostate liberano, meno i piedi degli arbusti
    ok = np.asarray(Image.open(di_base('valle_passi.png')).convert('RGBA'))[..., 3] > 127
    era = ok.copy()
    erba = cv2.medianBlur(verde(out).astype(np.uint8), 5) > 0
    libera = buco & erba & (yy > 300)
    for (x, y) in SPOSTA:
        libera |= buco & erba & (np.abs(xx - x) < 50) & (np.abs(yy - y) < 40)
    libera &= ~poligono([(0, 0), (W, 0), (W, 232), (0, 232)]) | (np.abs(xx - 400) < 50)
    ok |= libera
    ok |= ~ok & ndimage.binary_closing(ok, np.ones((3, 3)), iterations=2) & erba & buco
    for f, x, y, _, _ in dopo:
        rx, ry = rr.impronta(os.path.basename(f), largo[f], 0)
        ok &= ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 > 1
    ok[:, :22] = ok[:, -22:] = False
    lab, n = ndimage.label(ok)
    ok = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    prato = np.asarray(Image.open(di_base('valle_prato.png')).convert('RGBA'))[..., 3] > 127
    toni = np.zeros((H, W), bool)
    for c in np.asarray(RAMPA).astype(int):
        toni |= (out.astype(int) == c).all(-1)
    prato = np.where(buco | (out != rgb('valle.png')).any(-1), toni, prato)
    for f, x, y, px, py in dopo:
        prato &= ~sagoma(f, x, y, px, py)

    def bianco(m, nome):
        a = np.zeros((H, W, 4), np.uint8); a[m] = 255
        Image.fromarray(a).save(os.path.join(ART, nome))
    Image.fromarray(out).save(os.path.join(ART, 'valle.png'))
    bianco(ok, 'valle_passi.png')
    bianco(prato, 'valle_prato.png')
    pezzi['_nota'] = ("Scritto da strumenti/livelli/valle_prateria.py: non toccare a mano. Ogni pezzo e' [file (da "
                      "art/livelli/), x, y del piede nel mondo, x, y del piede nel disegno]. Gli arbusti (piante138); "
                      "gli alberi non ci sono piu'.")
    pezzi['pezzi'] = dopo
    with open(os.path.join(ART, 'valle_pezzi.json'), 'w') as f:
        json.dump(pezzi, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('pezzi', len(prima), '->', len(dopo), 'passi', int(era.sum()), '->', int(ok.sum()), 'colori',
          len(np.unique(out.reshape(-1, 3), axis=0)))
    if anteprime:
        s = Image.fromarray(out).convert('RGBA')
        for f, x, y, px, py in dopo:
            s.alpha_composite(Image.open(os.path.join(ART, f)).convert('RGBA'), (max(0, x - px), max(0, y - py)))
        s.convert('RGB').save(os.path.join(anteprime, 'scena.png'))
        v = np.asarray(s.convert('RGB')).copy()
        v[~ok] = (v[~ok] * 0.5 + np.array([200, 0, 0]) * 0.5).astype(np.uint8)
        v[ok & ~era] = (v[ok & ~era] * 0.5 + np.array([0, 120, 255]) * 0.5).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(anteprime, 'passi.png'))


if __name__ == '__main__':
    ant = sys.argv[1] if len(sys.argv) > 1 else None
    finisci(*tutto(ant, sys.argv[2:] or None), ant)
