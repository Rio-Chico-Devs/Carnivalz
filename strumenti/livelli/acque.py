"""L'acqua trasparente col letto del fiume visibile e le sponde di sabbia (Bru, col disegno 142 di un altro autore, da cui
si prende solo la tecnica: "un letto del fiume visibile e l'acqua sopra trasparente con una tonalita' sul blu ...
aggiungendo anche leggere sponde sabbiose sempre intorno al fiume"; poi: "riduci il numero di ninfee, alcune finiscono
sotto la sponda e sono troppe, i sassi devono avere un contorno verde acqua se sull'acqua").

  - il letto: sabbia vicino alle rive, ghiaia piu' in la', sassi a gruppi, massi dove e' fondo e sassolini sparsi
    (ognuno con la luce in alto a sinistra e l'ombra sul letto in basso a destra); i granelli a gruppetti, mai pixel
    sparsi;
  - l'acqua sopra: cinque fasce di profondita' (quanto si e' lontani dalla riva, coi bordi mossi), ognuna una tinta
    che lascia vedere il letto tanto meno quanto e' piu' fonda: colore = letto * assorbimento * (1 - alfa) + acqua *
    alfa. Cinque fasce per quattro livelli del letto fanno venti colori, a fasce nette, senza sfumature ne' scacchiera.
    Sotto la riva di la' (quella in alto) una fascia piu' scura: la sua ombra;
  - alla riva una riga di schiuma rotta; i sassi che toccano l'acqua col contorno verde acqua dove la toccano;
  - le sponde di sabbia: il prato vicino alla riva (5-11 pixel, a bordo mosso; anche dietro i sassi della sponda),
    coi suoi gradini d'ombra; sul filo la sabbia bagnata, piu' scura. Sulla sabbia niente fiori e niente erba ai passi.
    Nell'acqua ferma (l'albero) invece le sponde nuove (sponda()): spiagge a tratti coi capi tondi a quadretti, in
    mezzo l'erba fino all'acqua, coi fili che sporgono, le ombre in basso a destra e il filo bagnato chiaro;
  - le luci sul fondo (caustiche): sull'acqua bassa i bordi delle celle di Worley, mossi dal rumore, linee chiare di un
    pixel che si spostano piano. Nella pagina le fa il disegno dell'acqua del ruscello (stessa formula: luci());
    nelle mappe non ci sono (l'acqua ferma dell'albero ha il letto e le fasce, senza luci).
  - le ninfee del ruscello: due gruppi invece di tre, ognuno ridotto (le foglie di dietro tolte: quelle davanti
    restano intere), messi dove non toccano la riva. Non sono nella mappa: sono pezzi a parte (ninfee_cullate) che la
    pagina disegna sopra l'acqua e culla piano, un pixel in qua e in la'.

  python3 strumenti/livelli/acque.py ninfee      le ninfee ridotte (pezzi/ruscello/ninfee_*_poche.png)
  python3 strumenti/livelli/acque.py ruscello    la mappa del ruscello con l'acqua nuova (dalla mappa del commit
                                                 BASE_RUSCELLO), la sabbia, le ninfee cullate; e il prato e i fiori
                                                 della zona (con le ombre nuove: ombre_ruscello.py)
  L'albero (acqua ferma): lo fa ombre_cose.py alla fine delle ombre (statica()).
"""
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ombre_nette as on           # noqa: E402

REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LIV = os.path.join(REPO, 'art', 'livelli')
NUOVI = os.path.join(LIV, 'pezzi', 'ruscello')
BASE_RUSCELLO = 'e91e689'          # la mappa del ruscello com'era prima dell'acqua nuova

# ---------------------------------------------------------------- i colori
LETTO = np.array([(236, 224, 180), (210, 192, 150), (170, 156, 126), (104, 96, 100)], float)   # chiaro .. scuro
ACQUA = np.array([(120, 230, 222), (88, 210, 220), (60, 182, 212), (42, 152, 200), (34, 124, 186)], float)
ALFA = np.array([0.42, 0.52, 0.60, 0.66, 0.72])                 # quanto copre l'acqua, fascia per fascia
ASS = np.array([0.74, 0.94, 1.0])                                # il rosso se ne va prima
PAL = np.rint(LETTO[None] * ASS * (1 - ALFA[:, None, None]) + ACQUA[:, None] * ALFA[:, None, None]).astype(int)
LUCI = np.array([(212, 255, 242), (184, 246, 236)])              # le luci sul fondo, nelle due fasce basse
SCHIUMA = np.array((200, 246, 236))
VERDE_ACQUA = np.array((104, 210, 182))                          # il contorno dei sassi dove toccano l'acqua
SABBIA = np.array([(92, 88, 92), (140, 126, 108), (186, 164, 124), (218, 198, 146), (236, 222, 170)])  # come il prato
# dove salta il pesciolino (Bru, foto 143: "perfettamente centrale nella conca d'acqua di fianco alle ninfee"): il
# mezzo dello stagno a sinistra delle ninfee, a 35 pixel dalla riva
PESCE = (366, 312)
SOGLIE = (4, 9, 16, 26)            # i bordi delle fasce (pixel dalla riva)
PASSO_LUCI, ONDA_LUCI, VEL_LUCI = 15, 9, 0.8      # le celle delle luci, quanto le storce il rumore, quanto vanno
# le ninfee
NINFEE_VECCHIE = [('ninfee_loto', 444, 346), ('ninfee_fiori', 340, 354), ('ninfee_fiori', 140, 588)]
TOGLI = {                          # le foglie di dietro da togliere: un punto dentro ognuna (nel disegno del gruppo)
    'ninfee_loto': [(28, 15), (14, 44), (84, 73), (90, 35), (95, 56)],
    'ninfee_fiori': [(30, 8), (10, 47), (8, 58), (19, 73), (48, 78), (87, 37), (84, 50), (26, 31)],
}


# ---------------------------------------------------------------- misure
def _passo(m, k):
    """un passo di allargamento (a ottagono: a croce e intero a passi alterni)"""
    p = np.pad(m, 1)
    n = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    if k % 2 == 0:
        n |= p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
    return n


def distanza(dentro, fino):
    """per ogni pixel dentro: a quanti passi (a ottagono) c'e' il fuori; 0 sul bordo, al piu' fino"""
    dist = np.where(dentro, fino, 0)
    fuori = ~dentro
    for k in range(1, fino + 1):
        fuori = _passo(fuori, k)
        dist[dentro & fuori & (dist == fino)] = k - 1
    return dist


def corsa_su(m):
    """per ogni pixel vero, quanti veri di fila ci sono sopra di lui, lui compreso"""
    d = np.zeros(m.shape, int)
    run = np.zeros(m.shape[1], int)
    for y in range(m.shape[0]):
        run = np.where(m[y], run + 1, 0)
        d[y] = run
    return d


def h32(a):
    """lo stesso miscuglio di numeri della pagina (modello.html, h32)"""
    a = np.asarray(a, np.uint64) & 0xFFFFFFFF
    a = ((a ^ 61) ^ (a >> 16)) & 0xFFFFFFFF
    a = (a + (a << 3)) & 0xFFFFFFFF
    a = (a ^ (a >> 4)) & 0xFFFFFFFF
    a = (a * 0x27d4eb2d) & 0xFFFFFFFF
    return (a ^ (a >> 15)) & 0xFFFFFFFF


def rnd(k, m, j):
    k, m, j = (np.asarray(v, np.int64) for v in (k, m, j))
    x = ((k * 73856093) & 0xFFFFFFFF) ^ ((m * 19349663) & 0xFFFFFFFF) ^ ((j * 83492791) & 0xFFFFFFFF)
    return h32(x) / 4294967296.0


