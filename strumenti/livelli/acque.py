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
# Le rive come gli esempi di Bru, ricalcate (_riva_ricalco): due tratti, il lago (col ruscello d'uscita) e il fiume
# sopra la rupe. Per ognuno le righe (da_y, a_y), la pendenza dell'acqua davanti, se sopra c'e' la parete (il filo
# chiaro al suo piede), il labbro della cascata (x0, y0, x1: li' il fiume resta largo com'e' e liscio, la cascata lo
# misura; da sfuma_labbro in giu' i disegni dell'acqua si ritirano verso le rive), dove non fare spiaggette
# (sabbia_via), quanto si stringe di traverso l'acqua dell'esempio (stringi: nel fiume stretto i sassi sommersi e le
# righe stanno lungo le rive e in mezzo resta l'acqua aperta, come il fiume della scena d'esempio)
_LAGO = dict(da_y=290, a_y=720, pendenza=2.2, parete=True, labbro=None)
_FIUME = dict(da_y=0, a_y=226, pendenza=0.7, parete=False, labbro=(1080, 185, 1180), sfuma_labbro=125,
              sabbia_via=(0, 290), stringi=2.0)
RIVA = {'albero': [_LAGO, _FIUME]}
# il filo chiaro dell'acqua lungo i sassi (il primo, il secondo): i colori del filo dell'esempio sulla nostra acqua
FILO_RIVA = np.array([(116, 178, 198), (98, 164, 190)])     # (_acqua_esempio sulla nostra acqua fonda, PAL[4][1])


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
    for t_ in RIVA.get(zona, []):
        a_, b_ = t_.get('sabbia_via', (t_['da_y'], t_['a_y']))
        sab[a_:b_] = False                      # qui la riva ricalcata dagli esempi (_riva_ricalco)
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
    # --- le gobbe dei fili d'erba sul bordo: sulla sabbia e sull'acqua (non sotto: li' la riva e' alta)
    erba = prato & ~sab
    niente = np.zeros((H, W), bool)
    for (a0, b0, a1, b1) in SENZA_GOBBE.get(zona, []):
        niente[b0:b1, a0:a1] = True
    gobba, punta = np.zeros((H, W), bool), np.zeros((H, W), bool)
    gk = np.full((H, W), -1)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        for su_acqua in (False, True):
            if su_acqua and dy == 1:
                continue
            T = (acq & ~niente) if su_acqua else (sab & lontano)
            for f, a, b_ in _corse(erba & _sposta(T, -dy, -dx), dy == 0):
                rng = np.random.default_rng(seme * 7 + f * 7919 + a * 104729 + (dy + 2) * 13 + dx)
                v = a + int(rng.integers(0, 3))
                while v < b_:
                    v += int(rng.integers(2, 6))
                    t = GOBBE[int(rng.integers(len(GOBBE)))]
                    if v + len(t) > b_:
                        break
                    celle = []
                    for i, dep in enumerate(t):
                        y, x = (v + i, f) if dy == 0 else (f, v + i)
                        celle += [(y + dy * u, x + dx * u, u == dep, k0[y, x]) for u in range(1, dep + 1)]
                    if all(0 <= cy < H and 0 <= cx < W and T[cy, cx] for cy, cx, _, _ in celle):
                        for cy, cx, pu, kb in celle:
                            gobba[cy, cx], punta[cy, cx], gk[cy, cx] = True, pu, kb
                    v += len(t)
    sab &= ~gobba
    out = img.copy()
    # --- l'erba: i lati che guardano giu' e a destra in ombra, le punte e i lati sull'acqua in alto e a sinistra chiari
    libera = acq & ~gobba
    tutta = (prato & ~sab) | gobba
    k = np.where(gobba, gk, k0)
    giu = sab | libera
    scuro = tutta & (_sposta(giu, -1, 0) | _sposta(giu, 0, -1))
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
    # i sassolini: pochi, sulla sabbia asciutta, chiari in alto a sinistra e con l'ombra in basso a destra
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
    return sab


