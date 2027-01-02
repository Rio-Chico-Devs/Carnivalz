"""Le porte della base che si aprono (Bru, dicembre 2026: "riusciamo ad animare le porte? tipo che si aprano? in giallo
le parti che si muovono, per quella dorata sono due porte che si dividono ti ho lineato il confine, per quella metallica
va tutta la porta a sinistra").

Uso: /usr/bin/python3 -I strumenti/livelli/porte.py [anteprime]  (dalle mappe; niente disegni, pochi secondi)

Per ogni porta che porta da qualche parte: il vano (dove stanno le ante, dentro il filo scuro della cornice), le ante
(la dorata in due, divise lungo il filo centrale e attorno al bordo destro dell'esagono interno come ha segnato Bru;
quella d'acciaio intera, verso sinistra), e N fotogrammi da chiusa ad aperta: le ante scorrono sotto la cornice, nel vano
il buio di la' (i toni dell'arco aperto del corridoio). Sul pavimento nero il riflesso dipinto delle ante scorre con
loro (i pixel delle fughe restano). La porta della stanza sta nel muro davanti ed e' un pezzo: i suoi fotogrammi sono il
pezzo intero col vano trasparente, e sotto Lei il pavimento di dietro (`dietro`), cosi' dalla porta aperta si vede lei.
Scrive art/livelli/pezzi/base/porte/<nome>.png (e <nome>_dietro.png) e art/livelli/porte.json; costruisci.py le mette
nella pagina, modello.html le apre quando Lei e' vicina e le richiude quando se ne va.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = os.path.join(ART, 'pezzi', 'base', 'porte')
N, MS = 10, 40                       # fotogrammi da chiusa ad aperta (0,4 s)
BUIO = (12, 21, 28)                  # di la' dal vano: come l'arco aperto in cima al corridoio
PAVIMENTO_OLTRE = (23, 35, 43)       # il pavimento di la' (le ultime righe del vano) e il suo riflesso
OLTRE = 6                            # quante righe di pavimento di la' in fondo al vano
SCURO = 70                           # il filo della cornice: luce sotto questa


def luce(m):
    return 0.3 * m[..., 0] + 0.59 * m[..., 1] + 0.11 * m[..., 2]


def vano_rilevato(m, box):
    """riga per riga, dentro la cornice: dopo il chiaro della cornice il primo filo scuro, poi il vano; via le righe in
    alto che escono dai fianchi"""
    x0, y0, x1, y1 = box
    L = luce(m)
    sx, dx = {}, {}
    for y in range(y0, y1):
        r = L[y, x0:x1]
        i = 0
        while i < len(r) and r[i] < SCURO: i += 1
        while i < len(r) and r[i] >= SCURO: i += 1
        while i < len(r) and r[i] < SCURO: i += 1
        j = len(r) - 1
        while j >= 0 and r[j] < SCURO: j -= 1
        while j >= 0 and r[j] >= SCURO: j -= 1
        while j >= 0 and r[j] < SCURO: j -= 1
        if i <= j: sx[y], dx[y] = x0 + i, x0 + j
    ys = sorted(sx)
    mezzo = ys[len(ys) // 4: 3 * len(ys) // 4]
    ls, rs = int(np.median([sx[y] for y in mezzo])), int(np.median([dx[y] for y in mezzo]))
    # buona: non piu' larga del vano (lo smusso e il fondo possono stringerla), almeno 6 decimi della sua larghezza
    buone = [y for y in ys if sx[y] >= ls - 2 and dx[y] <= rs + 2 and dx[y] - sx[y] >= 0.6 * (rs - ls)]
    pezzi, cur = [], [buone[0]]
    for y in buone[1:]:
        if y - cur[-1] <= 10: cur.append(y)          # un buco corto (il filo che si perde) si riempie
        else: pezzi.append(cur); cur = [y]
    pezzi.append(cur)
    rig = max(pezzi, key=len)
    out = {}
    for y in range(rig[0], rig[-1] + 1):             # le righe mancanti dalla piu' vicina sopra
        u = y if y in rig else max(v for v in rig if v < y)
        out[y] = (sx[u], dx[u])
    return out


def ricalco(zona, m):
    """la mappa com'era prima della pulizia dei pixel (pixel_puri.py, v241): la forma delle porte si misura li', i colori sono di adesso"""
    import pixel_puri as pp
    q = pp.mappa(zona)
    assert q.shape == m.shape
    return q


def maschera(righe, shape):
    A = np.zeros(shape, bool)
    for y, (a, b) in righe.items():
        A[y, a:b + 1] = True
    return A


def divisione(m, righe, centro):
    """dove finisce l'anta di sinistra, riga per riga: sul filo scuro centrale; dove il filo non c'e' (l'esagono
    interno, chiaro) sul bordo destro dell'esagono interno, che va con l'anta di sinistra (come la linea di Bru)"""
    L = luce(m)
    out = {}
    for y in righe:
        # i tratti di filo (luce < 100) vicino al centro: dove l'esagono comincia e finisce ce ne sono due (i suoi due
        # lati) con l'oro dell'esagono in mezzo, che va a sinistra: si divide sull'ultimo tratto
        tratti, cur = [], []
        for x in range(centro - 3, centro + 4):
            if L[y, x] < 100: cur.append(x)
            elif cur: tratti.append(cur); cur = []
        if cur: tratti.append(cur)
        if tratti:
            t = tratti[-1]
            out[y] = t[(len(t) - 1) // 2]
            continue
        x = centro
        while x < righe[y][1] and L[y, x] >= 100: x += 1
        out[y] = x
    return out


def facile(t):
    return t * t * (3 - 2 * t)


def specchio_di(zona, shape):
    f = os.path.join(ART, zona + '_specchio.png')
    if not os.path.exists(f):
        return np.zeros(shape, bool)
    return np.asarray(Image.open(f).convert('RGBA'))[..., 3] > 0


def fotogrammi(m, sp, righe, ante, riflesso, asse=0):
    """i fotogrammi della porta: [(immagine RGBA della zona, x0, y0)]. ante: [(maschera, verso)]; riflesso: quante righe
    sotto la soglia scorre il riflesso dipinto (0: niente); asse: di quante righe il riflesso dipinto sta piu' in basso di
    uno specchio esatto sulla soglia (misurato sull'esagono riflesso)"""
    H, W = m.shape[:2]
    A = maschera(righe, (H, W))
    ys = sorted(righe)
    soglia = ys[-1] + 1
    # il riflesso: la riga soglia + asse + d riflette la riga del vano soglia - d; le righe fra la soglia e il primo
    # riflesso (la battuta) vanno con l'ultima riga del vano
    rif = {}
    for d in range(1, riflesso + 1):
        yr, ym = soglia + asse + d, soglia - d
        if yr >= H or ym not in righe: break
        rif[yr] = ym
    if rif:
        for yr in range(soglia, soglia + asse + 1):
            rif[yr] = soglia - 1
    # dove il riflesso cambia: le righe di pavimento (lo specchio ne copre almeno il 70%) tutte, tranne le fughe verticali
    # (fuori dallo specchio nel 60% delle righe vicine): con la porta aperta il buio. Sulle fughe e sulla battuta solo
    # i pixel tinti dall'oro della porta (rosso >= blu): con la porta aperta il colore freddo piu' vicino della stessa riga
    Ar = np.zeros((H, W), bool)
    base = m.copy()
    pav = [yr for yr in rif if yr > soglia + asse and A[rif[yr]].any() and sp[yr][A[rif[yr]]].mean() >= 0.7]
    for yr in pav:
        vic = [y for y in pav if abs(y - yr) <= 5]
        fuga = np.mean([~sp[y] for y in vic], axis=0) >= 0.6
        Ar[yr] = A[rif[yr]] & ~fuga
        base[yr][Ar[yr]] = PAVIMENTO_OLTRE
    caldo = m[..., 0].astype(int) >= m[..., 2].astype(int)
    for yr, ym in rif.items():
        xs = np.nonzero(A[ym] & ~Ar[yr] & caldo[yr])[0]
        if not len(xs): continue
        freddi = np.nonzero(~caldo[yr])[0]
        if not len(freddi): continue
        for x in xs:
            j = np.searchsorted(freddi, x)
            c = [freddi[i] for i in (j - 1, j) if 0 <= i < len(freddi)]
            base[yr, x] = m[yr, min(c, key=lambda v: abs(v - x))]
            Ar[yr, x] = True
    tutto = A | Ar
    yy, xx = np.nonzero(tutto)
    x0, y0, x1, y1 = xx.min(), yy.min(), xx.max() + 1, yy.max() + 1
    larg = max(int(a.sum(1).max()) for a, _ in ante)
    out = []
    for k in range(N):
        off = int(round(larg * facile(k / (N - 1))))
        f = m.copy()
        for y in ys:                                  # il vano: il buio di la', in fondo il pavimento
            f[y][A[y]] = PAVIMENTO_OLTRE if y > soglia - 1 - OLTRE else BUIO
        f[Ar] = base[Ar]
        for a, verso in ante:
            ay, ax = np.nonzero(a)
            nx = ax + verso * off
            ok = (nx >= 0) & (nx < W)
            ok[ok] &= A[ay[ok], nx[ok]]
            f[ay[ok], nx[ok]] = m[ay[ok], ax[ok]]
            for yr, ym in rif.items():                 # il riflesso dell'anta scorre con lei
                sx = np.nonzero(a[ym] & Ar[yr])[0]
                tx = sx + verso * off
                buoni = (tx >= 0) & (tx < W)
                buoni[buoni] &= Ar[yr, tx[buoni]]
                f[yr, tx[buoni]] = m[yr, sx[buoni]]
        im = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        im[..., :3] = f[y0:y1, x0:x1]
        im[..., 3] = np.where(tutto[y0:y1, x0:x1], 255, 0)
        out.append(im)
    assert (out[0][..., :3][out[0][..., 3] > 0] == m[y0:y1, x0:x1][tutto[y0:y1, x0:x1]]).all(), 'chiusa diversa dalla mappa'
    return out, (int(x0), int(y0)), A


# le porte: il vano (rilevato in un riquadro dentro la cornice, o righe date), le ante, il riflesso, dove Lei la apre
def righe_corridoi(m):
    """la porta in cima ai corridoi: cornice dorata a gradini; il vano dal filo scuro, lo smusso in alto a mano"""
    r = vano_rilevato(m, (617, 110, 727, 190))
    r = {y: v for y, v in r.items() if 110 <= y <= 189}
    for y in range(102, 110):
        a = 622 + max(0, 109 - y) + (1 if y <= 102 else 0)
        r[y] = (a, 720 - (a - 622))
    return dict(sorted(r.items()))


def righe_acciaio(x, y):
    """la porta d'acciaio (base_ala_sinistra, riquadro 764,93): l'anta dentro la fascia scura, gli angoli smussati in
    alto; (x, y) e' lo spostamento della copia"""
    r = {}
    for yy in range(107, 198):
        a, b = max(778, 785 - (yy - 107)), min(839, 833 + (yy - 107))
        r[yy + y] = (a + x, b + x)
    return r


PORTE = [
    # nome, zona, il vano, le ante ('oro' in due, 'acciaio' a sinistra), righe del riflesso, dove Lei la apre
    {'nome': 'corridoio_sinistra', 'zona': 'base_corridoio', 'vano': (30, 221, 152, 323), 'tipo': 'oro', 'riflesso': 70,
     'asse': 7},
    {'nome': 'corridoio_destra', 'zona': 'base_corridoio', 'vano': (1183, 221, 1305, 323), 'tipo': 'oro', 'riflesso': 70,
     'asse': 5},
    {'nome': 'infermeria_fondo', 'zona': 'base_infermeria', 'vano': (606, 86, 728, 188), 'tipo': 'oro', 'riflesso': 70,
     'asse': 14},
    {'nome': 'corridoi_alto', 'zona': 'base_corridoi', 'vano': 'corridoi', 'tipo': 'oro', 'riflesso': 70, 'asse': 8},
    {'nome': 'degenza_basso', 'zona': 'base_degenza', 'vano': (608, 700, 736, 756), 'tipo': 'oro', 'riflesso': 0,
     'davanti': True},
    {'nome': 'ala_sinistra_stanza', 'zona': 'base_ala_sinistra', 'vano': ('acciaio', 0, 0), 'tipo': 'acciaio', 'riflesso': 60},
    # le porte d'acciaio che portavano da nessuna parte (base_stanze.py, Bru: "puoi fare anche le parti restanti della
    # base"): uguali a quella della stanza, spostate dove le trova cv2.matchTemplate
    {'nome': 'ala_destra_armeria', 'zona': 'base_ala_destra', 'vano': ('acciaio', -493, 128), 'tipo': 'acciaio',
     'riflesso': 60},
    {'nome': 'ala_destra_laboratorio', 'zona': 'base_ala_destra', 'vano': ('acciaio', 223, 128), 'tipo': 'acciaio',
     'riflesso': 60},
    {'nome': 'svolta_comando', 'zona': 'base_svolta', 'vano': ('acciaio', -493, 128), 'tipo': 'acciaio', 'riflesso': 60},
    {'nome': 'svolta_alloggi', 'zona': 'base_svolta', 'vano': ('acciaio', 0, 128), 'tipo': 'acciaio', 'riflesso': 60},
    {'nome': 'ala_sinistra_mensa', 'zona': 'base_ala_sinistra', 'vano': ('acciaio', 233, 0), 'tipo': 'acciaio',
     'riflesso': 60},
    {'nome': 'stanza_porta', 'zona': 'base_stanza', 'vano': ('acciaio', -325, 318), 'tipo': 'acciaio', 'riflesso': 0,
     'pezzo': 'pezzi/base/stanza/porta.png'},
    # il tubo di vetro delle due hall (l'ascensore): due ante di vetro, divise sul filo in mezzo
    {'nome': 'tubo_hall', 'zona': 'base_hall', 'tipo': 'tubo', 'pezzo': 'pezzi/base/hall/ascensore.png'},
    {'nome': 'tubo_sotto', 'zona': 'base_sotto', 'tipo': 'tubo', 'pezzo': 'pezzi/base/sotto/ascensore.png'},
]

# il tubo (Bru: "Quando andiamo verso il tubo, devono aprirsi le porte poi il personaggio entra si chiudono le porte e
# con un uscita come quella attuale fade in black, appari dall'altra parte dentro il tubo che apre la porta fa uscire il
# personaggio e richiude le porte"). Il vano fra i due montanti d'acciaio (x 980-1038), sotto l'anello di mezzo e sopra
# l'anello del fondo; le ante di vetro si dividono sul filo scuro (x 1009: la sinistra fino a li') e scorrono sotto i
# montanti. Il vetro e' un velo chiaro (VELO, alfa) sopra l'interno: chiuse, i pixel della mappa; aperte, l'interno senza
# il velo (piu' scuro e piu' netto). Coi fotogrammi del vano: quelli del riflesso dipinto sul pavimento (le ante riflesse
# scorrono con loro, il vano aperto riflesso un tono piu' scuro) e quelli del vetro da mettere sopra Lei quando e' dentro
# (l'anello di mezzo pieno, i fili delle ante pieni, il vetro velato: Lei dietro le ante chiuse si vede velata)
TUBO = {'x0': 980, 'x1': 1039, 'filo': 1009,
        # i fili delle ante (colonne che scorrono con loro): i due bordi chiari, il filo scuro di mezzo e i suoi chiari
        'fili': {980: 982, 981: 982, 1007: 1006, 1008: 1006, 1009: 1006, 1010: 1012, 1011: 1012, 1037: 1036, 1038: 1036},
        'rif': (980, 378, 1039, 431),           # il riflesso dipinto delle ante, fra le due fughe del pavimento
        'vetro': (969, 255, 1051, 371),         # il riquadro del vetro sopra Lei (l'anello, i montanti, il vano)
        'velo': (190, 214, 217), 'alfa': 0.25, 'scuro_rif': 0.85,
        'su': 304,                             # sopra: il vetro col suo lucido scorre tutto; sotto: il fondo resta
        'pavimento': 316,                      # da qui in giu' il fondo e' piano: gli altri colori sono del vetro
        # l'orlo del fondo del tubo (aperto, ridisegnato netto: nel ricalco e' rumoroso): un'ellisse misurata sui due
        # fili scuri del ricalco (306 e 309 in mezzo, 310 e 313 ai lati), il filo scuro, due righe chiare, il filo scuro
        'orlo': {'cx': 1008.5, 'y': 306, 'a': 40.0, 'b': 17.0},
        'vicino': [980, 340, 1040, 445],       # i piedi di Lei qui, girata verso il tubo: le ante si aprono
        'soglia': 366,                         # sopra questa riga Lei e' dentro il tubo
        'dentro': [1009, 346], 'fuori': [1009, 404]}


def ante_di(m, righe, tipo):
    A = maschera(righe, m.shape[:2])
    if tipo == 'acciaio':
        return [(A, -1)], None
    xs = [a for a, _ in righe.values()] + [b for _, b in righe.values()]
    centro = (min(xs) + max(xs)) // 2
    div = divisione(m, righe, centro)
    S = np.zeros(m.shape[:2], bool)
    for y, (a, b) in righe.items():
        S[y, a:div[y] + 1] = True
    return [(A & S, -1), (A & ~S, 1)], div


def tubo(p, m, prove):
    """le porte del tubo: i fotogrammi del vano, del riflesso e del vetro sopra Lei"""
    import pixel_puri as pp
    T = TUBO
    L = ricalco(p['zona'], m).astype(int).sum(2)
    x0, x1, filo = T['x0'], T['x1'], T['filo']
    alto, basso = {}, {}
    for x in range(x0, x1):
        # in alto: sotto il filo scuro dell'anello di mezzo; in basso: sopra il labbro chiaro dell'anello del fondo
        # (il primo filo scuro dal basso del vetro, poi fino a 3 righe scure-medie, poi fino a 3 righe chiare)
        alto[x] = int(np.argmin(L[266:283, x])) + 266 + 1
        c = L[:, x] // 3
        y = next(y for y in range(352, 369) if c[y] <= 100)
        k = 0
        while k < 3 and c[y - 1] < 160: y -= 1; k += 1
        k = 0
        while k < 3 and c[y - 1] >= 160: y -= 1; k += 1
        basso[x] = y - 1
    for x, da in T['fili'].items():      # i fili: il vano della colonna accanto
        alto[x], basso[x] = alto[da], basso[da]
    y0, y1 = min(alto.values()), max(basso.values()) + 1
    H, W = y1 - y0, x1 - x0
    A = np.zeros((H, W), bool)
    for x in range(x0, x1):
        A[alto[x] - y0:basso[x] - y0 + 1, x - x0] = True
    reg = m[y0:y1, x0:x1].astype(float)
    liscio = reg.copy()                 # senza i fili: l'interno visto dal vetro
    for x, da in T['fili'].items():
        liscio[:, x - x0] = reg[:, da - x0]
    filo_col = np.zeros(W, bool)
    for x in T['fili']: filo_col[x - x0] = True
    G, a = np.array(T['velo'], float), T['alfa']
    su = T['su'] - y0
    fondo = liscio.copy()                # sopra: l'interno e' il colore piu' comune della riga (il lucido e' del vetro)
    for r in range(su):
        v = reg[r][A[r]].astype(int)
        if not len(v): continue
        q, n = np.unique(v, axis=0, return_counts=True)
        fondo[r] = q[n.argmax()]
    # l'interno aperto dall'orlo in giu', ridisegnato: sopra l'orlo il vetro di fondo, l'orlo, il fondo piano
    O = T['orlo']
    def colore(v):
        q, n = np.unique(v.reshape(-1, 3).astype(int), axis=0, return_counts=True)
        return q[n.argmax()]
    vetro_fondo = colore(reg[su - 4:su][A[su - 4:su]])
    piano = colore(reg[T['pavimento'] - y0:][A[T['pavimento'] - y0:] & ~filo_col[None, :]])
    tavolozza = np.unique(reg[A].astype(int), axis=0)
    def tono(b):                         # il colore del vano piu' vicino a questa luce, del tono del fondo
        d = np.abs(tavolozza.sum(1) / 3 - b) + 0.2 * np.abs(tavolozza - piano).sum(1)
        return tavolozza[np.argmin(d)]
    scuro, chiaro = tono(126), tono(172)
    for x in range(x0, x1):
        yo = O['y'] + int(round(O['b'] * (1 - np.sqrt(max(0.0, 1 - ((x - O['cx']) / O['a']) ** 2)))))
        c = x - x0
        for y in range(T['su'], y1):
            r = y - y0
            if not A[r, c]: continue
            fondo[r, c] = (vetro_fondo if y < yo else scuro if y in (yo, yo + 3) else chiaro if y < yo + 3 else piano)
    # sul fondo piano quello che non e' il colore del fondo (i riflessi chiari e scuri sul vetro: nella hall di sotto
    # le macchie dei divani) e' del vetro: scorre con le ante, e sotto c'e' il fondo
    pr = T['pavimento'] - y0
    zona_f = A.copy(); zona_f[:pr] = False; zona_f &= ~filo_col[None, :]
    q, n = np.unique(reg[zona_f].astype(int), axis=0, return_counts=True)
    moda = q[n.argmax()]
    lucido = zona_f & (np.abs(reg - moda).sum(2) > 20)
    aperto = np.clip(np.round((fondo - a * G) / (1 - a)), 0, 255)       # l'interno senza il velo del vetro, coi toni della base
    aperto = pp.TONI[((pp.pesa(pp.lab(aperto))[:, :, None] - pp.PESI[None, None]) ** 2).sum(-1).argmin(-1)].astype(float)
    cols = np.arange(W) + x0
    ante = [(A & (cols <= filo)[None, :], -1), (A & (cols > filo)[None, :], 1)]
    larg = max(int(q.sum(1).max()) for q, _ in ante)
    # il riflesso
    rx0, ry0, rx1, ry1 = T['rif']
    rr = m[ry0:ry1, rx0:rx1].astype(float)
    rcols = np.arange(rx1 - rx0) + rx0
    rante = [((rcols <= filo)[None, :].repeat(ry1 - ry0, 0), -1), ((rcols > filo)[None, :].repeat(ry1 - ry0, 0), 1)]
    # il vetro sopra Lei
    vx0, vy0, vx1, vy1 = T['vetro']
    vreg = m[vy0:vy1, vx0:vx1]
    pieno = np.zeros((vy1 - vy0, vx1 - vx0), bool)      # l'anello di mezzo (e i montanti): sopra il vano
    for x in range(vx0, vx1):
        xa = min(max(x, x0), x1 - 1)
        pieno[:alto[xa] - vy0, x - vx0] = True
    fr, rf, vt = [], [], []
    for k in range(N):
        off = int(round(larg * facile(k / (N - 1))))
        f = aperto.copy()
        vv = np.zeros((vy1 - vy0, vx1 - vx0, 4), np.uint8)
        vv[pieno, :3] = vreg[pieno]; vv[pieno, 3] = 255
        for q, verso in ante:
            ay, ax = np.nonzero(q)
            nx = ax + verso * off
            ok = (nx >= 0) & (nx < W)
            ok[ok] &= A[ay[ok], nx[ok]]
            ay, ax, nx = ay[ok], ax[ok], nx[ok]
            fl = filo_col[ax] | (ay < su) | lucido[ay, ax]       # i fili, il lucido, in alto tutto: scorrono
            chiusa = np.where(lucido[..., None], fondo, liscio)       # il vetro sul fondo: il colore di chiusa, li'
            f[ay[~fl], nx[~fl]] = chiusa[ay[~fl], nx[~fl]]
            f[ay[fl], nx[fl]] = reg[ay[fl], ax[fl]]
            Y, X = ay + y0 - vy0, nx + x0 - vx0
            fi = filo_col[ax]                                          # sopra Lei: i fili pieni, il resto velo
            vv[Y[~fi], X[~fi], :3] = G.astype(np.uint8); vv[Y[~fi], X[~fi], 3] = int(round(a * 255))
            vv[Y[fi], X[fi], :3] = reg[ay[fi], ax[fi]]; vv[Y[fi], X[fi], 3] = 255
        im = np.zeros((H, W, 4), np.uint8)
        im[..., :3] = f; im[..., 3] = np.where(A, 255, 0)
        fr.append(im)
        k_ = (rr[:, :, None] == pp.TONI[None, None]).all(-1); k_ = np.where(k_.any(-1), k_.argmax(-1), 99)
        g = np.where(((k_ > 1) & (k_ < 11))[..., None], pp.TONI[np.clip(k_ - 1, 0, 10)], np.round(rr * T['scuro_rif'])).astype(float)
        for q, verso in rante:
            ay, ax = np.nonzero(q)
            nx = ax + verso * off
            ok = (nx >= 0) & (nx < rx1 - rx0)
            ok[ok] &= q[ay[ok], nx[ok]]
            g[ay[ok], nx[ok]] = rr[ay[ok], ax[ok]]
        ri = np.zeros(g.shape[:2] + (4,), np.uint8); ri[..., :3] = g; ri[..., 3] = 255
        rf.append(ri)
        vt.append(vv)
    assert (fr[0][..., :3][A] == m[y0:y1, x0:x1][A]).all(), 'vano chiuso diverso dalla mappa'
    assert (rf[0][..., :3] == m[ry0:ry1, rx0:rx1]).all(), 'riflesso chiuso diverso dalla mappa'
    nome = p['nome']
    Image.fromarray(np.concatenate(fr, axis=1)).save(os.path.join(CART, nome + '.png'))
    Image.fromarray(np.concatenate(rf, axis=1)).save(os.path.join(CART, nome + '_rif.png'))
    Image.fromarray(np.concatenate(vt, axis=1)).save(os.path.join(CART, nome + '_vetro.png'))
    voce = {'nome': nome, 'n': N, 'ms': MS, 'tubo': True, 'pezzo': p['pezzo'], 'x': x0, 'y': y0,
            'file': 'pezzi/base/porte/' + nome + '.png',
            'rif': {'x': rx0, 'y': ry0, 'file': 'pezzi/base/porte/' + nome + '_rif.png'},
            'vetro': {'x': vx0, 'y': vy0, 'file': 'pezzi/base/porte/' + nome + '_vetro.png'},
            'vicino': T['vicino'], 'soglia': T['soglia'], 'dentro': T['dentro'], 'fuori': T['fuori']}
    print(nome, p['zona'], 'vano x %d-%d y %d-%d' % (x0, x1 - 1, y0, y1 - 1), 'ante', [int(q.sum()) for q, _ in ante])
    if prove:
        os.makedirs(prove, exist_ok=True)
        k = 4
        bx0, by0 = vx0, vy0
        tiles = []
        for i in (0, 3, 6, 9):
            c = m[by0:ry1, bx0:vx1].copy()
            c[y0 - by0:y1 - by0, x0 - bx0:x1 - bx0][A] = fr[i][..., :3][A]
            c[ry0 - by0:ry1 - by0, rx0 - bx0:rx1 - bx0] = rf[i][..., :3]
            tiles.append(Image.fromarray(c))
        w, h = tiles[0].size
        o = Image.new('RGB', (len(tiles) * (w * k + 6), h * k), (255, 255, 255))
        for i, t in enumerate(tiles):
            o.paste(t.resize((w * k, h * k), Image.NEAREST), (i * (w * k + 6), 0))
        o.save(os.path.join(prove, nome + '.png'))
    return voce


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(CART, exist_ok=True)
    dati = {}
    for p in PORTE:
        m = np.asarray(Image.open(os.path.join(ART, p['zona'] + '.png')).convert('RGB'))
        if p['tipo'] == 'tubo':
            dati.setdefault(p['zona'], []).append(tubo(p, m, prove))
            continue
        v = p['vano']
        forma = ricalco(p['zona'], m)
        righe = righe_corridoi(forma) if v == 'corridoi' else righe_acciaio(v[1], v[2]) if v[0] == 'acciaio' \
            else vano_rilevato(forma, v)
        ante, div = ante_di(forma, righe, p['tipo'])
        sp = specchio_di(p['zona'], m.shape[:2])
        fr, (x0, y0), A = fotogrammi(m, sp, righe, ante, p['riflesso'], p.get('asse', 0))
        ys = sorted(righe)
        xa, xb = min(a for a, _ in righe.values()), max(b for _, b in righe.values())
        voce = {'nome': p['nome'], 'n': N, 'ms': MS}
        if 'pezzo' in p:
            # il pezzo intero (la cornice nel muro davanti) col vano trasparente; sotto, il pavimento di dietro
            pz = np.asarray(Image.open(os.path.join(ART, p['pezzo'])).convert('RGBA'))
            pj = [q for q in json.load(open(os.path.join(ART, p['zona'] + '_pezzi.json')))['pezzi'] if q[0] == p['pezzo']][0]
            px0, py0 = pj[1] - pj[3], pj[2] - pj[4]
            h, w = pz.shape[:2]
            larg = int(A.sum(1).max())
            pezzi = []
            for k in range(N):
                off = int(round(larg * facile(k / (N - 1))))
                q = pz.copy()
                ay, ax = np.nonzero(A[py0:py0 + h, px0:px0 + w])
                q[ay, ax, 3] = 0                                   # il vano: si vede dietro
                nx = ax - off
                ok = (nx >= 0) & (nx < w)
                ok[ok] &= A[py0 + ay[ok], px0 + nx[ok]]
                q[ay[ok], nx[ok]] = pz[ay[ok], ax[ok]]
                pezzi.append(q)
            assert (pezzi[0] == pz).all()
            Image.fromarray(np.concatenate(pezzi, axis=1)).save(os.path.join(CART, p['nome'] + '.png'))
            # dietro: il marmo della stanza dove c'e' il pavimento (ogni riga il colore piu' comune appena fuori dalla
            # porta, a sinistra e a destra), il nero sotto il bordo
            d = np.zeros((h, w, 4), np.uint8)
            for y in range(h):
                Y = py0 + y
                if not A[Y].any(): continue
                fuori = np.concatenate([m[Y, px0 - 24:px0 - 2], m[Y, px0 + w + 2:px0 + w + 24]])
                vals, cnt = np.unique(fuori.reshape(-1, 3), axis=0, return_counts=True)
                c = vals[cnt.argmax()]
                xs_ = np.nonzero(A[Y, px0:px0 + w])[0]
                d[y, xs_, :3] = c
                d[y, xs_, 3] = 255
            Image.fromarray(d).save(os.path.join(CART, p['nome'] + '_dietro.png'))
            voce.update({'x': int(px0), 'y': int(py0), 'pezzo': p['pezzo'], 'dietro': 'pezzi/base/porte/' + p['nome'] + '_dietro.png',
                         'vicino': [xa - 8, ys[0] - 50, xb + 9, ys[-1] + 4]})
        else:
            Image.fromarray(np.concatenate(fr, axis=1)).save(os.path.join(CART, p['nome'] + '.png'))
            # una porta nel muro di fondo si apre con Lei davanti (sotto); una nel muro davanti (la degenza) con Lei sopra
            # (Lei entra nel riquadro circa 100 px prima dell'uscita: alla velocita' solita la porta e' aperta quando
            # ci arriva)
            vic = [xa - 12, ys[0] - 90, xb + 13, ys[-1] + 1] if p.get('davanti') else [xa - 12, ys[-1] - 14, xb + 13, ys[-1] + 100]
            voce.update({'x': x0, 'y': y0, 'vicino': vic})
        voce['file'] = 'pezzi/base/porte/' + p['nome'] + '.png'
        dati.setdefault(p['zona'], []).append(voce)
        print(p['nome'], p['zona'], 'vano x %d-%d y %d-%d' % (xa, xb, ys[0], ys[-1]), 'ante', [int(a.sum()) for a, _ in ante],
              'divisione', (sorted(set(div.values()))[:3], sorted(set(div.values()))[-3:]) if div else '-')
        if prove:
            anteprima(m, fr, (x0, y0), A, ante, os.path.join(prove, p['nome']))
    with open(os.path.join(ART, 'porte.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/porte.py: non toccare a mano.', 'porte': dati}, f)


def anteprima(m, fr, xy, A, ante, out):
    """le ante colorate sul vano, e i fotogrammi 0, 3, 6, 9"""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    x0, y0 = xy
    h, w = fr[0].shape[:2]
    c = m[y0:y0 + h, x0:x0 + w].copy()
    for (a, _), col in zip(ante, ((255, 0, 255), (0, 200, 255))):
        s = a[y0:y0 + h, x0:x0 + w]
        c[s] = (c[s] * 0.5 + np.array(col) * 0.5).astype(np.uint8)
    k = 3
    tiles = [Image.fromarray(c)] + [Image.fromarray(fr[i][..., :3] * (fr[i][..., 3:] > 0) + m[y0:y0 + h, x0:x0 + w] * (fr[i][..., 3:] == 0))
                                     for i in (0, 3, 6, 9)]
    o = Image.new('RGB', (len(tiles) * (w * k + 6), h * k), (255, 255, 255))
    for i, t in enumerate(tiles):
        o.paste(t.resize((w * k, h * k), Image.NEAREST), (i * (w * k + 6), 0))
    o.save(out + '.png')


if __name__ == '__main__':
    main()