# ---------------------------------------------------------------- l'acqua
def acqua(acq, seme=142, ripida=None, pendenza=None):
    """il letto e l'acqua sopra: le fasce, i livelli del letto, i colori fermi (con la schiuma alla riva), e per le luci
    della pagina: dove ci sono (1 fascia 0, 2 fascia 1, 0 niente) e il rumore che le storce (wx, wy, 0..1). 'ripida':
    le rive a picco (una parete che scende nell'acqua): li' l'acqua e' subito fonda, non c'e' la spiaggia bassa"""
    H, W = acq.shape
    rng = np.random.default_rng(seme)
    prof = distanza(acq if ripida is None else acq | ripida, 40)
    rumore = _prato.liscio(H, W, 18, 14, seme + 1)
    rumore2 = _prato.liscio(H, W, 7, 6, seme + 2)
    pp = (prof if pendenza is None else prof * pendenza) + (rumore - 0.5) * 6
    fascia = np.digitize(pp, SOGLIE)
    fascia = np.where(acq & (corsa_su(acq) <= 3), np.minimum(fascia + 1, 4), fascia)   # l'ombra della riva di la'
    # il letto: 0 chiaro, 1 sabbia, 2 ghiaia e limo, 3 scuro
    liv = np.where(pp < 9 + rumore2 * 6, 1, 2)
    liv = np.where((pp > 20) & (rumore2 > 0.62), 3, liv)
    gr = _prato.liscio(H, W, 3, 3, seme + 3)
    liv = np.where((liv == 1) & (gr > 0.80), 0, liv)
    liv = np.where((liv == 2) & (gr < 0.16), 3, liv)
    liv = np.where((liv == 2) & (gr > 0.86), 1, liv)

    def sasso(cy, cx, r):
        ry = r * rng.uniform(0.6, 0.85)
        y0, y1, x0, x1 = int(cy - ry - 3), int(cy + ry + 4), int(cx - r - 3), int(cx + r + 4)
        if y0 < 0 or x0 < 0 or y1 > H or x1 > W or prof[cy, cx] < r + 2:
            return
        Y, X = np.mgrid[y0:y1, x0:x1]
        e = ((X - cx) / r) ** 2 + ((Y - cy) / ry) ** 2
        sub = liv[y0:y1, x0:x1]
        sub[(((X - cx - 1.5) / r) ** 2 + ((Y - cy - 1.2) / ry) ** 2 <= 1) & (e > 1)] = 3     # l'ombra sul letto
        corpo = e <= 1
        luce = corpo & (((X - cx + r * 0.35) / (r * 0.7)) ** 2 + ((Y - cy + ry * 0.35) / (ry * 0.7)) ** 2 <= 1)
        scuro = corpo & ((X - cx) + (Y - cy) * 1.3 > r * 0.45)
        sub[corpo] = 1
        sub[luce] = 0
        sub[scuro & ~luce] = 2

    ys, xs = np.nonzero(acq & (prof >= 6))
    if len(ys):
        quanti = max(1, int(len(ys) / 1500))
        for _ in range(quanti):                                  # i gruppi
            i = rng.integers(len(ys))
            for _k in range(int(rng.integers(2, 6))):
                sasso(int(ys[i] + rng.normal(0, 5)), int(xs[i] + rng.normal(0, 7)), rng.uniform(2.0, 4.5))
        ys2, xs2 = np.nonzero(acq & (prof >= 14))
        for _ in range(int(len(ys2) / 2600)):                    # i massi nel fondo
            i = rng.integers(len(ys2))
            sasso(int(ys2[i]), int(xs2[i]), rng.uniform(6.0, 9.5))
        for _ in range(int(len(ys) / 600)):                      # i sassolini sparsi
            i = rng.integers(len(ys))
            sasso(int(ys[i]), int(xs[i]), rng.uniform(1.4, 2.2))
    colore = PAL[np.clip(fascia, 0, 4), liv]
    schiuma = acq & (prof == 0) & (rumore2 > 0.35)
    colore[schiuma] = SCHIUMA
    rumore3 = _prato.liscio(H, W, 9, 9, seme + 4)
    luci = np.where(acq & (fascia <= 1) & (rumore3 > 0.42) & ~schiuma, fascia + 1, 0)
    return dict(prof=prof, fascia=fascia, liv=liv, colore=colore, schiuma=schiuma, luci=luci,
                wx=_prato.liscio(H, W, 12, 12, seme + 5), wy=_prato.liscio(H, W, 12, 12, seme + 6))