# ---------------------------------------------------------------- la riva ricalcata dall'esempio di Bru
# Bru: "ricalca esattamente l'esempio". Le quattro tessere dritte del suo esempio di rive (terra sopra, sotto, a
# sinistra, a destra), coi pixel veri ricavati da sotto l'ingrandimento (griglia di 3.6, ricalco_esempio.py), sono in
# terreni/riva_esempio.png: per ogni pixel il numero del suo colore (ricalco_esempio.COLORI_TESSERE, ognuno col suo
# ruolo), una sotto l'altra, N S W E, 38x46. Si portano a tre volte (Scale3x: gli stessi pixel, le diagonali lisciate
# a un pixel) e si stendono lungo le nostre rive: di traverso la distanza dalla riva, per il lungo la x (rive dritte in
# orizzontale) o la y (in verticale); la tessera la sceglie il verso della riva.
# I colori stanno fra loro come nell'esempio, con le tinte della scena (Bru: "liberta' sui colori per far blendare"):
#   - l'acqua: il ripiano e i sassi sommersi sono la nostra acqua del posto per il rapporto, canale per canale, fra il
#     colore dell'esempio e la sua acqua aperta; le righe chiare e il filo vanno dalla nostra acqua verso la nostra
#     schiuma quanto nell'esempio vanno verso il bianco (chiari e turchesi come le creste delle nostre onde);
#   - i sassi e la terra fra i sassi: grigi della nostra pietra, chiari rispetto al prato quanto nell'esempio;
#   - l'erba: il nostro prato coi suoi gradini (la frangia scura sopra i sassi, i ciuffi chiari); piu' in la' di
#     FRANGIA pixel dai sassi resta il nostro prato com'e';
#   - dove il prato e' in ombra (gli alberi), i sassi e la terra lo sono anche loro: tanti gradini piu' scuri quanti ne
#     ha il prato attorno.
# Le luci del lago e la corrente del fiume riconoscono quest'acqua dai suoi colori (colori_acqua_riva).
RIVA_ESEMPIO = os.path.join(LIV, 'terreni', 'riva_esempio.png')
APERTA_ESEMPIO = np.array((67, 161, 177), float)       # l'acqua aperta dell'esempio (le righe lontane dalla riva)
# la pietra del lago (i sassi della riva e la parete, la stessa roccia), dallo scuro al chiaro
PIETRA_LAGO = np.array([(44, 54, 62), (58, 70, 76), (76, 88, 90), (98, 110, 106), (124, 134, 122), (161, 162, 156),
                        (191, 192, 186)])
# i sassi e la terra, dal chiaro allo scuro: luce, corpo, ombra del sasso, la terra, la terra piu' buia (i ruoli 4..8);
# l'ultimo solo per l'ombra
SASSI_RIVA = PIETRA_LAGO[5::-1]
GRADINI_ERBA = {1: 1, 2: -1, 3: -2}                    # i ruoli dell'erba: gradini del prato (0: il prato del posto)
FRANGIA = 15
_TESSERE = None


def _acqua_esempio(base, idx):
    """il colore d'acqua dell'esempio numero idx (ricalco_esempio.COLORI_TESSERE) sulla nostra acqua base (..., 3)"""
    import ricalco_esempio as re_
    COL = np.array([c for c, _ in re_.COLORI_TESSERE], float)
    RUO = np.array([r for _, r in re_.COLORI_TESSERE])
    lum = np.array([0.299, 0.587, 0.114])
    la = APERTA_ESEMPIO @ lum
    verso_bianco = np.clip((COL @ lum - la) / (255.0 - la), 0, 1)
    chiaro = (RUO >= 10) & (RUO <= 13)                 # le righe chiare e il filo
    base = np.asarray(base, float)
    idx = np.asarray(idx)
    rapp = base * (COL / APERTA_ESEMPIO)[idx]
    verso = base + verso_bianco[idx][..., None] * (SCHIUMA - base)
    return np.clip(np.rint(np.where(chiaro[idx][..., None], verso, rapp)), 0, 255).astype(int)


def di_colori(img, colori):
    """dove img ha uno dei colori"""
    def cod(c):
        c = np.asarray(c).astype(np.int64)
        return (c[..., 0] << 16) | (c[..., 1] << 8) | c[..., 2]
    return np.isin(cod(img), cod(colori))


