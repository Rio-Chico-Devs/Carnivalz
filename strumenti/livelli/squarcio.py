"""Lo Squarcio Industriale (data/vuoti/squarcio_industriale.json). Dicembre 2026, Bru: "Cominciamo a creare anche il
complesso industriale e il livello finale". Le 14 stanze della mappa del gioco (mappa_dungeon.stanze) coi suoi
collegamenti (mappa_dungeon.connessioni), come la griglia di docs/mappe.md: dal varco in basso su per i corridoi
stretti e la sala vetrata al corridoio dei tubi (a sinistra i corridoi infiniti e la stanza degli schermi, a destra il
deposito), su la sala delle valvole e la sala informatica col vecchio centro di controllo, poi il nastro trasportatore,
il cuore del complesso, fuori la grande discarica e il Padiglione col portello sigillato.
"E' un impianto: scatole e tubi" (docs/mappa.md): dentro, lamiera striata, griglie, cemento con l'olio, pareti di
lamiera coi tubi arrugginiti, a toni piatti; al buio, la luce rossa d'emergenza ("Un tetro colore rosso pervade la
stanza") e qualche luce bianca che va e viene; i corridoi stretti sono stretti, i corridoi infiniti lunghi, il nastro
lungo e stretto, il cuore e la sala informatica alti (la parete piu' alta). Fuori la discarica: terra rossa di ruggine
sotto il sole rosso, a cumuli. Le macchine, i mobili e il resto sono segnaposto numerati (casa_stanze.blocco): 117-148,
la lista in squarcio_segnaposto.json. La pianta in pixel e' nostra (Bru non l'ha data).
Scrive per ogni stanza la mappa, _passi, _prato, _fiori.json, _pezzi.json, _luce (dentro), il .json; le uscite in
squarcio_collegamenti.json (costruisci.py le aggiunge). vuoto_ardente.py usa lo stesso costruttore (`costruisci`).

  /usr/bin/python3 -I strumenti/livelli/squarcio.py [cartella_anteprime]       (20 s)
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
import meridia as md                             # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
NOTA = 'Scritto da strumenti/livelli/squarcio.py: non toccare a mano.'

SEGNAPOSTO = {
    117: ('Lo squarcio', 'il varco: lo squarcio che si richiude con un sospiro di vapore', 64, 96, 'in_piedi'),
    118: ('Robo-pattuglia', 'il robot di pattuglia della sala vetrata (il nemico)', 56, 72, 'in_piedi'),
    119: ('Armadietto', 'armadietto arrugginito', 40, 84, 'in_piedi'),
    120: ('Vetrata', 'la vetrata della sala: grandi vetri sporchi con la luce rossa dietro', 320, 110, 'muro'),
    121: ('Luce rossa', "la luce rossa d'emergenza sulla parete", 24, 16, 'muro'),
    122: ('Schermi', 'gli schermi che ti riprendono da ogni angolazione', 300, 120, 'muro'),
    123: ('Computer', 'il computer coi file aperti', 72, 64, 'in_piedi'),
    124: ('Scaffale piegato', 'scaffale piegato dal caldo', 120, 100, 'in_piedi'),
    125: ('Cassa sventrata', 'cassa sventrata', 56, 44, 'in_piedi'),
    126: ('Valvola', 'ruota di valvola grande come un carro', 96, 96, 'in_piedi'),
    127: ('Perdita', 'perdita: una pozza d\'acqua e olio per terra', 64, 24, 'terra'),
    128: ('Circuiti', 'circuiti alle pareti', 260, 130, 'muro'),
    129: ('Porta di ferro', 'porta di ferro nella parete (si apre)', 64, 96, 'muro'),
    130: ('Monitor spenti', 'monitor spenti', 300, 100, 'muro'),
    131: ('Poltrona', "l'unica poltrona", 44, 52, 'in_piedi'),
    132: ('Scrivania', 'la scrivania coi tre diari', 120, 60, 'in_piedi'),
    133: ('Quadro elettrico', 'quadro elettrico con le leve', 72, 96, 'muro'),
    134: ('Tanica', 'tanica di benzina sotto il rullo', 24, 28, 'in_piedi'),
    135: ('Turbina', 'la turbina ferma, i nomi incisi sulle pale', 260, 240, 'in_piedi'),
    136: ('Insegna', "l'insegna sbiadita del complesso", 300, 70, 'muro'),
    137: ('Macchinario', 'macchinario distrutto', 96, 80, 'in_piedi'),
    138: ('Lamiere', 'montagna di lamiere', 220, 150, 'in_piedi'),
    139: ('Container', 'container ribaltato', 180, 90, 'in_piedi'),
    140: ('Rottami', 'rottami sparsi', 80, 40, 'in_piedi'),
    141: ('Il Padiglione', 'il Padiglione: la struttura tonda enorme con la cupola (la facciata)', 760, 300, 'muro'),
    142: ('Portello', "l'unico portello, sigillato", 80, 100, 'muro'),
    143: ('Scala di ferro', 'scala di ferro che sale (per terra)', 64, 110, 'terra'),
    144: ('Cassetta', 'la cassetta chiusa', 36, 28, 'in_piedi'),
    145: ('Armadio server', 'armadio dei server, coi led spenti', 56, 110, 'in_piedi'),
    146: ('Bottiglia', 'la bottiglia artigianale (molotov)', 16, 24, 'in_piedi'),
    147: ('Sole rosso', 'il cielo rosso sopra la discarica, i rottami fino all\'orizzonte', 1280, 150, 'muro'),
    148: ('Mattonella', 'la mattonella smossa (per terra)', 32, 24, 'terra'),
}
cs.SEGNAPOSTO.update(SEGNAPOSTO)

# i colori (toni piatti, 2-4 per materiale, luce da in alto a sinistra)
C = {
    'lamiera': (84, 86, 92), 'lamiera_luce': (106, 108, 114), 'lamiera_ombra': (66, 68, 74), 'lamiera_giunto': (50, 52, 58),
    'griglia_fondo': (28, 30, 34), 'griglia': (78, 80, 86), 'griglia_luce': (100, 102, 108),
    'cemento': (98, 96, 94), 'giunto': (80, 78, 76), 'olio': (72, 70, 70), 'olio2': (60, 58, 60),
    'giallo': (186, 152, 52), 'nero': (38, 36, 34),
    'muro': (64, 66, 74), 'muro_luce': (88, 92, 102), 'muro_giunto': (44, 46, 52), 'rivetto': (106, 110, 120),
    'muro_cima': (34, 36, 42), 'zoccolo': (50, 52, 58),
    'tubo': [(58, 50, 48), (88, 76, 70), (122, 104, 92)], 'flangia': (44, 40, 38),
    'bordo': (24, 24, 28), 'bordo_filo': (58, 60, 66), 'buio': (14, 14, 18),
    'nastro': (32, 32, 36), 'segmento': (46, 46, 52), 'rullo': (96, 98, 106), 'rullo_ombra': (58, 60, 66),
    'terra': [(120, 74, 58), (106, 64, 52), (134, 86, 66)], 'crepa': (90, 54, 46),
}
ROSSA = [255, 36, 18]             # la luce d'emergenza: rossa, minacciosa (Bru: "luci rosse e minacciose")
FREDDA = [255, 118, 42]           # le altre luci: il bagliore arancio delle caldaie (Bru: "un colore come le caldaie del
#                                   film di nightmare"; erano bianche e fredde)


# ---------------------------------------------------------------- i materiali dello Squarcio
def lamiera(M, m, rng):
    """lamiera striata: i rilievi a diagonale, in celle di 8, e i giunti delle lastre ogni 64"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['lamiera']
    cx, cy, ix, iy = xx // 8, yy // 8, xx % 8, yy % 8
    su = ((cx + cy) % 2) == 0
    a = (ix + iy == 7) & (ix >= 2) & (ix <= 4)               # "/" il rilievo
    b = (ix - iy == 0) & (ix >= 2) & (ix <= 4)               # "\"
    M[m & su & a] = C['lamiera_luce']
    M[m & su & (ix + iy == 8) & (ix >= 3) & (ix <= 5)] = C['lamiera_ombra']
    M[m & ~su & b] = C['lamiera_luce']
    M[m & ~su & (ix - iy == 1) & (ix >= 3) & (ix <= 5)] = C['lamiera_ombra']
    M[m & ((xx % 64) == 0)] = C['lamiera_giunto']
    M[m & ((yy % 64) == 0)] = C['lamiera_giunto']
    M[m & ((xx % 64) == 1) & ((yy % 64) != 0)] = C['lamiera_luce']
    M[m & ((yy % 64) == 1) & ((xx % 64) != 0)] = C['lamiera_luce']