def luci(A, t, box=None):
    """le luci sul fondo al tempo t (secondi): dove sono accese (come le fa la pagina)"""
    H, W = A['luci'].shape
    y0, x0, y1, x1 = box if box else (0, 0, H, W)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
    tt = t * VEL_LUCI
    Xw = X + (A['wx'][y0:y1, x0:x1] - 0.5) * ONDA_LUCI + 2.0 * np.cos(tt + Y / 19.0)
    Yw = Y + (A['wy'][y0:y1, x0:x1] - 0.5) * ONDA_LUCI + 2.0 * np.sin(tt + X / 23.0)
    cx0, cy0 = np.floor(Xw / PASSO_LUCI).astype(int), np.floor(Yw / PASSO_LUCI).astype(int)
    f1 = np.full(X.shape, 1e9)
    f2 = np.full(X.shape, 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = cx0 + dx, cy0 + dy
            fa = rnd(cx, cy, 1) * 6.283
            px = (cx + 0.5 + 0.35 * np.cos(fa * 1.3 + tt) + (rnd(cx, cy, 2) - 0.5) * 0.6) * PASSO_LUCI
            py = (cy + 0.5 + 0.35 * np.sin(fa + tt) + (rnd(cx, cy, 3) - 0.5) * 0.6) * PASSO_LUCI
            d = np.hypot(Xw - px, Yw - py)
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            f1 = np.minimum(f1, d)
    return ((f2 - f1) < 0.9) & (A['luci'][y0:y1, x0:x1] > 0)


# ---------------------------------------------------------------- la sabbia e i sassi
def sabbia(img, acq, zona, escludi=None, seme=143):
    """le sponde di sabbia sul prato vicino alla riva (l'acqua e, attaccati, i sassi e le pareti della sponda), coi
    gradini d'ombra del prato (quanto la mappa e' piu' scura del prato rifatto); torna dove"""
    H, W = acq.shape
    R = on.prato_rifatto(zona, H)
    kC, kR = on._indici(img), on._indici(R)
    prato = kC >= 0
    per_riva = ~prato & ~acq if escludi is None else ~prato & ~acq & ~escludi
    riva = acq.copy()
    for k in range(1, 15):
        riva |= _passo(riva, k) & per_riva
    d = distanza(~riva, 14)
    largo = 5 + _prato.liscio(H, W, 18, 14, seme) * 6
    dove = prato & ~riva & (d < largo)
    ombra = np.where(kR >= kC, kR - kC, 0)
    gs = _prato.liscio(H, W, 3, 3, seme + 1)
    grana = np.where(gs > 0.80, 4, np.where(gs < 0.17, 2, 3))
    grana = np.where(d == 0, 2, grana)                           # sul filo: bagnata
    img[dove] = SABBIA[np.clip(grana - ombra, 0, 4)[dove]]
    return dove


def verde_acqua(img, acq, sassi, posato=None, escludi=None):
    """il contorno verde acqua dei sassi dove toccano l'acqua: l'anello dei sassi nell'acqua (i pixel che toccano
    l'acqua libera, non il sasso ne' le ninfee) e i sassi e le pareti della sponda sul filo dell'acqua"""
    libera = acq & ~sassi & (np.zeros(acq.shape, bool) if posato is None else ~posato)
    p = np.pad(libera, 1)
    tocca = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    kC = on._indici(img)
    sab = np.zeros(acq.shape, bool)
    for c in SABBIA:
        sab |= np.all(img == c, -1)
    dove = (sassi & tocca) | (~acq & tocca & (kC < 0) & ~sab)
    if escludi is not None:
        dove &= ~escludi
    img[dove] = VERDE_ACQUA
    return dove


# ---------------------------------------------------------------- le sponde dell'acqua ferma (l'albero)
# Bru: "lavorare sulle sponde per farle blendare meglio con il resto". La striscia di sabbia tutta uguale attorno
# all'acqua faceva da cornice: ora le spiagge sono a tratti (dritti, di PASSO pixel lungo la riva, coi capi tondi a
# quadretti come i cerchi in pixel art) e in mezzo l'erba arriva all'acqua. Il bordo dell'erba ha le gobbe dei fili
# che sporgono (basse, a file dritte); i lati che guardano giu' e a destra sono in ombra e la buttano sulla sabbia e
# sull'acqua (la luce viene da in alto a sinistra), quelli che guardano su e a sinistra sull'acqua prendono la luce.
# Sul filo dell'acqua la sabbia bagnata luccica (chiara, come la schiuma accanto), e qualche sassolino.
SPONDA = dict(passo=8, scala=4, larga=(6, 20), soglia=0.45, bordo=24, sassi=0.006, dolce=0.55, ripida=1.5, sfuma=8,
              seme=163)
GOBBE = [(1, 1), (1, 2, 1), (1, 1, 1), (1, 2, 2, 1), (1, 1, 2, 1), (1, 2, 1, 1), (1, 1, 1, 1)]   # quanto sporgono
SENZA_GOBBE = {'albero': [(1080, 150, 1180, 300)]}   # il labbro della cascata: il fiume resta largo quanto e'
# le rive ripide coi ciottoli muschiosi di Bru (terreni/ciottoli_radenna.png, gli stessi delle sponde del ruscello): dove
# non c'e' spiaggia, una fascia larga a tratti (larga: da, a) lungo l'acqua; verso il prato il muschio lascia il posto
# all'erba; i sassi sporgono nell'acqua di qualche pixel (sporge), ma solo da una riga in giu' (da_y: non sul fiume)
CIOTTOLI = {'albero': dict(larga=(10, 18), sporge=4, da_y=290, seme=9, fuori=1.0)}
# le rive come gli esempi "perfetti" di Bru (due immagini di un altro autore: se ne prende solo la tecnica): un orlo
# continuo di sassi tondi lungo l'acqua, a cavallo della riva (un po' sulla terra, un po' nell'acqua), le fessure scure
# fra l'uno e l'altro, qualche sasso di seconda fila verso il prato, l'erba che ci ricade sopra; dove toccano l'acqua il
# contorno verde acqua (verde_acqua); nell'acqua bassa vicino all'orlo qualche sasso sommerso che si intravede. Niente
# spiagge. I sassi sono nostri: tondi un po' storti, coi colori della parete (PIETRA_ORLO), luce in alto a sinistra
ORLO = {'albero': dict(rx=(8.0, 13.0), ry=(0.62, 0.78), passo=0.74, seconda=0.9, file2=(7, 13), sommersi=0.55,
                       sotto_rx=(2.5, 5.5), sotto_d=(3, 12), da_y=290, pendenza=1.0, seme=21, fondo=11, muschio=0.3,
                       asciutti=0.25, ciuffi=0.75)}
# i ciuffi d'erba che ricadono sull'orlo: piu' lunghi delle gobbe sulla sabbia
CIUFFI_ORLO = [(1, 2, 1), (1, 2, 3, 2, 1), (2, 3, 2), (1, 3, 2, 1), (1, 2, 2, 1), (2, 4, 3, 1), (1, 3, 1), (1, 3, 4, 2),
               (2, 4, 5, 3, 1), (1, 4, 2)]
PIETRA_ORLO = np.array([(222, 223, 216), (191, 192, 186), (161, 162, 156), (124, 134, 122), (73, 106, 104),
                        (55, 60, 82), (93, 155, 85), (133, 194, 100)])     # gli ultimi due: il muschio (verdi del prato)


def _sposta(m, dy, dx):
    """m spostata di (dy, dx): il pixel (y, x) prende m[y - dy, x - dx]"""
    out = np.zeros_like(m)
    H, W = m.shape
    out[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = \
        m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    return out


def _entro(m, r):
    """i pixel a distanza (vera, tonda) non piu' di r da m"""
    k = int(r)
    out = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            if 0 < dy * dy + dx * dx <= r * r:
                out |= _sposta(m, dy, dx)
    return out


def _apri(m):
    """via i pezzetti dove non sta un quadrato di 3 (apertura)"""
    stretto = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            stretto &= _sposta(m, dy, dx)
    return _entro(stretto, 1.5) & m


def _ricostruisci(seme, m):
    """le parti di m che toccano il seme, intere"""
    r = seme & m
    while True:
        r2 = _entro(r, 1) & m
        if (r2 == r).all():
            return r
        r = r2


def _corse(M, verticale):
    """le file dritte di pixel veri di M: (colonna, da, a) lungo y se verticale, (riga, da, a) lungo x se no"""
    out = []
    A = M if verticale else M.T
    for f in np.nonzero(A.any(0))[0]:
        idx = np.nonzero(A[:, f])[0]
        rotte = np.nonzero(np.diff(idx) > 1)[0]
        for a, b in zip(np.r_[0, rotte + 1], np.r_[rotte, len(idx) - 1]):
            out.append((int(f), int(idx[a]), int(idx[b]) + 1))
    return out


def _dischi(semi, raggi, rmax):
    """l'unione dei dischi (a pixel) coi centri nei semi, ognuno col suo raggio"""
    ys, xs = np.nonzero(semi)
    H, W = semi.shape
    y0, y1, x0, x1 = max(0, ys.min() - rmax), min(H, ys.max() + rmax + 1), max(0, xs.min() - rmax), min(W, xs.max() + rmax + 1)
    s, r2 = semi[y0:y1, x0:x1], raggi[y0:y1, x0:x1] ** 2
    acc = np.zeros(s.shape, bool)
    for dy in range(-rmax, rmax + 1):
        for dx in range(-rmax, rmax + 1):
            q = dy * dy + dx * dx
            if q <= rmax * rmax:
                acc |= _sposta(s & (r2 > q + 0.3), dy, dx)
    out = np.zeros((H, W), bool)
    out[y0:y1, x0:x1] = acc
    return out


def _spiagge(img, acq, zona, escludi=None, seme=143):
    """dove vanno le spiagge (prima di dipingere): il prato (coi puntini), i suoi gradini, la riva, la terra, la sabbia"""
    H, W = acq.shape
    P, (lmin, lmax), so = SPONDA['passo'], SPONDA['larga'], SPONDA['soglia']
    R = on.prato_rifatto(zona, H)
    kC, kR = on._indici(img), on._indici(R)
    # i puntini che non sono erba (fiorellini, scaglie) contano come prato, non come sassi della riva
    altro = (kC < 0) & ~acq
    grossi = _ricostruisci(_apri(altro), altro)
    puntini = altro & ~grossi
    prato = (kC >= 0) | puntini
    k0 = np.where(puntini, np.maximum(kR, 0), kC)
    per_riva = grossi if escludi is None else grossi & ~escludi
    riva = acq.copy()
    for k in range(1, 15):
        riva |= _passo(riva, k) & per_riva
    terra = prato & ~riva
    # le spiagge: la larghezza a tratti di P pixel lungo la riva (a gradini di 2); dove il rumore e' basso niente
    lw = _prato.liscio(H // P + 2, W // P + 2, SPONDA['scala'], SPONDA['scala'], seme)
    lw = (lw - lw.min()) / max(1e-6, lw.max() - lw.min())
    Bc = np.where(lw < so, 0, lmin + 2 * np.floor((lw - so) / (1 - so) * ((lmax - lmin) / 2.0 + 0.999)))
    semi = terra & _entro(riva, 1.5)
    ys, xs = np.nonzero(semi)
    rs = np.zeros((H, W))
    rs[ys, xs] = Bc[ys // P, xs // P]
    # ai bordi della mappa sempre la spiaggia: la riva continua nella scena accanto
    b = SPONDA['bordo']
    yy, xx = np.mgrid[0:H, 0:W]
    ai_bordi = semi & ((yy < b) | (yy >= H - b) | (xx < b) | (xx >= W - b)) & (rs == 0)
    rs[ai_bordi] = lmin + 2
    sab = _dischi(semi, rs, int(lmax)) & terra
    if zona in ORLO:
        sab[ORLO[zona]['da_y']:] = False        # da qui in giu' la riva e' l'orlo di sassi (sopra restano le spiaggette)
    return dict(prato=prato, k0=k0, kR=kR, riva=riva, terra=terra, sab=sab)


def _sfuma(a, r):
    """la media su un quadrato di lato 2r+1 (due volte: morbida)"""
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode='edge'), axis=ax)
            a = ((c[2 * r + 1:] - c[:-2 * r - 1]) if ax == 0 else (c[:, 2 * r + 1:] - c[:, :-2 * r - 1])) / (2 * r + 1)
    return a


def pendenza(acq, sp_):
    """quanto in fretta si fa fonda l'acqua allontanandosi dalla riva (per acqua()): davanti alla sabbia piano (la
    spiaggia continua sotto l'acqua bassa), davanti all'erba presto (la riva scende ripida); sfumata lungo la riva"""
    sab = sp_['sab']
    erba = sp_['terra'] & ~sab
    roccia = sp_['riva'] & ~acq                    # i sassi e la parete: ripidi anche loro
    ds, dg, dr = distanza(~sab, 40), distanza(~erba, 40), distanza(~roccia, 40)
    k = np.where((ds <= dg) & (ds < dr), SPONDA['dolce'], SPONDA['ripida']).astype(float)
    return _sfuma(k, SPONDA['sfuma'])


def sponda(img, acq, zona, A, escludi=None, seme=143, sp_=None):
    """le sponde dell'acqua ferma (sopra): spiagge a tratti, il bordo dell'erba con le gobbe e le ombre, l'ombra della
    riva sull'acqua; A e' l'acqua (acqua()); torna dove e' sabbia"""
    H, W = acq.shape
    sp_ = sp_ or _spiagge(img, acq, zona, escludi, seme)
    prato, k0, kR, riva, terra, sab = (sp_[k] for k in ('prato', 'k0', 'kR', 'riva', 'terra', 'sab'))
    sab = sab.copy()
    lontano = ~_entro(riva, 2.5)
    # --- i ciottoli della riva ripida (dove non c'e' spiaggia): una fascia a tratti lungo l'acqua, coi sassi che sporgono
    cio = np.zeros((H, W), bool)
    sporge = np.zeros((H, W), bool)
    col_orlo = None
    if zona in ORLO:
        cio, sporge, col_orlo, sotto = _orlo(acq, terra, riva, zona, seme)
    elif zona in CIOTTOLI:
        import ruscello_radenna as rr_
        cf = CIOTTOLI[zona]
        P = SPONDA['passo']
        lw = _prato.liscio(H // P + 2, W // P + 2, 4, 4, seme + cf['seme'])
        lw = (lw - lw.min()) / max(1e-6, lw.max() - lw.min())
        Wc = cf['larga'][0] + np.floor(lw * (cf['larga'][1] - cf['larga'][0] + 0.999))
        semi_c = terra & _entro(riva, 1.5) & ~sab
        ys, xs = np.nonzero(semi_c)
        rc = np.zeros((H, W))
        rc[ys, xs] = Wc[ys // P, xs // P]
        cio = _dischi(semi_c, rc, int(cf['larga'][1])) & terra & ~sab
        Tc = np.asarray(Image.open(os.path.join(LIV, 'terreni', 'ciottoli_radenna.png')).convert('RGB')).astype(int)
        mus_t = rr_._verde(Tc.astype(float))
        yy, xx = np.mgrid[0:H, 0:W]
        tex, mus = Tc[yy % Tc.shape[0], xx % Tc.shape[1]], mus_t[yy % Tc.shape[0], xx % Tc.shape[1]]
        # i sassi interi (Bru li ha disegnati uno per uno): ogni pixel di sasso sa dov'e' il mezzo del suo sasso; un sasso
        # c'e' tutto se il suo mezzo cade nella fascia (o nell'acqua a un pixel o due: sporge), se no non c'e' per niente
        cy_t, cx_t, sasso_t = _mezzi_sassi(Tc, mus_t)
        ty, tx = yy % Tc.shape[0], xx % Tc.shape[1]
        my = np.clip(yy - ty + cy_t[ty, tx], 0, H - 1)
        mx = np.clip(xx - tx + cx_t[ty, tx], 0, W - 1)
        dacq = distanza(~riva, 16)                       # sulla terra: quanto lontano dall'acqua
        dent = distanza(acq, 16)                         # nell'acqua: quanto dentro
        rmax = np.zeros((H, W))
        for r in range(cf['larga'][0], cf['larga'][1] + 1):
            rmax = np.where(_dischi(semi_c & (rc == r), rc, r) & (rmax == 0), r, rmax)
        banda = _dischi(semi_c, rc, int(cf['larga'][1])) & ~sab
        niente_s = np.zeros((H, W), bool)
        for (a0, b0, a1, b1) in SENZA_GOBBE.get(zona, []):
            niente_s[b0:b1, a0:a1] = True
        mezzo_ok = (banda[my, mx] & terra[my, mx] & (dacq[my, mx] < np.maximum(rmax[my, mx], 1) * cf['fuori'])) | \
                   (acq[my, mx] & (dent[my, mx] < cf['sporge']) & _entro(banda, 2)[my, mx])
        sasso = sasso_t[ty, tx] & mezzo_ok & ~sab & ~niente_s & (terra | (acq & (yy >= cf['da_y'])))
        # il muschio fra i sassi, dove la fascia e' vicina all'acqua; piu' in la' il prato
        muschio = ~sasso_t[ty, tx] & banda & terra & (dacq < np.maximum(rmax, 1) * cf['fuori'] * 0.8)
        cio = (sasso & terra) | muschio
        sporge = sasso & acq
        tav_c = np.unique(Tc.reshape(-1, 3), axis=0)
    # --- le gobbe dei fili d'erba sul bordo: sulla sabbia, sui ciottoli e sull'acqua (non sotto: li' la riva e' alta)
    erba = prato & ~sab & ~cio
    niente = np.zeros((H, W), bool)
    for (a0, b0, a1, b1) in SENZA_GOBBE.get(zona, []):
        niente[b0:b1, a0:a1] = True
    gobba, punta = np.zeros((H, W), bool), np.zeros((H, W), bool)
    gk = np.full((H, W), -1)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        for su_acqua in (False, True):
            if su_acqua and dy == 1:
                continue
            T = (acq & ~niente & ~sporge) if su_acqua else ((sab | cio) & lontano)
            for f, a, b_ in _corse(erba & _sposta(T, -dy, -dx), dy == 0):
                rng = np.random.default_rng(seme * 7 + f * 7919 + a * 104729 + (dy + 2) * 13 + dx)
                v = a + int(rng.integers(0, 3))
                while v < b_:
                    v += int(rng.integers(1, 4)) if (col_orlo is not None and not su_acqua) else int(rng.integers(2, 6))
                    gg = CIUFFI_ORLO if (col_orlo is not None and not su_acqua) else GOBBE
                    t = gg[int(rng.integers(len(gg)))]
                    if v + len(t) > b_:
                        break
                    celle = []
                    for i, dep in enumerate(t):
                        y, x = (v + i, f) if dy == 0 else (f, v + i)
                        celle += [(y + dy * u, x + dx * u, u == dep, k0[y, x]) for u in range(1, dep + 1)]
                    if gg is CIUFFI_ORLO:
                        # sull'orlo il ciuffo ricade sui sassi fin dove ci sono (si ferma al primo pixel d'altro)
                        tenute = []
                        for i, dep in enumerate(t):
                            y, x = (v + i, f) if dy == 0 else (f, v + i)
                            for u in range(1, dep + 1):
                                cy, cx = y + dy * u, x + dx * u
                                if not (0 <= cy < H and 0 <= cx < W and cio[cy, cx]):
                                    break
                                tenute.append((cy, cx, u == dep or not (0 <= cy + dy < H and 0 <= cx + dx < W and
                                                                        cio[cy + dy, cx + dx]), k0[y, x]))
                        for cy, cx, pu, kb in tenute:
                            gobba[cy, cx], punta[cy, cx], gk[cy, cx] = True, pu, kb
                    elif all(0 <= cy < H and 0 <= cx < W and T[cy, cx] for cy, cx, _, _ in celle):
                        for cy, cx, pu, kb in celle:
                            gobba[cy, cx], punta[cy, cx], gk[cy, cx] = True, pu, kb
                    v += len(t)
    if col_orlo is not None:
        # sull'orlo il bordo dell'erba e' tutto a pezzetti (i sassi sono tondi): i ciuffi partono da ogni pixel del
        # bordo (non dalle file dritte) e ricadono sui sassi fin dove ci sono
        rng2 = np.random.default_rng(seme + 77)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ys, xs = np.nonzero(erba & _sposta(cio & lontano, -dy, -dx))
            for y, x in zip(ys, xs):
                if rng2.random() > ORLO[zona]['ciuffi']:
                    continue
                t = CIUFFI_ORLO[int(rng2.integers(len(CIUFFI_ORLO)))]
                for i, dep in enumerate(t):
                    o = i - len(t) // 2
                    by, bx = (y + o, x) if dy == 0 else (y, x + o)
                    for u in range(1, dep + 1):
                        cy, cx = by + dy * u, bx + dx * u
                        if not (0 <= cy < H and 0 <= cx < W and cio[cy, cx]):
                            break
                        gobba[cy, cx], gk[cy, cx] = True, k0[y, x]
                        punta[cy, cx] = u == dep
    sab &= ~gobba
    cio &= ~gobba
    out = img.copy()
    # --- l'erba: i lati che guardano giu' e a destra in ombra, le punte e i lati sull'acqua in alto e a sinistra chiari
    libera = acq & ~gobba & ~sporge
    tutta = (prato & ~sab & ~cio) | gobba
    k = np.where(gobba, gk, k0)
    giu = sab | cio | libera
    scuro = tutta & (_sposta(giu, -1, 0) | _sposta(giu, 0, -1))
    if col_orlo is not None:
        # sull'orlo i ciuffi sono fili d'erba alla luce sopra i sassi: il colore dell'erba, chiari in punta (l'ombra la
        # fanno sul sasso, sotto e a destra)
        scuro &= ~gobba
    chiaro = tutta & ~scuro & (punta | _sposta(libera, 1, 0) | _sposta(libera, 0, 1))
    kk = np.where(scuro, np.maximum(k - 1, 0), np.where(chiaro, np.minimum(k + 1, 4), k))
    m = tutta & (kk >= 0)
    out[m] = on.RAMPA[kk[m]]
    # l'ombra della riva d'erba sull'acqua: a destra e sotto, la fascia dopo
    om_acq = libera & (_sposta(tutta, 0, 1) | _sposta(tutta, 1, 0) | _sposta(tutta, 1, 1))
    out[om_acq] = PAL[np.minimum(A['fascia'] + 1, 4)[om_acq], A['liv'][om_acq]]
    # --- la sabbia: le ombre larghe del prato (un gradino), il filo bagnato chiaro, l'ombra dell'erba
    om = np.where(prato & (kR >= k0), kR - k0, 0)
    om = np.minimum(np.where(_apri(om > 0), om, 0), 1)
    gs = _prato.liscio(H, W, 3, 2, seme + 1)
    s = np.where(gs > 0.86, 4, np.where(gs < 0.08, 2, 3))
    s = np.where(_entro(riva, 1), 4, s)
    ombra = sab & (_sposta(tutta, 0, 1) | _sposta(tutta, 1, 0) | _sposta(tutta, 1, 1))
    s = np.clip(np.where(ombra, np.minimum(s, 3) - 1, s) - om, 1, 4)
    out[sab] = SABBIA[s[sab]]
    # i ciottoli: il disegno di Bru; nelle ombre larghe del prato e sotto l'erba un gradino piu' scuri (il colore del
    # disegno piu' vicino)
    if col_orlo is not None:
        # l'orlo: i sassi (e le fessure); nelle ombre larghe del prato e sotto l'erba un gradino piu' scuri
        sassi_m = cio | sporge
        scur = sassi_m & ((om > 0) | _sposta(tutta, 0, 1) | _sposta(tutta, 1, 0) | _sposta(gobba, 1, 1) |
                          _sposta(gobba, 2, 1))
        idx = np.where(scur & (col_orlo < 5), col_orlo + 1, np.where(scur & (col_orlo == 7), 6, col_orlo))
        out[sassi_m] = PIETRA_ORLO[idx[sassi_m]]
        # il filo di schiuma che segue i sassi nell'acqua (un pixel, rotto qua e la'), poi la loro ombra sull'acqua
        filo = acq & ~sporge & _entro(sporge | cio, 1) & (_prato.liscio(H, W, 4, 3, seme + 5) > -0.35)
        out[filo] = SCHIUMA
        om_s = acq & ~sporge & ~filo & _entro(sporge | cio, 2.3) & \
            (_sposta(sporge | cio, 2, 0) | _sposta(sporge | cio, 0, 2) | _sposta(sporge | cio, 2, 2))
        out[om_s] = PAL[np.minimum(A['fascia'] + 1, 4)[om_s], A['liv'][om_s]]
        # i sassi sommersi: si intravedono (dall'acqua attorno: la cima e il corpo piu' chiari, il fianco piu' fondo)
        q = (sotto > 0) & acq & ~sporge & ~om_s & ~filo
        f_, l_ = A['fascia'], A['liv']
        fa = np.where(sotto == 1, np.maximum(f_ - 2, 0), np.where(sotto == 2, np.maximum(f_ - 1, 0), np.minimum(f_ + 1, 4)))
        li = np.where(sotto == 1, np.maximum(l_ - 1, 0), np.where(sotto == 3, np.minimum(l_ + 1, 3), l_))
        out[q] = PAL[fa[q], li[q]]
    elif cio.any() or sporge.any():
        sassi_m = cio | sporge
        col = tex.astype(float)
        scur = sassi_m & ((om > 0) | _sposta(tutta, 0, 1) | _sposta(tutta, 1, 0))
        col[scur] *= 0.78
        q = col[sassi_m]
        i_ = ((q[:, None, :] - tav_c[None, :, :]) ** 2).sum(-1).argmin(1)
        out[sassi_m] = tav_c[i_]
    preso = np.zeros((H, W), bool)
    for y, x in zip(*np.nonzero(sab & lontano)):
        if rnd(x, y, 31 + seme) > SPONDA['sassi'] or preso[max(0, y - 4):y + 5, max(0, x - 4):x + 5].any():
            continue
        forma = [(0, 0), (0, 1)] if rnd(x, y, 32) < 0.55 else [(0, 0), (0, 1), (1, 0), (1, 1)]
        dietro = [(a + 1, c + 1) for a, c in forma if (a + 1, c + 1) not in forma]
        if not all(0 <= y + a < H and 0 <= x + c < W and sab[y + a, x + c] and lontano[y + a, x + c]
                   for a, c in forma + dietro):
            continue
        for a, c in forma:
            out[y + a, x + c] = SABBIA[1]
        out[y, x] = SABBIA[2]
        for a, c in dietro:
            out[y + a, x + c] = SABBIA[max(1, s[y + a, x + c] - 1)]
        preso[y, x] = True
    img[...] = out
    sponda.sporge = sporge                         # i sassi nell'acqua (per il contorno verde acqua)
    return sab | cio | sporge


def _orlo(acq, terra, riva, zona, seme):
    """l'orlo di sassi (ORLO): torna (sulla terra: sassi e fessure, nell'acqua: i sassi che ci stanno, l'indice del
    colore in PIETRA_ORLO per ogni pixel dei sassi, i sassi sommersi 1..3 = chiaro, mezzo, scuro)"""
    cf = ORLO[zona]
    H, W = acq.shape
    rng = np.random.default_rng(seme + cf['seme'])
    yy, xx = np.mgrid[0:H, 0:W]
    niente = np.zeros((H, W), bool)
    for (a0, b0, a1, b1) in SENZA_GOBBE.get(zona, []):
        niente[b0:b1, a0:a1] = True
    giu = yy >= cf['da_y']
    # sulla terra: quanto lontano dall'acqua (il tetto oltre la seconda fila, se no tutto il prato lontano ci cade dentro)
    dterra = distanza(~acq, max(cf['file2'][1], cf['fondo']) + 3)
    prima = terra & _entro(acq, 1) & giu & ~niente
    seconda = terra & (dterra >= cf['file2'][0]) & (dterra <= cf['file2'][1]) & giu & ~niente
    sassi, griglia = [], {}

    def libero(cx, cy, rx):
        for gx in range(cx // 16 - 2, cx // 16 + 3):
            for gy in range(cy // 16 - 2, cy // 16 + 3):
                for (ox, oy, orx) in griglia.get((gx, gy), ()):
                    if np.hypot(cx - ox, (cy - oy) * 1.3) < (rx + orx) * cf['passo']:
                        return False
        return True

    for m, prob in ((prima, 1.0), (seconda, cf['seconda'])):
        ys, xs = np.nonzero(m)
        for i in rng.permutation(len(ys)):
            y, x = int(ys[i]), int(xs[i])
            rx = rng.uniform(*cf['rx'])
            if rng.random() > prob or not libero(x, y, rx):
                continue
            sassi.append((x, y, rx, rx * rng.uniform(*cf['ry']), rng.uniform(0, 6.283), rng.uniform(0, 6.283),
                          rng.random()))
            griglia.setdefault((x // 16, y // 16), []).append((x, y, rx))
    col = np.full((H, W), -1)
    for (cx, cy, rx, ry, f1, f2, u) in sorted(sassi, key=lambda q: q[1]):
        x0, x1 = int(cx - rx - 2), int(cx + rx + 3)
        y0, y1 = int(cy - ry - 2), int(cy + ry + 3)
        if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
            continue
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
        nx, ny = (X + 0.5 - cx) / rx, (Y + 0.5 - cy) / ry
        ang = np.arctan2(ny, nx)
        r = np.hypot(nx, ny) / (1 + 0.10 * np.sin(3 * ang + f1) + 0.06 * np.sin(5 * ang + f2))
        dentro = r <= 1
        anello = dentro & (r > 1 - 1.4 / min(rx, ry))
        luce = nx * 0.7 + ny * 0.9                     # verso in basso a destra: l'ombra
        # come negli esempi: il corpo nel mezzo della rampa (piu' scuro del prato), la cima un gradino piu' chiara, una
        # luce piccola in alto a sinistra; i sassi asciutti (pochi) un gradino piu' chiari
        c = np.where(luce < -0.45, 2, np.where(luce < 0.35, 3, 4))
        c = np.where((luce < -0.8) & (r < 0.85), 1, c)
        c = np.where((luce < -0.95) & (r < 0.6) & (rx > 8.5), 0, c)
        c = np.where((ny > 0.45) & (c < 3), 3, c)                   # il fianco davanti (la vista e' dall'alto, di sbieco)
        if (f1 * 7.3) % 1 < cf['asciutti']:
            c = np.maximum(c - 1, 0)
        c = np.where(anello, np.where(luce > -0.25, 5, 3), c)      # il bordo: scuro dove guarda giu', meno in alto
        if u < cf['muschio']:                                     # una macchietta di muschio in cima, verso la luce
            mx_, my_ = cx - rx * 0.35 + np.cos(f1) * rx * 0.15, cy - ry * 0.4
            mus_ = dentro & ~anello & (((X + 0.5 - mx_) / (rx * 0.42)) ** 2 + ((Y + 0.5 - my_) / (ry * 0.38)) ** 2 <= 1)
            c = np.where(mus_, np.where((X + 0.5 - mx_) + (Y + 0.5 - my_) < -1.0, 7, 6), c)
        sub = col[y0:y1, x0:x1]
        sub[dentro] = c[dentro]
    sasso = col >= 0
    # le fessure fra i sassi e dietro (sulla terra, fin dove arrivano i sassi): il buio della riva
    chiuso = ~_entro(~_entro(sasso, 3), 3)
    fessure = ((chiuso | (_entro(sasso, 2) & (dterra <= cf['fondo']))) & ~sasso & terra & giu & ~niente)
    col = np.where(fessure, 5, col)
    # i sassi sommersi: una fila rada sotto l'acqua bassa, vicino ai sassi dell'orlo (non sotto la parete); 1 la cima,
    # 2 il corpo, 3 il fianco in ombra (i colori li prende dall'acqua attorno: un gradino piu' bassa, o piu' fonda)
    dent = distanza(acq, 16)
    sotto = np.zeros((H, W), int)
    ys, xs = np.nonzero(acq & (dent >= cf['sotto_d'][0]) & (dent <= cf['sotto_d'][1]) & giu & ~niente &
                        _entro(sasso & terra, cf['sotto_d'][1] + 3))
    g2 = {}

    def libero2(cx, cy, rx):
        for gx in range(cx // 16 - 1, cx // 16 + 2):
            for gy in range(cy // 16 - 1, cy // 16 + 2):
                for (ox, oy, orx) in g2.get((gx, gy), ()):
                    if np.hypot(cx - ox, (cy - oy) * 1.3) < (rx + orx) * 1.25:
                        return False
        return True

    for i in rng.permutation(len(ys)):
        cy, cx = int(ys[i]), int(xs[i])
        rx = rng.uniform(*cf['sotto_rx'])
        if rng.random() > cf['sommersi'] or not libero2(cx, cy, rx):
            continue
        g2.setdefault((cx // 16, cy // 16), []).append((cx, cy, rx))
        ry = rx * rng.uniform(0.6, 0.8)
        f1 = rng.uniform(0, 6.283)
        y0, y1, x0, x1 = max(0, int(cy - ry - 1)), min(H, int(cy + ry + 2)), max(0, int(cx - rx - 1)), min(W, int(cx + rx + 2))
        Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
        nx, ny = (X + 0.5 - cx) / rx, (Y + 0.5 - cy) / ry
        rr = np.hypot(nx, ny) / (1 + 0.12 * np.sin(3 * np.arctan2(ny, nx) + f1))
        lu = nx * 0.7 + ny * 0.9
        d_ = (rr <= 1) & acq[y0:y1, x0:x1]
        t_ = np.where((lu < -0.45) & (rr < 0.8), 1, np.where((lu > 0.3) & (rr > 0.55), 3, 2))
        sub = sotto[y0:y1, x0:x1]
        sub[d_] = t_[d_]
    return (sasso | fessure) & terra, sasso & acq, col, sotto


def _mezzi_sassi(T, mus):
    """i sassi del disegno dei ciottoli (che si ripete): il corpo (chiaro, non muschio) e il bordo scuro attorno (fino a due
    pixel); per ogni pixel di sasso dov'e' il mezzo del suo sasso, come spostamento dall'angolo del disegno (anche fuori,
    se il sasso passa il bordo). Torna (cy, cx, e' sasso)"""
    h, w = mus.shape
    corpo = ~mus & (T.sum(-1) > 330)
    bordo = ~mus & ~corpo
    tc, tb = np.tile(corpo, (3, 3)), np.tile(bordo, (3, 3))
    lab = np.zeros(tc.shape, int)
    centri = {}
    n = 0
    for y0, x0 in zip(*np.nonzero(tc)):
        if lab[y0, x0]:
            continue
        n += 1
        pila, pts = [(y0, x0)], []
        lab[y0, x0] = n
        while pila:
            y, x = pila.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = y + dy, x + dx
                if 0 <= a < 3 * h and 0 <= b < 3 * w and tc[a, b] and not lab[a, b]:
                    lab[a, b] = n
                    pila.append((a, b))
        centri[n] = (np.mean([q[0] for q in pts]) - h, np.mean([q[1] for q in pts]) - w)
    for _ in range(2):                                   # il bordo scuro va al sasso piu' vicino
        p = np.pad(lab, 1)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            vic = p[1 + dy:1 + dy + 3 * h, 1 + dx:1 + dx + 3 * w]
            lab = np.where((lab == 0) & tb & (vic > 0), vic, lab)
    l_ = lab[h:2 * h, w:2 * w]
    cy, cx = np.zeros((h, w), int), np.zeros((h, w), int)
    for k, (py, px) in centri.items():
        q = l_ == k
        cy[q], cx[q] = int(round(py)), int(round(px))
    return cy, cx, l_ > 0


def _prato_e_fiori(zona, via):
    """dove ora e' sabbia (o acqua): non piu' erba ai passi, e i fiori in piedi tolti"""
    pianta = json.load(open(os.path.join(LIV, zona + '.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pianta['prato'])
    pr = np.asarray(Image.open(fp).convert('RGBA')).copy()
    pr[via] = 0
    Image.fromarray(pr).save(fp)
    ff = os.path.join(LIV, pianta['fiori'])
    fj = json.load(open(ff, encoding='utf-8'))
    H, W = via.shape
    prima = len(fj['fiori'])
    fj['fiori'] = [f for f in fj['fiori'] if not (0 <= f[1] < H and 0 <= f[0] < W and via[f[1], f[0]])]
    with open(ff, 'w', encoding='utf-8') as f:
        json.dump(fj, f, ensure_ascii=False)
        f.write('\n')
    return prima - len(fj['fiori'])


# ---------------------------------------------------------------- le ninfee
def _zone(dentro):
    """le zone a quattro vicini: etichette"""
    H, W = dentro.shape
    lab = np.zeros((H, W), int)
    n = 0
    for y in range(H):
        for x in range(W):
            if dentro[y, x] and not lab[y, x]:
                n += 1
                lab[y, x] = n
                pila = [(y, x)]
                while pila:
                    cy, cx = pila.pop()
                    for yy, xx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= yy < H and 0 <= xx < W and dentro[yy, xx] and not lab[yy, xx]:
                            lab[yy, xx] = n
                            pila.append((yy, xx))
    return lab


def ninfee_poche():
    """i gruppi di ninfee ridotti: le zone dentro i contorni scuri sono le foglie; si tolgono quelle di dietro (TOGLI)
    col loro contorno, se non tocca una foglia che resta (quelle davanti restano intere); via i pezzetti rimasti soli"""
    import ruscello_radenna as R
    for nome, togli in TOGLI.items():
        f, piede, _ = R.pezzo(nome)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).copy()
        a[R._e_acqua_del_pezzo_v(a.astype(float))] = 0           # la sua acqua (l'alone) no: e' la nostra
        op = a[..., 3] > 0
        lum = a[..., :3].astype(float) @ np.array([0.3, 0.55, 0.15])
        bordo = op & (lum < 60)
        lab = _zone(op & ~bordo)
        via = np.zeros(op.shape, bool)
        for (x, y) in togli:
            assert lab[y, x] > 0, (nome, x, y)
            via |= lab == lab[y, x]
        tenuti = op & ~bordo & ~via
        p = np.pad(tenuti, 1)
        vicino = tenuti.copy()
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                vicino |= p[dy:dy + op.shape[0], dx:dx + op.shape[1]]
        a[via | (bordo & ~vicino)] = 0
        resto = _zone(a[..., 3] > 0)
        for k in range(1, resto.max() + 1):
            if (resto == k).sum() < 30:
                a[resto == k] = 0
        Image.fromarray(a).save(os.path.join(NUOVI, nome + '_poche.png'))
        with open(os.path.join(NUOVI, nome + '_poche.json'), 'w') as fj:
            json.dump({'piede': list(piede)}, fj)
        print(nome, 'pixel', int(op.sum()), '->', int((a[..., 3] > 0).sum()))


def cullate(strato, bordi):
    """le foglie delle ninfee (strato: RGBA grande come la mappa) a pezzi, per la pagina che le culla: ogni foglia (e
    ogni petalo del fiore) e' la zona dentro i suoi contorni scuri (bordi); i contorni e i pezzetti piccoli vanno alla
    zona grande piu' vicina (a ondate, un pixel per volta). In art/livelli/pezzi/ruscello/ninfee_cullate.png i pezzi in
    fila, nel .json [x, y nella mappa, largo, alto, x nella fila]"""
    op = strato[..., 3] > 0
    lab = _zone(op & ~bordi)
    n = lab.max()
    conti = np.bincount(lab.ravel(), minlength=n + 1)
    grandi = [k for k in range(1, n + 1) if conti[k] >= 20]
    lab = np.where(np.isin(lab, grandi), lab, 0)
    while (op & (lab == 0)).any():
        p = np.pad(lab, 1)
        vicino = np.zeros_like(lab)
        for v in (p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]):
            vicino = np.where(vicino == 0, v, vicino)
        nuovi = op & (lab == 0) & (vicino > 0)
        if not nuovi.any():                       # pezzetti staccati: al pezzo grande col mezzo piu' vicino
            centri = {k: np.argwhere(lab == k).mean(0) for k in grandi}
            for y, x in np.argwhere(op & (lab == 0)):
                lab[y, x] = min(grandi, key=lambda g: ((centri[g] - (y, x)) ** 2).sum())
            break
        lab[nuovi] = vicino[nuovi]
    pezzi, fila, x = [], [], 0
    for k in grandi:
        ys, xs = np.nonzero(lab == k)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        a = np.where((lab[y0:y1, x0:x1] == k)[..., None], strato[y0:y1, x0:x1], 0)
        fila.append(a)
        pezzi.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0), x])
        x += int(x1 - x0) + 1
    tav = np.zeros((max(a.shape[0] for a in fila), x, 4))
    for a, p in zip(fila, pezzi):
        tav[:a.shape[0], p[4]:p[4] + a.shape[1]] = a
    Image.fromarray(np.clip(np.rint(tav), 0, 255).astype(np.uint8), 'RGBA').save(
        os.path.join(NUOVI, 'ninfee_cullate.png'))
    with open(os.path.join(NUOVI, 'ninfee_cullate.json'), 'w', encoding='utf-8') as f:
        json.dump({'_nota': "Scritto da strumenti/livelli/acque.py: le foglie delle ninfee del ruscello, a pezzi, che la "
                            "pagina culla sull'acqua. Ogni pezzo: [x, y nella mappa, largo, alto, x in "
                            "ninfee_cullate.png]. pesce: dove salta il pesciolino.", 'pezzi': pezzi,
                   'pesce': list(PESCE)}, f, ensure_ascii=False)
        f.write('\n')
    print('ninfee cullate: pezzi', len(pezzi))


def posto_ninfea(nome, vicino_a, prof, margine=4):
    """dove mettere il gruppo vicino a vicino_a perche' tutte le foglie stiano nell'acqua, lontane dalla riva"""
    import ruscello_radenna as R
    f, (px, py), _ = R.pezzo(nome)
    a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))
    ys, xs = np.nonzero(a[..., 3] > 0)
    H, W = prof.shape
    migliore = None
    for r in range(0, 80):
        for dy in range(-r, r + 1):
            for dx in (-r, r) if abs(dy) != r else range(-r, r + 1):
                fx, fy = vicino_a[0] + dx, vicino_a[1] + dy
                yy, xx = ys + fy - py, xs + fx - px
                if yy.min() < 0 or xx.min() < 0 or yy.max() >= H or xx.max() >= W:
                    continue
                if (prof[yy, xx] >= margine).all():
                    migliore = (fx, fy)
                    break
            if migliore:
                break
        if migliore:
            break
    return migliore


# ---------------------------------------------------------------- le zone
def _geometria_ruscello():
    import ruscello_radenna as R
    t, F = R.pianta()
    _, G = R.disegna(t, F)
    tipo, Mb = G['tipo'], G['m']
    return (tipo == 1) & (Mb == R.ACQUA), np.isin(Mb, [R.STRADA, R.PONTE, R.SPALLA, R.SCALA, R.PALO])


def sassi_in_acqua(acq):
    """i pixel dei sassi nella corrente (come in dati_acqua.py)"""
    import ruscello_radenna as R
    H, W = acq.shape
    m = np.zeros((H, W), bool)
    for (n, fx, fy) in R.SASSI_ACQUA:
        f, (px, py), _ = R.pezzo(n)
        a = R.fondi(np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float), True)
        for j, i in zip(*np.nonzero(a[..., 3] > 0)):
            y, x = fy - py + j, fx - px + i
            if 0 <= y < H and 0 <= x < W and acq[y, x]:
                m[y, x] = True
    return m


def ruscello(base=None):
    """l'acqua nuova sulla mappa del ruscello; base: la mappa senza l'acqua nuova (se non si da', quella di
    BASE_RUSCELLO; ombre_ruscello.py la da' con le ombre nuove)"""
    import ruscello_radenna as R
    if base is None:
        r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/ruscello.png' % BASE_RUSCELLO],
                           capture_output=True, check=True)
        base = np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB')).astype(int)
    acq, strada = _geometria_ruscello()
    H, W = acq.shape
    A = acqua(acq)
    sassi = sassi_in_acqua(acq)
    # i colori delle ninfee nella mappa di prima (le tavolozze nuove): colore del pezzo -> colore della mappa
    tinte = {}
    for (n, fx, fy) in NINFEE_VECCHIE:
        f, (px, py), _ = R.pezzo(n)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float)
        a[R._e_acqua_del_pezzo_v(a), 3] = 0
        a = R.fondi(a, False)
        for j, i in zip(*np.nonzero(a[..., 3] >= 255)):
            y, x = fy - py + j, fx - px + i
            if 0 <= y < H and 0 <= x < W and acq[y, x]:
                tinte.setdefault(tuple(int(v) for v in a[j, i, :3]), tuple(int(v) for v in base[y, x]))
    out = base.copy()
    out[acq & ~sassi] = A['colore'][acq & ~sassi]
    # le ninfee nuove (R.NINFEE): non piu' nella mappa (Bru: "bisogna muovere leggermente le ninfee come cullate
    # dall'acqua"): sotto c'e' l'acqua; le foglie, coi colori della mappa di prima e il contorno fuso (mezzo
    # trasparente), sono pezzi a parte che la pagina disegna sopra l'acqua e culla (ninfee_cullate)
    ninfee = np.zeros((H, W), bool)
    strato = np.zeros((H, W, 4))
    bordi = np.zeros((H, W), bool)               # i contorni scuri (dai colori del pezzo): dividono le foglie
    for (n, fx, fy) in R.NINFEE:
        f, (px, py), _ = R.pezzo(n)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float)
        a[R._e_acqua_del_pezzo_v(a), 3] = 0
        a = R.fondi(a, False)
        for j, i in zip(*np.nonzero(a[..., 3] > 0)):
            y, x = fy - py + j, fx - px + i
            if not (0 <= y < H and 0 <= x < W and acq[y, x]):
                continue
            ninfee[y, x] = True
            bordi[y, x] = a[j, i, 3] < 255 or a[j, i, :3] @ np.array([0.3, 0.55, 0.15]) < 60
            if a[j, i, 3] >= 255:
                c = tinte.get(tuple(int(v) for v in a[j, i, :3]))
                strato[y, x] = tuple(c if c is not None else a[j, i, :3]) + (255,)
            else:
                strato[y, x] = a[j, i]
    cullate(strato, bordi)
    # la pozza coi sassi: la sua acqua (i colori della scala dell'acqua) sulle fasce nuove, chiara
    nuovi = [PAL[4, 3], PAL[3, 2], PAL[3, 1], PAL[2, 1], PAL[1, 1], PAL[1, 1], PAL[0, 1], PAL[0, 0], LUCI[1], LUCI[0]]
    for (n, fx, fy) in R.POZZE:
        f, (px, py), (w, h) = R.pezzo(n)
        sub = out[fy - py:fy - py + h, fx - px:fx - px + w]
        m_ = ~acq[fy - py:fy - py + h, fx - px:fx - px + w]
        for k, c in enumerate(R.AQ_NUOVA.astype(int)):
            sub[m_ & np.all(sub == c, -1)] = nuovi[k]
    via = sabbia(out, acq, 'ruscello', escludi=strada)
    verde_acqua(out, acq, sassi, posato=ninfee, escludi=strada)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(LIV, 'ruscello.png'))
    tolti = _prato_e_fiori('ruscello', via | acq)
    print('ruscello: acqua', int(acq.sum()), '- ninfee', int(ninfee.sum()), '- sabbia', int(via.sum()), '- fiori tolti',
          tolti)
    return A


def _parete_albero(H, W):
    """la parete della scena dell'albero: scende a picco nel lago"""
    import lago_albero as la
    yy, xx = np.mgrid[0:H, 0:W]
    return (yy >= la.CIMA) & (yy < la.CIMA + la.FACCIA) & (xx >= la.RUPE_X0)


RIPIDE = {'albero': _parete_albero}       # le zone con una parete a picco sull'acqua
FONDO_CALMO = {'albero'}                  # le zone col lago fondo (il letto si vede solo dove e' basso)


def statica(zona):
    """l'acqua ferma di una zona che non ha l'acqua animata (l'albero): dai colori dell'acqua nella mappa"""
    import ruscello_radenna as rr
    import scene_pianure as sp
    fm = os.path.join(LIV, zona + '.png')
    img = np.asarray(Image.open(fm).convert('RGB')).astype(int)
    cols = [tuple(int(v) for v in c) for c in rr.AQ_NUOVA[1:]] + \
        [sp.ACQUA[k] for k in ('corpo', 'chiaro', 'bordo1', 'bordo0', 'orlo', 'schiuma')]
    acq = np.zeros(img.shape[:2], bool)
    for c in cols:
        acq |= np.all(img == np.array(c), -1)
    if not acq.any():
        return
    # i buchi d'acqua chiusi (un pixel d'altro colore in mezzo) sono acqua; i pezzetti soli no
    p = np.pad(acq, 1)
    acq |= p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    escludi = None
    import strada_zone as szn
    if zona in szn.ZONE:
        escludi = szn.corridoio(zona, img)
    sp_ = _spiagge(img, acq, zona, escludi=escludi, seme=SPONDA['seme'])
    pend = pendenza(acq, sp_)
    if zona in ORLO:                                  # davanti all'orlo di sassi la riva scende sempre uguale
        pend[ORLO[zona]['da_y']:] = ORLO[zona]['pendenza']
    A = acqua(acq, seme=97, ripida=RIPIDE[zona](*acq.shape) if zona in RIPIDE else None, pendenza=pend)
    if zona in FONDO_CALMO:                 # un lago vero: dove e' fondo il letto quasi non si vede, solo chiazze larghe
        f4 = acq & (A['fascia'] >= 4)
        A['liv'] = np.where(f4, np.clip(A['liv'], 1, 2), A['liv'])
        A['colore'] = np.where(f4[..., None], PAL[np.clip(A['fascia'], 0, 4), A['liv']], A['colore'])
    img[acq] = A['colore'][acq]
    via = sponda(img, acq, zona, A, escludi=escludi, seme=SPONDA['seme'], sp_=sp_)
    if zona in ORLO:                                  # l'orlo ha gia' il filo di schiuma: il verde acqua solo altrove
        verde_acqua(img, acq, np.zeros(acq.shape, bool), escludi=via if escludi is None else (escludi | via))
    else:
        verde_acqua(img, acq, getattr(sponda, 'sporge', np.zeros(acq.shape, bool)), escludi=escludi)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(fm)
    tolti = _prato_e_fiori(zona, via | acq)
    print(zona, 'acqua ferma', int(acq.sum()), '- sabbia', int(via.sum()), '- fiori tolti', tolti)


if __name__ == '__main__':
    cosa = sys.argv[1] if len(sys.argv) > 1 else ''
    if cosa == 'ninfee':
        ninfee_poche()
    elif cosa == 'ruscello':
        ruscello()
    elif cosa == 'posti':
        acq, _ = _geometria_ruscello()
        prof = distanza(acq, 40)
        for n, v in (('ninfee_loto_poche', (430, 360)), ('ninfee_fiori_poche', (150, 590))):
            print(n, posto_ninfea(n, v, prof))
    else:
        print(__doc__)