def colori_acqua_riva():
    """tutti i colori che prende l'acqua della riva ricalcata nel lago (per ogni acqua del posto), col filo: le luci del
    lago la riconoscono cosi'"""
    import ricalco_esempio as re_
    idx = np.nonzero(np.array([r for _, r in re_.COLORI_TESSERE]) >= 9)[0]
    basi = PAL[:, 1:3].reshape(-1, 3).astype(float)
    c = _acqua_esempio(np.repeat(basi, len(idx), 0), np.tile(idx, len(basi)))
    return np.unique(np.concatenate([c, FILO_RIVA]), axis=0)


def _scala3(L, giro):
    """Scale3x (AdvMAME3x) su una mappa di etichette; giro 'x' o 'y': l'asse che si ripete (gli altri bordi fermi)"""
    h, w = L.shape
    if giro == 'x':
        P = np.concatenate([L[:, -1:], L, L[:, :1]], 1)
        P = np.concatenate([P[:1], P, P[-1:]], 0)
    else:
        P = np.concatenate([L[-1:], L, L[:1]], 0)
        P = np.concatenate([P[:, :1], P, P[:, -1:]], 1)
    A_, B, C = P[:-2, :-2], P[:-2, 1:-1], P[:-2, 2:]
    D, E, F = P[1:-1, :-2], P[1:-1, 1:-1], P[1:-1, 2:]
    G, Hh, I_ = P[2:, :-2], P[2:, 1:-1], P[2:, 2:]
    c1 = (D == B) & (D != Hh) & (B != F)
    c2 = (B == F) & (B != D) & (F != Hh)
    c3 = (D == Hh) & (D != B) & (Hh != F)
    c4 = (Hh == F) & (Hh != D) & (F != B)
    out = np.zeros((3 * h, 3 * w), L.dtype)
    out[0::3, 0::3] = np.where(c1, D, E)
    out[0::3, 1::3] = np.where((c1 & (E != C)) | (c2 & (E != A_)), B, E)
    out[0::3, 2::3] = np.where(c2, F, E)
    out[1::3, 0::3] = np.where((c1 & (E != G)) | (c3 & (E != A_)), D, E)
    out[1::3, 1::3] = E
    out[1::3, 2::3] = np.where((c2 & (E != I_)) | (c4 & (E != C)), F, E)
    out[2::3, 0::3] = np.where(c3, D, E)
    out[2::3, 1::3] = np.where((c3 & (E != I_)) | (c4 & (E != G)), Hh, E)
    out[2::3, 2::3] = np.where(c4, F, E)
    return out


def _tessere_riva():
    """le quattro tessere a tre volte (i numeri dei colori) e, per ognuna, dove sta la riva di traverso (pixel
    dall'alto o da sinistra)"""
    global _TESSERE
    if _TESSERE is None:
        import ricalco_esempio as re_
        ruoli = np.array([r for _, r in re_.COLORI_TESSERE])
        N_ = np.asarray(Image.open(RIVA_ESEMPIO)).astype(int)
        h = N_.shape[0] // 4
        _TESSERE = {}
        for i, k in enumerate('NSWE'):
            t = N_[i * h:(i + 1) * h]
            terra_ = ruoli[t] <= 8
            rif = {'N': terra_.sum(0).mean(), 'S': (~terra_).sum(0).mean(),
                   'W': terra_.sum(1).mean(), 'E': (~terra_).sum(1).mean()}[k]
            _TESSERE[k] = (_scala3(t, 'x' if k in 'NS' else 'y'), rif * 3)
    return _TESSERE