def griglia(M, m, rng):
    """griglia a terra: le barre e il buio sotto"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['griglia_fondo']
    barre = ((yy % 6) == 0) | ((xx % 6) == 0)
    M[m & barre] = C['griglia']
    M[m & ((yy % 6) == 0) & ((xx % 6) != 0) & ((xx % 6) < 3)] = C['griglia_luce']


def cemento(M, m, rng, olio=4):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m] = C['cemento']
    M[m & (((yy % 96) == 0) | ((xx % 96) == 0))] = C['giunto']
    for _ in range(olio):
        ys, xs = np.nonzero(m)
        if not len(ys):
            break
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rx, ry = rng.integers(14, 36), rng.integers(6, 14)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        M[(d <= 1) & m] = C['olio']
        M[(d <= 0.35) & m] = C['olio2']
    md.crepe(M, m, rng, int(m.sum() / 30000) + 1, C['giunto'])


def terra(M, m, rng):
    """la terra rossa della discarica: tre toni a chiazze tonde e larghe (un campo liscio a soglie), qualche crepa e
    qualche scaglia di lamiera"""
    H, W = m.shape
    g = np.random.default_rng(int(rng.integers(1 << 30))).random((H // 56 + 4, W // 56 + 4))
    q = ndimage.zoom(g, 56, order=3)[:H, :W]
    q = ndimage.gaussian_filter(q, 6)
    M[m] = C['terra'][0]
    M[m & (q < np.quantile(q, 0.3))] = C['terra'][1]
    M[m & (q > np.quantile(q, 0.75))] = C['terra'][2]
    md.crepe(M, m, rng, int(m.sum() / 20000) + 2, C['crepa'])
    ys, xs = np.nonzero(m)
    for _ in range(int(m.sum() / 9000)):                  # scaglie di lamiera: 3-5 pixel, luce in alto a sinistra
        i = rng.integers(len(ys)); y, x = ys[i], xs[i]
        if y < 2 or x < 2 or y >= H - 3 or x >= W - 4:
            continue
        M[y, x:x + 3] = (112, 106, 104); M[y + 1, x:x + 4] = (82, 76, 74); M[y + 1, x] = (134, 128, 124)


def pericolo(M, m):
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    M[m & ((((xx + yy) // 8) % 2) == 0)] = C['giallo']
    M[m & ((((xx + yy) // 8) % 2) == 1)] = C['nero']


MATERIALI_CODICE = {'lamiera': lamiera, 'griglia': griglia, 'cemento': cemento, 'terra': terra}   # prima dei fogli


def parete(M, S):
    """la parete di fondo, di lamiera: i pannelli larghi 64 coi giunti e i rivetti, la fascia scura in cima, lo
    zoccolo, i tubi arrugginiti che la corrono (tre toni, le flange ogni 128)"""
    h, W = S['parete'], S['W']
    yy, xx = np.mgrid[0:h, 0:W]
    P = M[:h]
    P[:] = C['muro']
    P[(xx % 64) == 0] = C['muro_giunto']
    P[(xx % 64) == 1] = C['muro_luce']
    for y in (18, h - 24):
        if 0 < y < h:
            P[y, ((xx[0] % 64) == 8) | ((xx[0] % 64) == 56)] = C['rivetto']
    P[:12] = C['muro_cima']
    P[h - 14:] = C['zoccolo']
    P[h - 14] = C['muro_luce']
    for yt in S.get('tubi', [40, 58]):
        if yt + 12 > h - 14:
            continue
        P[yt:yt + 2] = C['tubo'][2]
        P[yt + 2:yt + 8] = C['tubo'][1]
        P[yt + 8:yt + 11] = C['tubo'][0]
        for x in range(64, W, 128):
            P[yt - 1:yt + 12, x:x + 5] = C['flangia']
            P[yt - 1, x:x + 5] = C['tubo'][2]
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)    # l'ombra della parete per terra


def nastro(M, cammina, r):
    """il nastro trasportatore: la gomma a segmenti fra due fianchi coi rulli"""
    x0, y0, x1, y1 = r
    M[y0:y1, x0:x1] = C['nastro']
    for y in range(y0, y1, 12):
        M[y:y + 2, x0 + 6:x1 - 6] = C['segmento']
    for xs in (x0, x1 - 6):
        M[y0:y1, xs:xs + 6] = C['rullo_ombra']
        for y in range(y0, y1, 24):
            M[y:y + 10, xs:xs + 6] = C['rullo']
            M[y, xs:xs + 6] = (150, 152, 160)
    cammina[max(0, y0 - 6):y1, x0 - 4:x1 + 4] = False


# ---------------------------------------------------------------- il kit dei fogli di Bru (squarcio_pezzi.py)
# dicembre 2026, Bru: "Ecco quelle per il complesso industriale". Pavimenti a tessere (una lastra 81x80), la parete di
# lastre rivettate a fasce (in basso la tessera intera, sopra la fascia piccola e le lastre ripetute, in cima il bordo),
# i tubi a gruppi di tessere, i capi del muro, i muri di lato e davanti visti dall'alto, gli orli dei corridoi stretti,
# il nastro, le strisce gialle e nere; gli oggetti al posto dei segnaposto ('oggetti': nome, x, y: in piedi il piede,
# sul muro e per terra il centro in basso, gli sfondi l'angolo in alto a sinistra)
GS = 'pezzi/squarcio/'
_PZ, _EL = {}, {}
SEME = [0]                      # la stanza che si sta facendo: le tessere per cella non cambiano da un riempimento all'altro
PAVIMENTI = {'lamiera': ('lamiera', 4), 'griglia': ('griglia', 2), 'cemento': ('cemento', 3), 'terra': ('terra', 3)}
CIMA, UNITA, BASE = 12, (12, 69), 80        # la tessera del muro: il bordo, la fascia e le lastre che si ripetono, tutta
LISCIO = (38, 287)                          # sei lastre del muro liscio, da giunta a giunta: si ripete senza cucitura
SPESSO = 21                                 # i muri di lato visti dall'alto
FRONTE = 48                                 # il muro davanti: l'orlo e la faccia


def pz(nome):
    if nome not in _PZ:
        _PZ[nome] = np.asarray(Image.open(os.path.join(ART, GS + nome + '.png')).convert('RGBA'))
    return _PZ[nome]


def tipo_pezzo(nome):
    if not _EL:
        _EL.update(json.load(open(os.path.join(ART, GS, 'elementi.json')))['elementi'])
    return _EL[nome]['tipo']


def incolla(M, t, x0, y0, solo=None, x1=None):
    """t (RGBA) sopra M in (x0, y0), tagliato ai bordi (e a x1); 'solo': dove si puo' dipingere"""
    H, W = M.shape[:2]
    h, w = t.shape[:2]
    X1 = min(W, x0 + w, W if x1 is None else x1)
    X0, Y0, Y1 = max(0, x0), max(0, y0), min(H, y0 + h)
    if X0 >= X1 or Y0 >= Y1:
        return
    tt = t[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = tt[..., 3] > 127
    if solo is not None:
        a &= solo[Y0:Y1, X0:X1]
    M[Y0:Y1, X0:X1][a] = tt[..., :M.shape[2]][a] if M.shape[2] == 4 else tt[..., :3][a]


def tessere(nome, n):
    t = pz(nome)
    w = t.shape[1] // n
    return [t[:, i * w:(i + 1) * w] for i in range(n)]


def riempi(M, m, nome):
    """le tessere del pavimento a celle; per ogni cella sempre la stessa (dalla stanza e dalla cella)"""
    ts = tessere(*PAVIMENTI[nome])
    th, tw = ts[0].shape[:2]
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    for gy in range(ys.min() // th * th, ys.max() + 1, th):
        for gx in range(xs.min() // tw * tw, xs.max() + 1, tw):
            k = ((gx // tw) * 73856093 ^ (gy // th) * 19349663 ^ SEME[0] * 83492791) % len(ts)
            incolla(M, ts[k], gx, gy, m)


MATERIALI = {k: (lambda M, m, rng, *altro, k=k: riempi(M, m, k)) for k in PAVIMENTI}


def striscia(W, varchi, tubi):
    """la tessera del muro lungo tutta la stanza (80 righe): il liscio ripetuto, i capi accanto ai muri di lato e ai
    varchi, coi tubi un gruppo all'inizio e uno alla fine di ogni tratto; e la stessa senza tubi (per le fasce sopra)"""
    base = np.zeros((BASE, W, 4), np.uint8)
    piana = np.zeros((BASE, W, 4), np.uint8)
    liscio = pz('muro')[:, LISCIO[0]:LISCIO[1]]
    tratti, x = [], 0
    for a, b in sorted(varchi):
        tratti.append((x, a)); x = b
    tratti.append((x, W))
    gruppi = [['tubi_c', 'tubi_d', 'tubi_e'], ['tubi_a', 'tubi_b']]
    for a, b in tratti:
        if b - a < 30:
            continue
        for D in (base, piana):
            for xx in range(a, b, liscio.shape[1]):
                incolla(D, liscio, xx, 0, x1=b)
            sx, dx = pz('muro_sx'), pz('muro_dx')
            incolla(D, sx, a + (SPESSO if a == 0 else 0), 0, x1=b)
            incolla(D, dx, b - dx.shape[1] - (SPESSO if b == W else 0), 0)
        if tubi:
            x0 = a + (SPESSO if a == 0 else 0) + pz('muro_sx').shape[1]
            x1 = b - (SPESSO if b == W else 0) - pz('muro_dx').shape[1]
            for i, g in enumerate(gruppi):              # un gruppo all'inizio del tratto, uno alla fine se c'e' posto
                larg = sum(pz(n).shape[1] for n in g)
                if x1 - x0 < larg + 20:
                    break
                xx = x0 if i == 0 else x1 - larg
                for j, n in enumerate(g):
                    incolla(base, pz(n), xx, 0)
                    w = pz(n).shape[1]
                    if j == 0:                          # la fine del tubo a sinistra: il vapore esce verso sinistra
                        for r in righe_tubo(pz(n), 0):
                            GIUNTURE.append((xx, r, -1.0, 0.15, 'fine'))
                    if j == len(g) - 1:                 # e a destra
                        for r in righe_tubo(pz(n), w - 1):
                            GIUNTURE.append((xx + w - 1, r, 1.0, 0.15, 'fine'))
                    else:                               # la giuntura fra due tessere: il vapore viene in avanti
                        for r in righe_tubo(pz(n), w - 1):
                            if r in righe_tubo(pz(g[j + 1]), 0, 2):
                                GIUNTURE.append((xx + w, r, 0.25, 1.0, 'giuntura'))
                    xx += w
                if i == 0:
                    x0 += larg + 60
    return base, piana


GIUNTURE = []                   # i getti della parete in costruzione: (x, riga nella tessera, direzione x, y)


def righe_tubo(t, x, tolleranza=0):
    """le righe dove il tubo (marrone ruggine, non il grigio del muro) passa la colonna x: il mezzo di ogni tratto"""
    q = t[:, max(0, x - 1):x + 2, :3].astype(int)
    tubo = ((q[..., 0] - q[..., 2] >= 6) & (q[..., 0] >= 50)).any(1)     # la ruggine: il muro e' grigio-blu (r-b -9)
    out = []
    for a, b in corse(tubo):
        if b - a >= 3:
            m = (a + b) // 2
            out += list(range(m - tolleranza, m + tolleranza + 1))
    return out


def parete_kit(M, S):
    """la parete di fondo alta S['parete']: in basso la tessera intera (coi tubi), sopra fascia e lastre ripetute,
    tagliate in cima dal bordo"""
    h, W = S['parete'], S['W']
    GIUNTURE.clear()
    base, piana = striscia(W, S.get('lati', {}).get('su', []), S.get('tubi'))
    visti, scelti = set(), []                           # per ogni punto una riga sola; i gruppi di tubi a turno
    for q in GIUNTURE:
        if q[0] not in visti:
            visti.add(q[0]); scelti.append(q)
    fini = [q for q in scelti if q[4] == 'fine']
    giunt = [q for q in scelti if q[4] == 'giuntura']
    scelti = (fini + giunt[::2])[:8]                    # non troppi: "ogni tanto"
    S['_getti'] = [getto(x, h - BASE + r, dx, dy, S, (10, 18) if k == 'fine' else (16, 28))
                   for x, r, dx, dy, k in scelti if h >= BASE]
    P = np.zeros((h, W, 4), np.uint8)
    if h >= BASE:
        P[h - BASE:h] = base
        fine = h - BASE
    else:
        P[:] = base[BASE - h:]
        fine = 0
    unita = piana[UNITA[0]:UNITA[1]]
    while fine > CIMA:
        ini = fine - unita.shape[0]
        src = unita if ini >= CIMA else unita[CIMA - ini:]
        ini = max(ini, CIMA)
        P[ini:fine] = src
        fine = ini
    if h >= BASE:
        P[:CIMA] = piana[:CIMA]
    a = P[..., 3] > 127
    M[:h][a] = P[..., :3][a]
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)      # l'ombra della parete per terra


def stipiti_kit(M, S, x0, x1, h):
    """i varchi nella parete: ai lati i muri del corridoio che sale, visti dall'alto"""
    for y in range(0, h + 2, BASE):
        incolla(M, pz('lato_sx'), x0, y, x1=x0 + SPESSO)
        incolla(M, pz('lato_dx'), x1 - SPESSO, y)


def lati_kit(M, cammina, S):
    """i muri di lato e davanti: le strisce dall'alto e il muro davanti (orlo e faccia), aperti dove passano le
    uscite, gli angoli in basso"""
    W, H = S['W'], S['H']
    a = S.get('lati', {})
    sx_ok, dx_ok = np.ones((H, W), bool), np.ones((H, W), bool)
    for y0, y1 in a.get('sinistra', []):
        sx_ok[y0:y1] = False
    for y0, y1 in a.get('destra', []):
        dx_ok[y0:y1] = False
    for y in range(0, H, BASE):
        incolla(M, pz('lato_sx'), 0, y, sx_ok)
        incolla(M, pz('lato_dx'), W - SPESSO, y, dx_ok)
    giu = np.ones((H, W), bool)
    for x0, x1 in a.get('giu', []):
        giu[:, x0:x1] = False
    for x in range(0, W, pz('fronte').shape[1]):
        incolla(M, pz('fronte'), x, H - FRONTE, giu)
    if not a.get('sinistra') or min(y0 for y0, _ in a['sinistra']) < H - 120:
        incolla(M, pz('angolo_so'), 0, H - pz('angolo_so').shape[0], giu)
    if not a.get('destra') or min(y0 for y0, _ in a['destra']) < H - 120:
        incolla(M, pz('angolo_se'), W - pz('angolo_se').shape[1], H - pz('angolo_se').shape[0], giu)
    muro = np.zeros((H, W), bool)
    muro[:, :SPESSO] = True; muro[:, W - SPESSO:] = True; muro[H - FRONTE:] = True
    for y0, y1 in a.get('sinistra', []):
        muro[y0:y1, :SPESSO] = False
    for y0, y1 in a.get('destra', []):
        muro[y0:y1, W - SPESSO:] = False
    for x0, x1 in a.get('giu', []):
        muro[H - FRONTE:, x0:x1] = False
    cammina[ndimage.binary_dilation(muro, iterations=8)] = False
    for y0, y1 in a.get('sinistra', []):
        cammina[y0 + 8:y1 - 8, :SPESSO + 10] = True
    for y0, y1 in a.get('destra', []):
        cammina[y0 + 8:y1 - 8, W - SPESSO - 10:] = True
    for x0, x1 in a.get('giu', []):
        cammina[H - FRONTE - 10:, x0 + 8:x1 - 8] = True


def corse(riga):
    """le corse di True in una riga: (inizio, fine)"""
    d = np.diff(np.concatenate([[0], riga.astype(np.int8), [0]]))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))


def bordi_kit(M, vuoto):
    """il buio dei corridoi stretti e i loro muri: sopra il pavimento la faccia del muro col suo orlo (che sta nel
    buio), ai lati le strisce dall'alto, sotto il muro davanti"""
    H, W = vuoto.shape
    pav = ~vuoto
    buio = pz('orlo_su_1')[2, 2, :3]
    M[vuoto] = buio
    su = np.zeros((H, W), bool); su[1:] = vuoto[:-1] & pav[1:]
    giu = np.zeros((H, W), bool); giu[1:] = pav[:-1] & vuoto[1:]
    sx = np.zeros((H, W), bool); sx[:, 1:] = vuoto[:, :-1] & pav[:, 1:]
    dx = np.zeros((H, W), bool); dx[:, 1:] = pav[:, :-1] & vuoto[:, 1:]
    orli = [pz('orlo_su_1'), pz('orlo_su_2')]
    for y in np.nonzero(su.any(1))[0]:
        for a, b in corse(su[y]):
            for i, x in enumerate(range(a, b, orli[0].shape[1])):
                t = orli[i % 2]
                incolla(M, t, x, y - t.shape[0], vuoto, x1=b)
    for x in np.nonzero(sx.any(0))[0]:
        for a, b in corse(sx[:, x]):
            for y in range(a, b, BASE):
                incolla(M, pz('lato_sx')[:min(BASE, b - y)], x - SPESSO, y, vuoto)
    for x in np.nonzero(dx.any(0))[0]:
        for a, b in corse(dx[:, x]):
            for y in range(a, b, BASE):
                incolla(M, pz('lato_dx')[:min(BASE, b - y)], x, y, vuoto)
    for y in np.nonzero(giu.any(1))[0]:
        for a, b in corse(giu[y]):
            for x in range(a, b, pz('fronte').shape[1]):
                incolla(M, pz('fronte'), x, y, vuoto, x1=b)


def pericolo_kit(M, r):
    x0, y0, x1, y1 = r
    t = pz('pericolo')
    for x in range(x0, x1, t.shape[1]):
        incolla(M, t, x, y0, x1=x1)


def nastro_kit(M, cammina, r):
    """il nastro trasportatore: la tessera ripetuta in verticale"""
    x0, y0, x1, y1 = r
    t = pz('nastro')
    xx = (x0 + x1) // 2 - t.shape[1] // 2
    for y in range(y0, y1, t.shape[0]):
        incolla(M, t, xx, y)
    cammina[max(0, y0 - 6):y1, xx - 4:xx + t.shape[1] + 4] = False


def getto(x, y, dx, dy, S, ogni=(12, 20)):
    """un getto di vapore: ogni tot secondi (fra ogni[0] e ogni[1]) soffia per 0,8 s (getti() in modello.html)"""
    h = (x * 73856093 ^ y * 19349663 ^ S['seme'] * 83492791) % 10007 / 10007.0
    n = (dx * dx + dy * dy) ** 0.5
    return {'x': int(x), 'y': int(y), 'dx': round(dx / n, 3), 'dy': round(dy / n, 3),
            'periodo': round(ogni[0] + (ogni[1] - ogni[0]) * h, 2), 'fase': round(14 * ((h * 7.31) % 1), 2), 'soffia': 1.0, 'vita': 1.8, 'forza': 150, 'largo': 17, 'sale': 12,
            'alfa': 0.42, 'colore': [226, 182, 162]}


def getti_pezzo(n, t, x, y, S):
    """le valvole sfiatano dai lati: dove finisce il tubo a sinistra e a destra, a meta' altezza"""
    if n != 'valvola':
        return []
    h, w = t.shape[:2]
    a = t[..., 3] > 0
    out = []
    righe = range(int(h * 0.45), int(h * 0.8))
    for verso in (-1, 1):
        cols = [(np.nonzero(a[r])[0].min() if verso < 0 else np.nonzero(a[r])[0].max(), r) for r in righe if a[r].any()]
        c, r = min(cols) if verso < 0 else max(cols)
        out.append(getto(x - w // 2 + c, y - h + r, float(verso), 0.1, S))
    return out


# il buio dello Squarcio (sopra quello della caverna): niente nebbia, il buio rosso scuro delle caldaie, le luci che
# pulsano piano invece di tremolare, piu' forti; e la polvere sottile nell'aria (aria in modello.html)
BUIO_SQ = {'nebbia': None, 'ambiente': [90, 36, 26], 'tinta': 0.85, 'tremolio': {'forza': 0.35, 'freq': [0.3, 0.8, 1.9]},
           'anelli': [[0.53, 0.56], [0.74, 0.2]], 'scala_luci': 1.45}
ARIA_SQ = {'densita': 1.5, 'vento': [3.0, -1.2], 'colore': [255, 150, 105], 'base': 0.09, 'luce': 0.9, 'massimo': 0.8,
           'seme': 11}


KIT = {'parete': parete_kit, 'stipiti': stipiti_kit, 'lati': lati_kit, 'bordi': bordi_kit, 'pericolo': pericolo_kit,
       'nastro': nastro_kit, 'pezzo': pz, 'tipo': tipo_pezzo, 'cartella': GS, 'materiali': MATERIALI, 'stipite': SPESSO,
       'getti': getti_pezzo, 'buio': BUIO_SQ, 'aria': ARIA_SQ}


# ---------------------------------------------------------------- le stanze
# 'pavimento' e 'terreno' [(materiale, rettangolo)], 'parete' l'altezza della parete di fondo (dentro) con 'tubi',
# 'lati' i muri di lato e davanti visti dall'alto con le loro 'aperture', 'vuoti' il buio dove non c'e' stanza (per
# fare i corridoi stretti), 'nastro', 'pericolo' le fasce gialle e nere, 'segnaposto' (numero, x, y), 'uscite' come in
# meridia.py (su/giu/sinistra/destra: bordo e intervallo; porta: x, y del piede), 'luci' (x, y, raggio, tipo)
STANZE = {
    'squarcio_varco': {
        'titolo': 'Il varco', 'W': 1024, 'H': 640, 'seme': 1, 'pavimento': 'lamiera', 'parete': 160,
        'lati': {'su': [(452, 572)]}, 'pericolo': [(452, 160, 572, 172)],
        'oggetti': [('squarcio', 512, 620), ('armadietto', 120, 236), ('armadietto_aperto', 170, 236),
                    ('lampada_rossa', 312, 86), ('lampada_rossa', 736, 86), ('quadro', 896, 140),
                    ('pozza_olio', 672, 444), ('tanica', 860, 300)],
        'uscite': {'su': ('su', 452, 572)},
        'luci': [(300, 180, 170, 'rossa'), (724, 180, 170, 'rossa'), (512, 470, 120, 'fredda')],
        'partenza': (512, 520), 'verso': (0, -1)},
    'squarcio_corridoi_stretti': {
        'titolo': 'Corridoi stretti', 'W': 1024, 'H': 768, 'seme': 2, 'pavimento': 'lamiera',
        'vuoti': [(0, 0, 412, 768), (772, 0, 1024, 768), (412, 0, 572, 300), (612, 420, 772, 768)],
        'lati': {'giu': [(452, 572)]}, 'tubi_lato': True,
        'oggetti': [('pozza_olio', 532, 624), ('armadietto', 448, 470), ('cassa_metallo', 700, 360)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 612, 732)},
        'luci': [(512, 680, 120, 'fredda'), (512, 480, 110, 'fredda'), (690, 330, 120, 'fredda'),
                 (672, 60, 170, 'rossa')],
        'partenza': (512, 700), 'verso': (0, -1)},
    'squarcio_sala_vetrata': {
        'titolo': 'La sala vetrata', 'W': 1024, 'H': 640, 'seme': 3, 'pavimento': 'lamiera', 'parete': 170,
        'terreno': [('griglia', (352, 300, 672, 520))], 'lati': {'su': [(452, 572)], 'giu': [(452, 572)]},
        'segnaposto': [(118, 512, 420)],
        'oggetti': [('vetrata', 228, 142), ('vetrata_assi', 796, 142), ('rottami_1', 220, 520), ('rottami_2', 820, 380),
                    ('cassa_metallo', 860, 560)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 452, 572)},
        'luci': [(512, 200, 230, 'rossa'), (200, 400, 130, 'fredda'), (820, 400, 130, 'fredda')],
        'partenza': (512, 590), 'verso': (0, -1)},
    'squarcio_corridoio_tubi': {
        'titolo': 'Il corridoio dei tubi', 'W': 1280, 'H': 576, 'seme': 4, 'pavimento': 'cemento', 'parete': 170,
        'tubi': [36, 54, 72, 104], 'olio': 7,
        'lati': {'su': [(452, 572), (980, 1080)], 'giu': [(580, 700)], 'sinistra': [(280, 440)],
                 'destra': [(280, 440)]},
        'pericolo': [(980, 170, 1080, 182)],
        'oggetti': [('armadietto', 300, 236), ('armadietto_aperto', 344, 236), ('armadietto', 392, 236),
                    ('scala_ferro', 1030, 170), ('lampada_rossa', 772, 86), ('pozza_olio', 852, 444),
                    ('rottami_3', 200, 480), ('valvola', 640, 300)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 280, 440), 'destra': ('destra', 280, 440),
                   'su': ('su', 452, 572), 'scala': ('su', 980, 1080)},
        'luci': [(640, 220, 160, 'rossa'), (220, 360, 120, 'fredda'), (1060, 360, 120, 'fredda')],
        'partenza': (640, 520), 'verso': (0, -1)},
    'squarcio_corridoi_infiniti': {
        'titolo': 'I corridoi infiniti', 'W': 1536, 'H': 576, 'seme': 5, 'pavimento': 'lamiera',
        'vuoti': [(0, 0, 1536, 200), (0, 400, 1536, 576)],
        'rami': [(150, 300), (480, 300), (810, 300), (1140, 300)],
        'lati': {'sinistra': [(220, 380)], 'destra': [(220, 380)]}, 'tubi_lato': True,
        'oggetti': [('lampada_rossa', 342, 186), ('lampada_rossa', 1002, 186), ('cassetta', 700, 330)],
        'uscite': {'destra': ('destra', 220, 380), 'sinistra': ('sinistra', 220, 380)},
        'luci': [(330, 300, 130, 'fredda'), (660, 300, 120, 'fredda'), (990, 300, 130, 'fredda'),
                 (1320, 300, 120, 'fredda'), (90, 300, 150, 'rossa')],
        'partenza': (1450, 300), 'verso': (-1, 0)},
    'squarcio_sorveglianza': {
        'titolo': 'La stanza degli schermi', 'W': 1024, 'H': 640, 'seme': 6, 'pavimento': 'griglia', 'parete': 180,
        'terreno': [('lamiera', (0, 180, 1024, 640))],
        'lati': {'destra': [(300, 460)]},
        'oggetti': [('console', 512, 204), ('monitor', 190, 150), ('monitor', 834, 150), ('computer', 820, 380),
                    ('poltrona', 760, 400), ('rottami_1', 260, 520)],
        'uscite': {'destra': ('destra', 300, 460)},
        'luci': [(200, 220, 150, 'fredda'), (520, 220, 150, 'fredda'), (840, 220, 150, 'fredda'),
                 (820, 420, 110, 'rossa')],
        'partenza': (940, 380), 'verso': (-1, 0)},
    'squarcio_deposito': {
        'titolo': 'Il deposito', 'W': 1024, 'H': 640, 'seme': 7, 'pavimento': 'cemento', 'parete': 160, 'olio': 6,
        'lati': {'sinistra': [(280, 440)]},
        'oggetti': [('scaffale', 200, 270), ('scaffale', 360, 270), ('scaffale', 680, 270), ('scaffale', 840, 270),
                    ('cassa_legno', 300, 460), ('cassa_metallo', 600, 520), ('cassa_legno', 820, 470),
                    ('mattonelle', 516, 424), ('rottami_2', 700, 380)],
        'uscite': {'sinistra': ('sinistra', 280, 440)},
        'luci': [(512, 200, 180, 'rossa'), (300, 420, 120, 'fredda')],
        'partenza': (80, 360), 'verso': (1, 0)},
    'squarcio_valvole': {
        'titolo': 'La sala delle valvole', 'W': 1024, 'H': 704, 'seme': 8, 'pavimento': 'lamiera', 'parete': 180,
        'tubi': [30, 48, 66, 84, 116, 134],
        'lati': {'giu': [(452, 572)], 'su': [(120, 240), (820, 920)]},
        'pericolo': [(820, 180, 920, 192)],
        'oggetti': [('valvola', 330, 360), ('valvola', 560, 520), ('valvola', 760, 380), ('pozza_olio', 452, 474),
                    ('pozza_olio', 672, 364), ('pozza_olio', 282, 584), ('scala_ferro', 870, 180),
                    ('lampada_rossa', 524, 60), ('quadro', 300, 172)],
        'uscite': {'giu': ('giu', 452, 572), 'nastro': ('su', 120, 240), 'scala': ('su', 820, 920)},
        'luci': [(512, 220, 200, 'rossa'), (300, 500, 130, 'fredda'), (760, 560, 120, 'fredda')],
        'partenza': (512, 640), 'verso': (0, -1)},
    'squarcio_sala_schede': {
        'titolo': 'La sala informatica', 'W': 1024, 'H': 704, 'seme': 9, 'pavimento': 'griglia', 'parete': 240,
        'terreno': [('lamiera', (0, 240, 1024, 704))], 'tubi': [40, 58],
        'lati': {'su': [(460, 564)], 'giu': [(120, 240), (780, 900)]},
        'oggetti': [('monitor', 190, 210), ('monitor', 834, 210), ('server', 120, 330), ('server_rotto', 184, 330),
                    ('server', 844, 330), ('server_rotto', 908, 330), ('rottami_1', 512, 560), ('computer', 640, 300)],
        'uscite': {'su': ('su', 460, 564), 'valvole': ('giu', 120, 240), 'tubi': ('giu', 780, 900)},
        'luci': [(512, 280, 200, 'rossa'), (200, 470, 130, 'fredda'), (820, 470, 130, 'fredda')],
        'partenza': (180, 640), 'verso': (0, -1)},
    'squarcio_centro_controllo': {
        'titolo': 'Il vecchio centro di controllo', 'W': 1024, 'H': 640, 'seme': 10, 'pavimento': 'lamiera',
        'parete': 170, 'lati': {'giu': [(452, 572)]},
        'oggetti': [('monitor', 512, 152), ('scrivania', 512, 340), ('poltrona', 572, 396), ('quadro', 156, 150),
                    ('cassa_metallo', 840, 480), ('cassetta', 220, 470), ('server', 840, 220)],
        'uscite': {'giu': ('giu', 452, 572)},
        'luci': [(512, 330, 190, 'fredda'), (840, 250, 140, 'rossa')],
        'partenza': (512, 590), 'verso': (0, -1)},
    'squarcio_nastro': {
        'titolo': 'Il nastro trasportatore', 'W': 768, 'H': 1024, 'seme': 11, 'pavimento': 'griglia',
        'vuoti': [(0, 0, 220, 1024), (548, 0, 768, 1024)], 'lati': {'giu': [(228, 330)]}, 'tubi_lato': True,
        'nastro': (354, 0, 415, 1024), 'ponti': [(340, 494, 430, 532)],
        'oggetti': [('tanica', 290, 600), ('bottiglia', 488, 380), ('cassetta', 480, 820)],
        'uscite': {'giu': ('giu', 228, 330), 'su': ('su', 228, 330)},
        'luci': [(280, 880, 130, 'rossa'), (490, 640, 130, 'rossa'), (280, 400, 130, 'rossa'),
                 (490, 160, 130, 'rossa')],
        'partenza': (280, 960), 'verso': (0, -1)},
    'squarcio_cuore': {
        'titolo': 'Il cuore del complesso', 'W': 1280, 'H': 768, 'seme': 12, 'pavimento': 'lamiera', 'parete': 250,
        'tubi': [40, 58, 76, 160, 178], 'terreno': [('cemento', (0, 250, 1280, 768))],
        'pericolo': [(500, 470, 780, 482)],
        'lati': {'giu': [(560, 680)], 'su': [(1080, 1200)]},
        'oggetti': [('turbina', 640, 470), ('insegna', 420, 300), ('macchina_1', 260, 420), ('macchina_2', 1020, 520),
                    ('macchina_1', 300, 640), ('cassetta', 900, 360), ('rottami_3', 820, 640), ('quadro', 1000, 240)],
        'uscite': {'giu': ('giu', 560, 680), 'su': ('su', 1080, 1200)},
        'luci': [(640, 300, 260, 'rossa'), (260, 560, 140, 'fredda'), (1020, 600, 140, 'fredda')],
        'partenza': (620, 700), 'verso': (0, -1)},
    'squarcio_discarica': {
        'titolo': 'La grande discarica', 'W': 1280, 'H': 704, 'seme': 13, 'pavimento': 'terra', 'aperto': True,
        'panorama': 306,
        'oggetti': [('cielo', 0, 0, (0, 0, 1280, 300)), ('cumulo_1', 150, 360), ('cumulo_2', 470, 340),
                    ('cumulo_1', 1150, 350), ('cumulo_2', 880, 330), ('container', 640, 470), ('rottami_1', 420, 600),
                    ('rottami_2', 780, 620), ('rottami_3', 1040, 460), ('rottami_1', 200, 640)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 520, 660)},
        'partenza': (640, 640), 'verso': (0, -1)},
    'squarcio_padiglione': {
        'titolo': 'Il Padiglione', 'W': 1024, 'H': 768, 'seme': 14, 'pavimento': 'terra', 'aperto': True,
        'facciata': 312,
        'oggetti': [('cielo', 0, 0, (128, 0, 1152, 300)), ('padiglione', 135, 8), ('cumulo_2', 80, 360),
                    ('cumulo_2', 960, 360), ('rottami_2', 240, 540), ('rottami_3', 780, 620), ('rottami_1', 140, 720)],
        'uscite': {'destra': ('destra', 420, 580)},
        'partenza': (940, 500), 'verso': (-1, 0)},
}
LEGAMI = [(('squarcio_varco', 'su'), ('squarcio_corridoi_stretti', 'giu')),
          (('squarcio_corridoi_stretti', 'su'), ('squarcio_sala_vetrata', 'giu')),
          (('squarcio_sala_vetrata', 'su'), ('squarcio_corridoio_tubi', 'giu')),
          (('squarcio_corridoio_tubi', 'sinistra'), ('squarcio_corridoi_infiniti', 'destra')),
          (('squarcio_corridoi_infiniti', 'sinistra'), ('squarcio_sorveglianza', 'destra')),
          (('squarcio_corridoio_tubi', 'destra'), ('squarcio_deposito', 'sinistra')),
          (('squarcio_corridoio_tubi', 'su'), ('squarcio_valvole', 'giu')),
          (('squarcio_corridoio_tubi', 'scala'), ('squarcio_sala_schede', 'tubi')),
          (('squarcio_valvole', 'scala'), ('squarcio_sala_schede', 'valvole')),
          (('squarcio_sala_schede', 'su'), ('squarcio_centro_controllo', 'giu')),
          (('squarcio_valvole', 'nastro'), ('squarcio_nastro', 'giu')),
          (('squarcio_nastro', 'su'), ('squarcio_cuore', 'giu')),
          (('squarcio_cuore', 'su'), ('squarcio_discarica', 'giu')),
          (('squarcio_discarica', 'sinistra'), ('squarcio_padiglione', 'destra'))]


