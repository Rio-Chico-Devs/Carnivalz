#!/usr/bin/env python3
"""I pezzi della sala da pranzo della grande casa (dicembre 2026; Bru: "oltre la porta ci dovrebbe essere una stanza con un
lungo e grosso tavolo da pranzo, una sala proprio dove si pranza e andando avanti si accede alle cucine").

    /usr/bin/python3 -I strumenti/livelli/casa_pranzo.py [cartella_prove]

Niente e' dipinto a codice: ogni pixel e' copiato dai disegni di Bru gia' nel gioco (la cucina, casa_porta, i fogli
53-55) e rimontato:
- tavolata: le assi, il bordo, le gambe e la traversa del tavolo rotto della cucina, allungate cucendo pezzi di asse
  dove combaciano (come rattoppo.py); sopra la guida viola coi bordi d'oro della passatoia, i candelabri, i piatti, le
  tazze e la zuppiera della cucina;
- sedia_fondo_1/2/3 e sedia_spalle_1/2: le sedie viola della tavola del foglio 55, staccate (e specchiate);
- vetrina_piatti, vetrina_piatti_2: le due credenze alte della cucina; credenza (e credenza_specchio): quella di
  casa_porta, coi legni della cucina, un candelabro sopra;
- carta_damasco (la tessera) e carta_damasco_muro (tutta la parete della sala: gli angoli con le ragnatele e gli strappi
  come nella cucina, in mezzo il disegno che si ripete ogni 80 px);
- lampadario_catena: il lampadario con la catena fino al soffitto.
Tutto in pezzi/casa/interni/ e nel suo elementi.json (casa_interni.ALTRI). Poi casa_stanze.py e notte.py --zona
casa_sala_pranzo. Da rifare se cambia la mappa della cucina o quella di casa_porta."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..', 'protagonisti'))
import casa_interni as ci         # noqa: E402
import specchia_luce as spl       # noqa: E402

ART, CART = ci.ART, ci.CART
LUM = np.array([0.3, 0.59, 0.11])
LARGA, ASSI, CIMA = 640, 11, 16    # la tavolata: lunghezza, quante assi in profondita', spazio sopra per i candelabri
SALA_W = 1030                     # la larghezza della sala: cosi' il damasco dei due angoli combacia
ALTA_CARTA = 147                  # le righe di carta fra i due listelli (casa_stanze.parete)


def mappa(zona):
    return np.asarray(Image.open(os.path.join(ART, zona + '.png')).convert('RGB'))


def pezzo(nome):
    return np.asarray(Image.open(os.path.join(ART, CART, nome + '.png')).convert('RGBA'))


def dentro(forma, h, w, x0=0, y0=0):
    m = np.zeros((h * 4, w * 4), np.uint8)
    cv2.fillPoly(m, [np.round((np.array(forma, float) - (x0, y0)) * 4 - 0.5).astype(np.int32)], 1)
    return m.reshape(h, 4, w, 4).mean((1, 3)) >= 0.5


def ritaglia(img, forma):
    """quello che sta dentro il contorno (coordinate dell'immagine), RGBA"""
    f = np.array(forma)
    x0, y0 = f[:, 0].min(), f[:, 1].min()
    x1, y1 = min(img.shape[1], f[:, 0].max()), min(img.shape[0], f[:, 1].max())
    q = img[y0:y1, x0:x1]
    m = dentro(forma, y1 - y0, x1 - x0, x0, y0)
    if q.shape[2] == 4:
        m &= q[..., 3] > 0
    t = np.dstack([q[..., :3], np.where(m, 255, 0).astype(np.uint8)])
    t[~m] = 0
    ys, xs = np.nonzero(m)
    return t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def metti(T, t, x, y):
    """t (RGBA) sopra T (RGBA) con l'angolo in x, y"""
    h, w = t.shape[:2]
    m = t[..., 3] > 0
    T[y:y + h, x:x + w][m] = t[m]


# ---------------------------------------------------------------------------------------------- la tavolata
# le righe delle quattro assi del tavolo rotto nella mappa della cucina (6 di legno e la riga scura sotto) e i tratti sani
RIGHE_ASSI = [312, 319, 326, 333]
SANI = [(0, 179, 212), (0, 233, 253), (1, 164, 204), (1, 240, 255), (2, 157, 200), (3, 129, 175), (3, 184, 209)]


def cuci(strisce, lungo, rng, inizio=None, fine=None, sopra=4):
    """una striscia lunga 'lungo' fatta di tratti delle strisce date, ognuno attaccato dove combacia meglio"""
    pool = [s for t in strisce for s in (t, t[:, ::-1])]
    out = inizio if inizio is not None else pool[rng.integers(len(pool))]
    out = out.astype(int)
    while out.shape[1] < lungo:
        coda = out[:, -sopra:]
        casi = []
        for i, s in enumerate(pool):
            for o in range(0, s.shape[1] - sopra - 8):
                casi.append((np.abs(s[:, o:o + sopra].astype(int) - coda).sum(), i, o))
        casi.sort()
        _, i, o = casi[int(rng.integers(min(14, len(casi))))]
        q = pool[i][:, o:o + int(rng.integers(14, 34))].astype(int)
        # la cucitura: per ogni riga dove i due tratti si somigliano di piu'
        d = np.abs(q[:, :sopra] - coda).sum(-1)
        for r in range(out.shape[0]):
            k = int(np.argmin(d[r]))
            out[r, out.shape[1] - sopra + k:] = q[r, k:sopra]
        out = np.concatenate([out, q[:, sopra:]], 1)
    out = out[:, :lungo]
    if fine is not None:                          # l'ultimo tratto e' il capo destro
        n = fine.shape[1]
        d = np.abs(out[:, lungo - n:lungo - n + sopra] - fine[:, :sopra]).sum(-1)
        for r in range(out.shape[0]):
            k = int(np.argmin(d[r]))
            out[r, lungo - n + k:] = fine[r, k:]
    return out.astype(np.uint8)


def tavolata(rng):
    K = mappa('casa_cucina')
    tratti = [K[RIGHE_ASSI[p]:RIGHE_ASSI[p] + 7, a:b] for p, a, b in SANI]
    alto = 1 + 7 * ASSI                           # la riga scura del bordo in fondo, poi le assi
    fronte = 5 + 6 + 20                           # il bordo, la fascia, le gambe
    H, W = CIMA + alto + fronte, LARGA
    T = np.zeros((H, W, 4), np.uint8)
    # i capi: dal bordo del disegno, 16 px; il fianco pende un po' verso il centro (la vista dall'alto)
    capo = 16
    sx = {0: 131, 1: 131, 2: 129, 3: 128}; dx = {0: 255, 1: 256, 2: 257, 3: 257}
    ordine = [0] + [int(v) for v in rng.integers(0, 3, ASSI - 2) + 1] + [3]
    for k, p in enumerate(ordine):
        y = RIGHE_ASSI[p]
        a = K[y:y + 7, sx[p]:sx[p] + capo]; b = K[y:y + 7, dx[p] - capo:dx[p]]
        pende = int(round((ASSI - 1 - k) * 7 * 0.12))
        q = cuci(tratti, W - 2 * pende, rng, a, b)
        Y = CIMA + 1 + 7 * k
        T[Y:Y + 7, pende:W - pende, :3] = q; T[Y:Y + 7, pende:W - pende, 3] = 255
    scuro = K[341, 150]
    p0 = int(round((ASSI - 1) * 7 * 0.12))
    T[CIMA, p0:W - p0] = np.append(K[311, 200], 255)
    # il bordo davanti (righe 340-344) e la fascia (la traversa del disegno, righe 349-354)
    y = CIMA + alto
    bordo = cuci([K[340:345, 140:189], K[340:345, 199:206]], W, rng)
    T[y:y + 5, :, :3] = bordo; T[y:y + 5, :, 3] = 255
    trave = cuci([K[349:355, 201:244]], W - 6, rng)
    T[y + 5:y + 11, 3:W - 3, :3] = trave; T[y + 5:y + 11, 3:W - 3, 3] = 255
    # le gambe: quella del disegno, piu' grossa (le colonne di mezzo doppie), e la traversa bassa fra l'una e l'altra
    colonne = [131, 131, 132, 132, 132, 133, 133, 134, 134, 135, 135, 136, 136]
    gamba = K[348:368, :][:, colonne]
    posti = [4, W // 3 - 6, 2 * W // 3 - 7, W - 17]
    bassa = cuci([K[349:355, 201:244]], W, rng)
    T[y + 11 + 6:y + 11 + 12, 6:W - 6, :3] = bassa[:, 6:W - 6]; T[y + 11 + 6:y + 11 + 12, 6:W - 6, 3] = 255
    for x in posti:
        n = gamba.shape[1]
        T[y + 11:y + 31, x:x + n, :3] = gamba; T[y + 11:y + 31, x:x + n, 3] = 255
        T[y + 11, x:x + n, :3] = scuro
    apparecchia(T, K, rng)
    return T


# quello che sta sul tavolo di traverso e nelle credenze della cucina (contorni nella mappa)
PIATTO = [(271, 366), (274, 364), (279, 363), (284, 364), (287, 367), (288, 370), (285, 374), (279, 376), (273, 374), (270, 370)]
PIATTINO = [(322, 353), (325, 351), (332, 351), (335, 354), (335, 358), (332, 361), (325, 361), (322, 358)]
COCCIO = [(298, 351), (301, 350), (304, 351), (305, 354), (308, 356), (309, 354), (312, 355), (312, 359), (309, 363),
          (306, 362), (302, 361), (299, 359), (297, 355)]
CARAFFA = [(322, 336), (325, 334), (339, 334), (341, 338), (341, 343), (338, 347), (333, 348), (326, 347), (323, 343)]
ZUPPIERA = [(692, 309), (697, 306), (702, 304), (703, 300), (707, 300), (708, 304), (713, 306), (718, 309), (718, 314),
            (715, 319), (712, 324), (707, 326), (702, 326), (697, 323), (694, 318), (692, 314)]
ZUPPIERA_2 = [(619, 304), (624, 300), (629, 296), (633, 296), (636, 300), (642, 304), (642, 310), (639, 315), (636, 320),
              (625, 320), (622, 315), (619, 310)]
RAME = [(651, 307), (654, 303), (665, 303), (669, 307), (668, 316), (665, 322), (655, 322), (652, 316)]
POSTI = 8
TAZZA = [(86, 192), (94, 192), (94, 201), (92, 203), (88, 203), (86, 201)]
TAZZINA = [(97, 193), (103, 193), (103, 201), (101, 203), (99, 203), (97, 201)]


# le fiammelle gialle del candelabro del foglio 55 (x0, y0, x1, y1): via, ci pensa la pagina con quelle blu
# (fiamme_spettro.py, che da qui sa dove finisce la cera)
FIAMMELLE = [(9, 0, 14, 6), (1, 6, 5, 12), (18, 8, 23, 13)]


def senza_fiamma(t):
    t = t.copy()
    for x0, y0, x1, y1 in FIAMMELLE:
        t[y0:y1, x0:x1] = 0
    return t


def guida():
    """la guida viola coi due bordi d'oro, dalla passatoia (righe 4-15 il bordo, sotto il viola)"""
    p = pezzo('passatoia_orizzontale')[..., :3]
    seg = p[4:16, 68:186]
    b = np.concatenate([seg if i % 2 == 0 else seg[:, ::-1] for i in range(LARGA // seg.shape[1] + 1)], 1)[:, :LARGA]
    viola = p[28:38, 100:116].reshape(-1, 3)
    u, n = np.unique(viola, axis=0, return_counts=True)
    mezzo = np.empty((10, LARGA, 3), np.uint8); mezzo[:] = u[np.argmax(n)]
    return np.concatenate([b, mezzo, b[::-1]], 0)


def apparecchia(T, K, rng):
    y0 = CIMA + 1
    g = guida(); h = g.shape[0]
    gy = y0 + (7 * ASSI - h) // 2
    m = T[gy:gy + h, :, 3] > 0
    T[gy:gy + h, :, :3][m] = g[m]
    m = T[gy + h, :, 3] > 0                       # la guida poggia: una riga d'ombra sotto
    T[gy + h, :, :3][m] = K[339, 150]
    cose = {'piatto': ritaglia(K, PIATTO), 'piattino': ritaglia(K, PIATTINO), 'coccio': ritaglia(K, COCCIO),
            'caraffa': ritaglia(K, CARAFFA), 'zuppiera': ritaglia(K, ZUPPIERA), 'zuppiera_2': ritaglia(K, ZUPPIERA_2),
            'rame': ritaglia(K, RAME), 'tazza': ritaglia(K, TAZZA), 'tazzina': ritaglia(K, TAZZINA),
            'candelabro': senza_fiamma(pezzo('candelabro'))}
    # otto posti per lato (POSTI): nome, posto, di quanto e' spostato, riga del piede dalla prima asse, specchiato
    n = 7 * ASSI
    dietro = [('piatto', 0, 0, 14, 0), ('tazza', 0, 19, 11, 0), ('piattino', 1, 1, 13, 1), ('tazzina', 1, 16, 10, 0),
              ('piatto', 2, 0, 14, 1), ('coccio', 3, 0, 14, 1), ('tazza', 3, -18, 11, 1), ('piatto', 4, 1, 14, 0),
              ('tazzina', 4, 18, 11, 1), ('piattino', 5, 0, 13, 0), ('piatto', 6, 0, 14, 1), ('tazza', 6, 19, 11, 1),
              ('piattino', 7, -1, 13, 1)]
    mezzo = [('zuppiera_2', 0.5, 0, 44, 0), ('candelabro', 1.5, 0, 43, 0), ('zuppiera', 2.5, 0, 45, 0),
             ('candelabro', 3.5, 0, 43, 0), ('caraffa', 4.5, 0, 43, 0), ('candelabro', 5.5, 0, 43, 1),
             ('rame', 6.5, 0, 44, 0)]
    davanti = [('piattino', 0, 0, n - 3, 1), ('piatto', 1, 0, n - 2, 0), ('tazza', 1, 19, n - 6, 0),
               ('piatto', 2, 1, n - 2, 1), ('tazzina', 2, -17, n - 7, 0), ('piattino', 3, 0, n - 3, 0),
               ('piatto', 4, 0, n - 2, 0), ('tazza', 4, 19, n - 6, 1), ('coccio', 5, 0, n - 2, 0),
               ('piatto', 6, -1, n - 2, 1), ('tazzina', 6, 18, n - 7, 1), ('piattino', 7, 0, n - 3, 1)]
    for nome, posto, dx, y, sp in dietro + mezzo + davanti:
        t = cose[nome]
        if sp: t = t[:, ::-1]
        metti(T, t, int(LARGA * (posto + 0.5) / POSTI) + dx - t.shape[1] // 2, y0 + y - t.shape[0])


# ---------------------------------------------------------------------------------------------- le sedie, i mobili
SEDIE_FONDO = {'sedia_fondo_1': [(28, 10), (32, 8), (35, 7), (43, 5), (43, 13), (45, 15), (45, 22), (41, 26), (31, 31), (30, 14), (28, 14)],
               'sedia_fondo_2': [(2, 21), (8, 19), (14, 17), (18, 17), (19, 26), (20, 33), (13, 37), (6, 41), (5, 28), (2, 25)],
               'sedia_fondo_3': [(94, 14), (95, 2), (97, 0), (104, 0), (107, 3), (110, 3), (110, 7), (108, 15), (108, 23), (103, 21), (93, 17)]}
SEDIE_SPALLE = {'sedia_spalle_1': [(58, 65), (66, 60), (71, 57), (71, 50), (76, 49), (82, 47), (84, 45), (87, 45), (87, 60),
                                   (85, 83), (80, 83), (79, 74), (75, 76), (75, 87), (70, 87), (69, 77), (63, 74), (63, 83),
                                   (58, 83)],
                'sedia_spalle_2': [(90, 53), (97, 50), (103, 49), (104, 38), (110, 36), (113, 33), (117, 33), (117, 45),
                                   (116, 70), (111, 70), (110, 62), (107, 62), (107, 75), (102, 75), (101, 67), (95, 67),
                                   (94, 71), (90, 71)]}
VETRINA = [(48, 153), (115, 153), (115, 259), (107, 259), (106, 257), (56, 257), (55, 259), (48, 259)]
VETRINA_2 = [(799, 144), (860, 144), (860, 260), (799, 260)]
CREDENZA = [(664, 203), (725, 203), (725, 217), (724, 217), (724, 260), (718, 260), (717, 257), (671, 257), (670, 260),
            (665, 260), (665, 217), (664, 217)]


def legno_della_cucina(t, campione):
    """i toni di t portati sui legni del campione (un RGBA), per luce"""
    c = campione[campione[..., 3] > 0][:, :3].astype(int)
    c = c[(c[:, 0] - c[:, 2] >= 12) & (c[:, 0] >= 1.5 * c[:, 2])]          # i legni, non i piatti
    u, n = np.unique(c, axis=0, return_counts=True)
    u = u[n >= 12]
    u = u[np.argsort(u @ LUM)]
    m = t[..., 3] > 0
    L = t[..., :3] @ LUM
    a, b = np.percentile(L[m], 1), np.percentile(L[m], 97)
    lu = u @ LUM
    v = lu.min() + np.clip((L - a) / (b - a), 0, 1) * (lu.max() - lu.min())
    out = t.copy()
    out[m, :3] = u[np.abs(v[m][:, None] - lu[None]).argmin(1)]
    return out


def apparecchiata(t, K):
    """sulla credenza un candelabro e due stoviglie"""
    h, w = t.shape[:2]
    T = np.zeros((h + 32, w, 4), np.uint8)
    T[32:] = t
    for q, x in ((ritaglia(K, ZUPPIERA_2), 15), (senza_fiamma(pezzo('candelabro')), 46)):
        metti(T, q, x - q.shape[1] // 2, 32 + 9 - q.shape[0])
    ys = np.nonzero(T[..., 3].any(1))[0]
    return T[ys.min():]


VERSO_VIOLA = np.array([1.16, 1.16, 1.34])       # il viola della cucina verso quello della casa (passatoia, tende)


def viola_casa(rgb):
    """la passatoia della cucina nel viola della casa (solo i suoi rossi e viola, non le piastrelle)"""
    a = rgb.astype(int)
    m = (a[..., 0] - a[..., 1] >= 18) & (a[..., 2] * 1.05 >= a[..., 1])
    out = rgb.copy()
    out[m] = np.clip(np.round(a[m] * VERSO_VIOLA), 0, 255)
    return out


def passatoia(K):
    """quella che nel disegno della cucina entra dall'apertura in basso (74 px, con le piastrelle ai lati): qui le righe
    dalla soglia (l'ultima) fino al suo capo strappato (la prima)"""
    q = viola_casa(K[480:600, 412:486])
    return np.dstack([q, np.full(q.shape[:2], 255, np.uint8)])


# ---------------------------------------------------------------------------------------------- la parete
def carta():
    """(la tessera 80x59, tutta la parete della sala)"""
    K = mappa('casa_cucina')
    A = K[20:20 + 125, 93:173]                    # tre passi del damasco, dal listello in giu'
    B = A[:, ::-1]                                # lo specchio attorno al suo asse: stessa fase
    def righe(t):                                 # sotto la riga 125 si torna su di due passi (59 righe)
        return np.concatenate([t, t[125 - 59:125 - 59 + ALTA_CARTA - 125]], 0)
    M = np.empty((ALTA_CARTA, SALA_W, 3), np.uint8)
    da = 34                                       # la colonna x della cucina sta in x + 34
    fila = 'ABBABAABABBA'
    for x in range(SALA_W):
        s = x - da - 93
        t = righe(A) if fila[(s // 80) % len(fila)] == 'A' else righe(B)
        M[:, x] = t[:, s % 80]
    M[:125, 54:127] = K[20:145, 20:93]            # l'angolo sinistro con la ragnatela e lo strappo
    dst = 96                                      # il destro: la colonna x sta in x + 96
    M[:105, 690 + dst:879 + dst] = K[20:125, 690:879]
    return K[62:62 + 59, 93:173], M


def scambiata(c):
    """la seconda credenza: lo stesso mobile, la zuppiera e il candelabro scambiati di posto (non un ribaltamento: la luce resta
    da sinistra)"""
    o = c.copy(); W = c.shape[1]; o[:33] = c[:33, ::-1]
    for x0, x1, y1 in ((3, 29, 33), (34, 59, 33)):
        o[:y1, W - x1:W - x0] = c[:y1, x0:x1]
    return o


def lampadario():
    """la catena ripetuta fino a 150 px sopra il lampadario"""
    t = pezzo('lampadario')
    anello = t[1:9]
    su = np.concatenate([anello] * 20, 0)
    return np.concatenate([su, t[1:]], 0)


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    rng = np.random.default_rng(7)
    K, P = mappa('casa_cucina'), mappa('casa_porta')
    tav = pezzo('tavola')
    fatti = {'tavolata': tavolata(rng)}
    for nome, f in {**SEDIE_FONDO, **SEDIE_SPALLE}.items():
        fatti[nome] = ritaglia(tav, f)
        # specchiate, ma con la luce ancora da sinistra (v239)
        fatti[nome + '_specchio'] = spl.soli(spl.mobile(fatti[nome])) if nome in SEDIE_SPALLE else fatti[nome][:, ::-1]
    fatti['vetrina_piatti'] = ritaglia(K, VETRINA)
    fatti['vetrina_piatti_2'] = ritaglia(K, VETRINA_2)
    fatti['credenza'] = apparecchiata(legno_della_cucina(ritaglia(P, CREDENZA), fatti['vetrina_piatti']), K)
    fatti['credenza_specchio'] = scambiata(fatti['credenza'])
    fatti['passatoia_cucina'] = passatoia(K)
    fatti['lampadario_catena'] = lampadario()
    cella, muro = carta()
    fatti['carta_damasco'], fatti['carta_damasco_muro'] = cella, muro
    pe = os.path.join(ART, CART, 'elementi.json')
    elenco = json.load(open(pe))['elementi']
    for nome, t in fatti.items():
        f = CART + nome + '.png'
        Image.fromarray(np.ascontiguousarray(t)).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1],
                        'tipo': 'parete' if nome.startswith('carta') else 'tappeto' if nome.startswith('passatoia')
                        else 'in_piedi'}
        if nome.startswith('sedia_fondo'):        # le gambe sono dietro il tavolo: il piede sta piu' in basso
            elenco[nome]['giu'] = 50 - h
        print(' ', nome, w, 'x', h)
    ci.scrivi_elenco(elenco)
    if prove:
        os.makedirs(prove, exist_ok=True)
        o = Image.new('RGBA', (1160, 900), (70, 74, 84, 255)); x = y = r = 0
        for nome, t in fatti.items():
            im = Image.fromarray(np.ascontiguousarray(t)).convert('RGBA'); im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
            if im.width > 1160: continue
            if x + im.width > 1160: x = 0; y += r + 6; r = 0
            o.alpha_composite(im, (x, y)); x += im.width + 8; r = max(r, im.height)
        o.convert('RGB').save(os.path.join(prove, 'pezzi_pranzo.png'))


if __name__ == '__main__':
    main()