def _max_vicino(a, m, r):
    """il massimo di a fra i pixel di m entro r (a quadrato), fuori da m 0"""
    b = np.where(m, a, 0)
    for _ in range(r):
        p = np.pad(b, 1)
        b = np.maximum.reduce([b, p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    return b


def _riva_ricalco(img, acq, cf, A, sp_, escludi=None, seme=143):
    """la riva ricalcata dall'esempio di Bru (un tratto di RIVA, le righe da da_y ad a_y): dipinge img; torna dove
    sono i sassi e la terra"""
    H, W = acq.shape
    yy, xx = np.mgrid[0:H, 0:W]
    k0, kR = sp_['k0'], sp_['kR']
    niente = np.zeros((H, W), bool) if escludi is None else escludi.copy()
    zona_t = (yy >= cf['da_y']) & (yy < cf['a_y'])
    banca = ~acq & zona_t & ~niente
    labbro = np.zeros((H, W), bool)
    if cf['labbro'] is not None:
        lx0, ly0, lx1 = cf['labbro']
        labbro = (xx >= lx0) & (xx < lx1) & (yy >= ly0)
    dl = distanza(~acq, 40)                           # sulla terra: quanto dall'acqua
    dw = distanza(acq | (~acq & ~banca), 60)          # nell'acqua: quanto dalla riva (la parete non conta)
    st = cf.get('stringi', 1.0)                        # nel fiume stretto l'acqua dell'esempio si stringe verso le rive
    v = np.where(acq, -(dw + 0.5) * st, dl + 0.5)
    attivo = (acq & zona_t & (dw < 60)) | (banca & (dl < 40))
    # il verso della riva: dove sale la distanza (verso la terra), lisciata
    sm = _sfuma(np.clip(v, -60, 40), 3)
    gy, gx = np.gradient(sm)
    tipo = np.where(np.abs(gx) >= np.abs(gy), np.where(gx < 0, 2, 3), np.where(gy < 0, 0, 1))
    import ricalco_esempio as re_
    T = _tessere_riva()
    num = np.full((H, W), -1)
    for code, k in enumerate('NSWE'):
        t3, rif3 = T[k]
        h3, w3 = t3.shape
        m = attivo & (tipo == code)
        if k in 'NS':
            a_ = np.floor(rif3 - v if k == 'N' else rif3 + v).astype(int)
            ok = m & (a_ >= 0) & (a_ < h3)
            r = t3[np.clip(a_, 0, h3 - 1), xx % w3]
        else:
            b_ = np.floor(rif3 - v if k == 'W' else rif3 + v).astype(int)
            ok = m & (b_ >= 0) & (b_ < w3)
            r = t3[yy % h3, np.clip(b_, 0, w3 - 1)]
        num = np.where(ok, r, num)
    COL = np.array([c for c, _ in re_.COLORI_TESSERE], float)
    RUO = np.array([r for _, r in re_.COLORI_TESSERE])
    aperta = int(np.argmin(((COL - APERTA_ESEMPIO) ** 2).sum(1)))
    filo_i = int(np.argmax(np.where(RUO == 13, COL.sum(1), -1)))
    riga_i = int(np.argmax(np.where(RUO == 12, COL.sum(1), -1)))
    # sul labbro della cascata (la cascata misura li' il fiume): la terra solo sulla terra, l'acqua solo sull'acqua;
    # niente sulle cose escluse
    ruolo = np.where(num >= 0, RUO[np.maximum(num, 0)], -1)
    num = np.where(labbro & acq & (ruolo >= 0) & (ruolo <= 8), aperta, num)
    num = np.where((labbro & ~acq & (ruolo >= 9)) | niente, -1, num)
    ruolo = np.where(num >= 0, RUO[np.maximum(num, 0)], -1)
    if cf.get('sfuma_labbro') is not None:
        # verso il labbro l'acqua si fa liscia: i disegni restano solo sempre piu' vicini alle rive
        ya = cf['sfuma_labbro']
        lim = np.clip((ly0 - yy) / float(ly0 - ya), 0, 1) * 60 / st
        verso = (xx >= lx0) & (xx < lx1) & (yy >= ya) & acq & (ruolo >= 9) & (dw >= lim)
        num = np.where(verso, aperta, num)
        ruolo = np.where(num >= 0, RUO[np.maximum(num, 0)], -1)
    sassi_ = (ruolo >= 4) & (ruolo <= 8)
    # lontano dai sassi resta il nostro prato
    lontano = distanza(~sassi_, FRANGIA + 1) > FRANGIA
    ruolo = np.where((ruolo >= 1) & (ruolo <= 3) & lontano, 0, ruolo)
    out = img.copy()
    # l'erba: i gradini contati dal prato del posto (lisciato: la frangia fa una fascia, non macchie)
    erba_m = k0 >= 0
    n_ = _sfuma(erba_m.astype(float), 4)
    kb = np.rint(_sfuma(np.where(erba_m, k0, 0).astype(float), 4) / np.maximum(n_, 1e-6)).astype(int)
    kb = np.where(n_ > 0.05, kb, np.where(kR >= 0, kR, 3))
    for r_, d_ in GRADINI_ERBA.items():
        q = ruolo == r_
        out[q] = on.RAMPA[np.clip(kb + d_, 0, 4)[q]]
    q = (ruolo == 0) & ((k0 < 0) | acq)                # il prato dell'esempio dove da noi non c'era il prato
    out[q] = on.RAMPA[np.clip(kb, 0, 4)[q]]
    # i sassi e la terra, coi gradini d'ombra del prato attorno
    om = np.where(erba_m & (kR >= 0), np.clip(kR - k0, 0, 2), 0).astype(float)
    n2 = _sfuma(erba_m.astype(float), 2)
    om = np.where(n2 > 0.05, np.rint(_sfuma(om, 2) / np.maximum(n2, 1e-6)), 0).astype(int)
    q = sassi_
    out[q] = SASSI_RIVA[np.clip(ruolo - 4 + om, 0, len(SASSI_RIVA) - 1)[q]]
    # l'acqua: la nostra acqua del posto per i rapporti dell'esempio
    fb = _max_vicino(A['fascia'], acq & zona_t, 24)   # l'acqua aperta del posto
    fb = np.where(fb > 0, fb, 2)
    base = PAL[np.clip(fb, 0, 4), np.clip(A['liv'], 1, 2)].astype(float)
    q = ruolo >= 9
    out[q] = _acqua_esempio(base[q], num[q])
    # il filo attaccato ai sassi: sempre i due colori di FILO_RIVA (le luci del lago lo fanno luccicare)
    attaccate = _entro(sassi_, 3)
    out[(num == filo_i) & attaccate] = FILO_RIVA[0]
    out[(num == riga_i) & attaccate] = FILO_RIVA[1]
    # sul labbro il filo di un pixel lungo la riva (com'era)
    out[acq & labbro & _entro(~acq & labbro & banca, 1)] = FILO_RIVA[0]
    piede = np.zeros((H, W), bool)
    if cf['parete']:
        # il piede della parete nell'acqua: il filo chiaro, due pixel
        sopra_ = (yy < cf['da_y']) & ~acq
        cascata_ = np.zeros((H, W), bool)
        for (a0, b0, a1, b1) in SENZA_GOBBE.get('albero', []):
            cascata_[b0:b1, a0:a1] = True
        p1 = acq & (yy >= cf['da_y']) & _sposta(sopra_, 1, 0) & ~niente & ~cascata_ & (ruolo < 0)
        p2 = acq & _sposta(p1, 1, 0) & (ruolo < 0)
        out[p2] = FILO_RIVA[1]
        out[p1] = FILO_RIVA[0]
        piede = sopra_ & _sposta(p1, -1, 0)
    img[...] = out
    return ((ruolo >= 4) & (ruolo <= 8)) | piede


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
    for t_ in RIVA.get(zona, []):                     # davanti alla riva coi sassi l'acqua scende sempre uguale
        pend[t_['da_y']:t_['a_y']] = t_['pendenza']
    A = acqua(acq, seme=97, ripida=RIPIDE[zona](*acq.shape) if zona in RIPIDE else None, pendenza=pend)
    if zona in FONDO_CALMO:                 # un lago vero: dove e' fondo il letto quasi non si vede, solo chiazze larghe
        f4 = acq & (A['fascia'] >= 4)
        A['liv'] = np.where(f4, np.clip(A['liv'], 1, 2), A['liv'])
        A['colore'] = np.where(f4[..., None], PAL[np.clip(A['fascia'], 0, 4), A['liv']], A['colore'])
    img[acq] = A['colore'][acq]
    via = sponda(img, acq, zona, A, escludi=escludi, seme=SPONDA['seme'], sp_=sp_)
    if zona in RIVA:
        rv = np.zeros(acq.shape, bool)
        for i_, t_ in enumerate(RIVA[zona]):
            rv |= _riva_ricalco(img, acq, t_, A, sp_, escludi=escludi, seme=SPONDA['seme'] + 7 * i_)
        via = via | rv
        escludi = rv if escludi is None else (escludi | rv)
    verde_acqua(img, acq, np.zeros(acq.shape, bool), escludi=escludi)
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