# ---------------------------------------------------------------- il costruttore (anche per vuoto_ardente.py)
def lati(M, cammina, S, bordo, filo):
    """i muri di lato e davanti visti dall'alto (dentro): fasce scure col filo chiaro verso la stanza, aperti dove
    passano le uscite"""
    W, H = S['W'], S['H']
    a = S.get('lati', {})
    t = 22
    for lato in ('sinistra', 'destra', 'giu'):
        m = np.zeros((H, W), bool)
        if lato == 'sinistra':
            m[:, :t] = True
            for y0, y1 in a.get('sinistra', []):
                m[y0:y1, :t] = False
        elif lato == 'destra':
            m[:, W - t:] = True
            for y0, y1 in a.get('destra', []):
                m[y0:y1, W - t:] = False
        else:
            m[H - t:, :] = True
            for x0, x1 in a.get('giu', []):
                m[H - t:, x0:x1] = False
        M[m] = bordo
        cammina[ndimage.binary_dilation(m, iterations=8)] = False
    M[:, t - 2:t][~np.isin(np.arange(H), sum([list(range(y0, y1)) for y0, y1 in a.get('sinistra', [])], []))] = filo
    M[:, W - t:W - t + 2][~np.isin(np.arange(H), sum([list(range(y0, y1)) for y0, y1 in a.get('destra', [])], []))] = filo
    for y0, y1 in a.get('sinistra', []):
        cammina[y0 + 8:y1 - 8, :t + 10] = True
    for y0, y1 in a.get('destra', []):
        cammina[y0 + 8:y1 - 8, W - t - 10:] = True
    for x0, x1 in a.get('giu', []):
        cammina[H - t - 10:, x0 + 8:x1 - 8] = True


def costruisci(stanze, legami, segnaposto, materiali, prefisso, nota, rel, prove=None, pareti=None, colori=None,
               kit=None):
    """ogni stanza: la mappa a materiali, i muri, i segnaposto, dove si cammina, le uscite; poi i collegamenti e la
    lista dei segnaposto"""
    col = colori or C
    pareti = pareti or parete
    uscite = {}
    for nome, S in stanze.items():
        W, H = S['W'], S['H']
        rng = np.random.default_rng(900 + S['seme'])
        SEME[0] = S['seme']
        M = np.zeros((H, W, 3), np.uint8)
        cammina = np.ones((H, W), bool)
        tutto = np.ones((H, W), bool)
        materiali[S['pavimento']](M, tutto, rng) if S['pavimento'] != 'cemento' else materiali['cemento'](
            M, tutto, rng, S.get('olio', 4))
        for mat, (x0, y0, x1, y1) in S.get('terreno', []):
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            materiali[mat](M, m, rng)
        for (x0, y0, x1, y1) in S.get('pericolo', []):
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            kit['pericolo'](M, (x0, y0, x1, y1)) if kit else pericolo(M, m)
        if S.get('nastro'):
            (kit['nastro'] if kit else nastro)(M, cammina, S['nastro'])
        for (x0, y0, x1, y1) in S.get('ponti', []):              # una passerella sopra il nastro
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            materiali['lamiera'](M, m, rng)
            M[y0:y0 + 2, x0:x1] = col['lamiera_luce']; M[y1 - 3:y1, x0:x1] = col['lamiera_giunto']
            cammina[y0 + 4:y1 - 4, x0:x1] = True
        if S.get('parete'):
            h = S['parete']
            pareti(M, S)
            cammina[:h + 8] = False
            for x0, x1 in S.get('lati', {}).get('su', []):       # i varchi nella parete di fondo: il pavimento
                m = np.zeros((H, W), bool); m[:h + 2, x0:x1] = True    # continua dentro, gli stipiti scuri
                materiali[S['pavimento']](M, m, rng) if S['pavimento'] != 'cemento' else materiali['cemento'](M, m, rng, 0)
                if kit:
                    kit['stipiti'](M, S, x0, x1, h)
                    cammina[:h + 8, x0 + kit['stipite'] + 4:x1 - kit['stipite'] - 4] = True
                else:
                    M[:h, x0:x0 + 6] = col['bordo']; M[:h, x1 - 6:x1] = col['bordo']
                    M[:h, x0 + 6:x0 + 8] = col['bordo_filo']
                    cammina[:h + 8, x0 + 12:x1 - 12] = True
        if not S.get('aperto'):
            kit['lati'](M, cammina, S) if kit else lati(M, cammina, S, col['bordo'], col['bordo_filo'])
        if kit and S.get('vuoti'):                               # il buio dei corridoi stretti coi muri del foglio
            vuoto = np.zeros((H, W), bool)
            for (x0, y0, x1, y1) in S['vuoti']:
                vuoto[y0:y1, x0:x1] = True
            for (cx, cy) in S.get('rami', []):                   # i rami ciechi: pavimento nel buio, chiusi in fondo
                vuoto[24:cy - 60, cx - 50:cx + 50] = False; vuoto[cy + 60:H - 24, cx - 50:cx + 50] = False
                m = np.zeros((H, W), bool); m[24:cy - 60, cx - 50:cx + 50] = True; m[cy + 60:H - 24, cx - 50:cx + 50] = True
                materiali[S['pavimento']](M, m, rng)
            kit['bordi'](M, vuoto)
            cammina[ndimage.binary_dilation(vuoto, iterations=10)] = False
            for (cx, cy) in S.get('rami', []):
                cammina[34:cy - 50, cx - 36:cx + 36] = True; cammina[cy + 50:H - 34, cx - 36:cx + 36] = True
        for (x0, y0, x1, y1) in ([] if kit else S.get('vuoti', [])):     # il buio fuori dai corridoi stretti
            M[y0:y1, x0:x1] = col['buio']
            m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
            cammina[ndimage.binary_dilation(m, iterations=10)] = False
        if S.get('vuoti') and S.get('tubi_lato') and not kit:    # gli orli dei corridoi: il muro visto di sbieco
            fuori = np.zeros((H, W), bool)
            for (x0, y0, x1, y1) in S['vuoti']:
                fuori[y0:y1, x0:x1] = True
            dentro = ~fuori
            orlo = ndimage.binary_dilation(dentro, iterations=6) & fuori
            M[orlo] = col['muro']
            M[ndimage.binary_dilation(dentro, iterations=2) & fuori] = col['bordo_filo']
            M[ndimage.binary_dilation(dentro, iterations=1) & fuori] = col['muro_luce'] if 'muro_luce' in col else col['bordo_filo']
        for (cx, cy) in ([] if kit else S.get('rami', [])):     # i rami ciechi dei corridoi infiniti
            m = np.zeros((H, W), bool); m[0:cy - 60, cx - 50:cx + 50] = True; m[cy + 60:H, cx - 50:cx + 50] = True
            materiali[S['pavimento']](M, m, rng)
            M[:cy - 60, cx - 56:cx - 50] = col['bordo_filo']; M[:cy - 60, cx + 50:cx + 56] = col['bordo_filo']
            M[cy + 60:, cx - 56:cx - 50] = col['bordo_filo']; M[cy + 60:, cx + 50:cx + 56] = col['bordo_filo']
            M[:24, cx - 50:cx + 50] = col['buio']; M[H - 24:, cx - 50:cx + 50] = col['buio']
            cammina[30:cy - 50, cx - 40:cx + 40] = True; cammina[cy + 50:H - 30, cx - 40:cx + 40] = True
        if S.get('panorama'):
            cammina[:S['panorama'] + 12] = False
        if S.get('facciata'):
            cammina[:S['facciata'] + 12] = False
        for (x0, y0, x1, y1) in S.get('chiuso', []):
            cammina[y0:y1, x0:x1] = False
        if S.get('extra'):
            S['extra'](M, cammina, S, rng)
        # i segnaposto
        pezzi, ostacoli = [], []
        os.makedirs(os.path.join(ART, rel), exist_ok=True)
        for num, x, y in S.get('segnaposto', []):
            corto, descr, w, h, dove = segnaposto[num]
            b = cs.blocco(num, w, h, dove)
            if dove == 'in_piedi':
                f = rel + 'segnaposto_%03d.png' % num
                Image.fromarray(b).save(os.path.join(ART, f))
                pezzi.append([f, x, y, w // 2, h - 1])
                ostacoli.append((x - w // 2 + 2, y - min(36, max(8, h // 3)), x + w // 2 - 2, y + 3))
            else:
                x0, y0 = max(0, x), max(0, y)
                x1, y1 = min(W, x + w), min(H, y + h)
                bb = b[y0 - y:y1 - y, x0 - x:x1 - x]
                al = bb[..., 3:4].astype(float) / 255
                M[y0:y1, x0:x1] = np.round(M[y0:y1, x0:x1] * (1 - al) + bb[..., :3] * al).astype(np.uint8)
                if dove == 'muro' and not S.get('parete'):
                    cammina[y0:y1, x0:x1] = False
        for item in S.get('oggetti', []):                        # i pezzi dei fogli al posto dei segnaposto
            n, x, y = item[:3]
            t = kit['pezzo'](n)
            if len(item) > 3:                                    # un ritaglio (il cielo), il fondo storto
                cx0, cy0, cx1, cy1 = item[3]
                t = t[cy0:cy1 + 18, cx0:cx1].copy()
                xs = np.arange(t.shape[1])
                prof = (cy1 - cy0) + np.round(6 * np.sin(xs / 37.0 + S['seme']) + 4 * np.sin(xs / 13.0 + 1.3 * S['seme'])
                                              + 3 * np.sin(xs / 5.3)).astype(int)
                t[np.arange(t.shape[0])[:, None] >= prof[None, :]] = 0
            h, w = t.shape[:2]
            tp = kit['tipo'](n)
            if kit.get('getti'):
                S.setdefault('_getti', []).extend(kit['getti'](n, t, x, y, S))
            if tp == 'in_piedi':
                pezzi.append([kit['cartella'] + n + '.png', x, y, w // 2, h - 1])
                prof = min(36, max(8, h // 3))
                ostacoli.append((x - int(w * 0.4), y - prof, x + int(w * 0.4), y + 3))
            else:
                x0, y0 = (x, y) if tp == 'sfondo' else (x - w // 2, y - h)
                incolla(M, t, x0, y0)
        for x0, y0, x1, y1 in ostacoli:
            cammina[max(0, y0):y1, max(0, x0):x1] = False
        us = {k: md.uscita(S, k, u) for k, u in S['uscite'].items()}
        for k, u in us.items():
            if S['uscite'][k][0] in ('porta', 'dentro'):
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
        for k, u in us.items():
            x0, y0, x1, y1 = u['rett']
            assert ok[y0:y1, x0:x1].any(), (nome, k, 'uscita fuori dal cammino')
            ex, ey = u['entrata']
            assert ok[ey, ex], (nome, k, 'arrivo fuori dal cammino', u['entrata'])
        M = cs.ci.riduci_colori(M)
        Image.fromarray(M).save(os.path.join(ART, nome + '.png'))
        im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
        Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
        Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
        with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
            json.dump({'_nota': nota, 'fiori': []}, f)
        with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
            json.dump({'_nota': nota, 'pezzi': sorted(pezzi, key=lambda q: q[2])}, f)
        meta = {'_nota': S['titolo'] + ': fatto da ' + nota.split(':')[0].replace('Scritto da ', '') +
                ' a toni piatti, coi segnaposto degli elementi che mancano.',
                'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
                'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
                'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
                'verso': list(S['verso']), 'nuvole': False, 'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}]}
        if S.get('panorama'):
            meta['panorama'] = [[0, S['panorama']]]
        if S.get('luci') is not None and not S.get('aperto'):      # dentro, al buio, con le sue luci
            yy = np.arange(H)[:, None]
            h = S.get('parete', 0)
            luce = np.where(yy < h, np.clip((yy - (h - 40)) / 40.0, 0, 1), 1.0) * np.ones((1, W))
            Image.fromarray(np.round(255 * luce).astype(np.uint8), 'L').save(os.path.join(ART, nome + '_luce.png'))
            meta['luce'] = nome + '_luce.png'
            meta['grotta'] = True
            import caverna as cv
            buio = dict(cv.BUIO, ambiente=S.get('ambiente', [122, 62, 66]), morbida=True)
            buio.pop('giorno', None)
            for k, v in ((kit or {}).get('buio') or {}).items():
                if v is None:
                    buio.pop(k, None)
                elif k != 'scala_luci':
                    buio[k] = v
            sl = ((kit or {}).get('buio') or {}).get('scala_luci', 1.0)
            tinte = {'rossa': ROSSA, 'fredda': FREDDA}
            tinte.update(S.get('tinte', {}))
            buio['luci'] = [{'x': x, 'y': y, 'r': int(r * sl), 'colore': tinte[t], 'fase': round((i * 0.381) % 1, 3)}
                            for i, (x, y, r, t) in enumerate(S['luci'])]
            meta['buio'] = buio
        elif S.get('grotta'):
            meta['grotta'] = True
        if kit and kit.get('aria'):
            meta['aria'] = kit['aria']
        if S.get('_getti'):
            meta['getti'] = S.pop('_getti')
        with open(os.path.join(ART, nome + '.json'), 'w') as f:
            json.dump(meta, f, indent=1, ensure_ascii=False)
        if prove:
            s = Image.fromarray(M).convert('RGBA')
            for pz_ in sorted(pezzi, key=lambda q: q[2]):
                t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
                s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4]))
            lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
            s.alpha_composite(lei.crop((0, 0, 40, 74)), (px - 20, py - 72))
            vv = np.asarray(s.convert('RGB')).copy()
            vv[~ok] = (vv[~ok] * 0.6 + np.array([200, 0, 0]) * 0.4).astype(np.uint8)
            for u in us.values():
                x0, y0, x1, y1 = u['rett']
                vv[y0:y1, x0:x1] = (vv[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
            Image.fromarray(vv).save(os.path.join(prove, nome + '.png'))
        print(nome, (W, H), 'pezzi', len(pezzi), 'passi', int(ok.sum()), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
        for k, u in us.items():
            uscite[(nome, k)] = u
    coll = {}
    for a, b in legami:
        for da, a_ in ((a, b), (b, a)):
            u, v = uscite[da], uscite[a_]
            coll.setdefault(da[0], []).append({'rett': u['rett'], 'zona': a_[0], 'entrata': list(v['entrata']),
                                               'verso': v['verso']})
    with open(os.path.join(ART, prefisso + '_collegamenti.json'), 'w') as f:
        json.dump({'_nota': nota + ' Le uscite, aggiunte a quelle di costruisci.py.', 'uscite': coll}, f, indent=1,
                  ensure_ascii=False)
    usati = {}
    for nome, S in stanze.items():
        for num, x, y in S.get('segnaposto', []):
            usati.setdefault(num, S['titolo'])
    lista = [{'numero': n, 'nome': segnaposto[n][1], 'stanza': usati.get(n, ''), 'larghezza': segnaposto[n][2],
              'altezza': segnaposto[n][3], 'dove': segnaposto[n][4]} for n in sorted(usati)]
    with open(os.path.join(ART, prefisso + '_segnaposto.json'), 'w') as f:
        json.dump({'_nota': nota + ' I segnaposto: gli elementi da procurare.', 'segnaposto': lista}, f, indent=1,
                  ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    costruisci(STANZE, LEGAMI, SEGNAPOSTO, MATERIALI, 'squarcio', NOTA, 'pezzi/squarcio/segnaposto/', prove,
               pareti=parete_kit, kit=KIT)


if __name__ == '__main__':
    main()
