"""Le ombre delle cose in piedi, vere (Bru: "facciamo delle ombre migliori"). Prima erano ellissi tutte uguali attorno
al piede, fatte sugli alberi vecchi; ora ogni cosa getta la sua ombra, calcolata dal suo disegno (i pezzi che la zona
mostra davvero, <zona>_pezzi.json), con una luce sola da in alto a sinistra (docs/ambienti.md):
  - la chioma: la sua impronta a terra, larga quanto lei e alta poco meno della meta' (il terreno si vede di sbieco),
    spostata in basso a destra di quanto la chioma e' alta; col bordo della sua sagoma (Bru: "bordi coerenti con le
    figure che le proiettano"): i lobi della cima, schiacciati, dietro e davanti (_impronta);
  - il tronco, e le cose posate (sassi, colonne, il goblin): la loro striscia, che parte dal piede e va in basso a
    destra, piu' l'impronta tonda sotto di loro;
  - dove la cosa tocca terra, un filo d'ombra piu' scuro: le radici, la base dei sassi;
  - i sassi (Bru: "sembrano sollevati da terra"): l'impronta e' bassa, con la forma del sasso, un po' piu' stretta di
    loro e spostata a destra, quasi tutta nascosta sotto: ne esce una falce in basso a destra; il contatto e' un filo
    sotto la base (prima l'ombra era una lastra scura larga quanto il sasso, staccata dalla base);
  - i sassi che levitano (sassi_volanti.py): a terra le impronte del masso e dei sassolini, centrate sotto di loro,
    senza contatto (non toccano terra);
  - le ombre che si sovrappongono non si sommano (un'ombra e' un'ombra); le cascatelle non fanno ombra.
L'ombra ha due toni (Bru: non un colore solo): il contorno un gradino giu' lungo la rampa del prato, il mezzo due, e il
contatto tre. Il contorno e' largo uguale tutt'intorno sul terreno (un sesto della mezza larghezza dell'impronta,
fino a 16 pixel), percio' sullo schermo e' meta' in su e in giu'. Sulla pietra e sulle altre rampe lo stesso; mai
sull'acqua. Bordi netti, niente scacchiera.

Sulle mappe di adesso (comparsa, guida, pasto, albero, masso; il ruscello le fa da se', ruscello_radenna.ombre) le ombre
vecchie delle cose si tolgono con precisione: si rifanno dalla configurazione della zona (le ellissi di
pasto_goblin.ombre sulle stesse cose) e dentro quelle il prato torna quello del seme della zona; le altre ombre (ai
piedi delle rupi, le scie pestate) restano. Sulle rocce, la piazza, le sponde l'ombra vecchia si toglie risalendo la
rampa di quanti gradini l'aveva scurita (dalla mappa del commit f84115f, che l'aveva ancora com'era stata fatta). La
strada la rifa' strada_zone.py con le ombre nuove.

  python3 strumenti/livelli/ombre_cose.py [zona ...]
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ruscello_radenna as rr      # noqa: E402
import pasto_goblin as pg          # noqa: E402
import ombre_nette as on           # noqa: E402
import sassi as _sassi             # noqa: E402

LIV = rr.LIV
W = 1280
RAMPA = on.RAMPA
LUCE = (0.20, 0.10)        # di quanto si sposta l'ombra per ogni pixel d'altezza: a destra e in giu'
SCHIACCIA = 0.45           # l'impronta di una chioma a terra: alta 0.45 volte la sua larghezza
# quanto scurisce (Bru: l'ombra non e' un colore solo, ne ha due: il mezzo piu' scuro e il contorno piu' chiaro):
# il contorno un gradino, il mezzo due, il contatto dove la cosa tocca terra tre
GRADINI = {1: 1, 2: 2, 3: 3}
CONTORNO = 0.16            # quanto e' largo il contorno chiaro: questa parte della mezza larghezza dell'impronta
CONTORNO_MAX = 16


def gradini(N):
    """dai livelli delle ombre (0 niente, 1 contorno, 2 mezzo, 3 contatto) ai gradini lungo la rampa"""
    return np.choose(np.clip(N, 0, 3), [0, GRADINI[1], GRADINI[2], GRADINI[3]])


SENZA_OMBRA = ('cascat', 'lago_luci')  # le cascatelle sono acqua che scende dalla rupe: niente ombra


def _allarga(m, r):
    """allarga di r pixel (a ottagono: a croce e in diagonale a passi alterni)"""
    for k in range(r):
        p = np.pad(m, 1)
        n = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        if k % 2:
            n |= p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        m = n
    return m


def _stringi(m, r):
    return ~_allarga(~m, r)


def _stringi_ellisse(m, rx, ry):
    """i pixel che hanno attorno tutta l'ellisse (rx, ry) dentro m"""
    H_, W_ = m.shape
    bx, by = int(np.ceil(rx)) + 1, int(np.ceil(ry)) + 1
    p = np.pad(m, ((by, by), (bx, bx)))
    out = m.copy()
    for dy in range(-by + 1, by):
        for dx in range(-bx + 1, bx):
            if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1:
                out &= p[by + dy:by + dy + H_, bx + dx:bx + dx + W_]
    return out


def _sagoma(f):
    a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))
    return a[..., 3] > 0


def _riduci(n, N):
    """la matrice che porta N righe (o colonne) a n, ognuna la media dei pezzi che copre"""
    M = np.zeros((n, N))
    for i in range(n):
        a0, a1 = i * N / n, (i + 1) * N / n
        for j in range(int(np.floor(a0)), min(N, int(np.ceil(a1)))):
            M[i, j] = max(0.0, min(a1, j + 1) - max(a0, j))
        M[i] /= M[i].sum()
    return M


def _impronta(m, alta, larga, liscio):
    """l'impronta a terra della sagoma m (Bru: "bordi coerenti con le figure che le proiettano"), alta x larga pixel:
    la sagoma lisciata di 'liscio' pixel (via le foglioline, restano i lobi grandi); la sua meta' di sopra (la cima coi
    suoi lobi, fino alla riga piu' larga) schiacciata a meta' altezza fa la meta' di dietro dell'impronta e, capovolta,
    quella davanti: i lobi della chioma, del cespuglio, del sasso tutt'intorno all'ombra, niente bordi dritti"""
    if liscio:
        R = liscio + 1
        m = np.pad(m, R)
        m = _stringi(_allarga(m, liscio), liscio)
        m = _allarga(_stringi(m, liscio), liscio)
        m = m[R:-R, R:-R]
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    larghe = m.sum(1)
    jm = int(np.nonzero(larghe >= larghe.max() - 1)[0].mean())
    sopra = m[:jm + 1].astype(float)
    meta = (_riduci(max(1, (alta + 1) // 2), sopra.shape[0]) @ sopra @ _riduci(larga, m.shape[1]).T) >= 0.5
    return np.concatenate([meta, meta[::-1][alta % 2:]], 0)


_CACHE = {}


def _ombra_sasso(op, px, py):
    """un sasso posato: l'impronta a terra bassa (alta un quarto della larghezza), larga poco meno di lui e spostata a
    destra (la luce viene da sinistra), quasi tutta sotto il sasso: ne esce una falce in basso a destra. Il contatto: il
    filo subito sotto la base. Due toni: il contorno di un pixel tutt'intorno chiaro, il mezzo scuro"""
    ys, xs = np.nonzero(op)
    x0c, x1c = xs.min(), xs.max()
    a = (x1c - x0c + 1) / 2.0
    b = max(1.5, 0.26 * a)
    cx = (x0c + x1c) / 2.0 - px + 0.28 * a
    cy = -0.1 * b
    rx = 0.95 * a
    # l'impronta ha la forma del sasso (la sua cima, schiacciata): un sasso a blocchi fa un'ombra a blocchi
    larga, alta = max(3, int(round(2 * rx))), max(3, int(round(2 * b)))
    imp = _impronta(op, alta, larga, 1 if a >= 8 else 0)
    ox, oy = cx - (larga - 1) / 2.0, cy - (alta - 1) / 2.0
    celle = {}
    for y, x in zip(*np.nonzero(imp)):
        celle[(int(round(ox + x)), int(round(oy + y)))] = 1
    for x in range(op.shape[1]):
        yv = np.nonzero(op[:, x])[0]
        if len(yv) and py - yv.max() <= 1:
            celle[(x - px, yv.max() - py + 1)] = 3
    k = np.array([(x, y, g) for (x, y), g in celle.items()])
    R = 3
    x0, y0 = k[:, 0].min() - R, k[:, 1].min() - R
    g = np.zeros((k[:, 1].max() - y0 + R + 1, k[:, 0].max() - x0 + R + 1), int)
    g[k[:, 1] - y0, k[:, 0] - x0] = k[:, 2]
    m = g >= 1
    mezzo = _stringi_ellisse(m, 1, 1)
    g = np.where(g >= 3, 3, np.where(mezzo, 2, np.where(m, 1, 0)))
    ys2, xs2 = np.nonzero(g)
    return {(int(x + x0), int(y + y0)): int(g[y, x]) for y, x in zip(ys2, xs2)}


def _ombra_volante(f, px, py):
    """un sasso che levita (sassi_volanti.py; la variante e' nel nome: volante_<variante>.png): il piede e' il punto del
    prato sotto il masso (py e' la riga del prato nel foglio). Sotto il masso e sotto ogni sassolino, fermi a meta' del
    loro giro, l'impronta a terra di sasso_levita.impronte (centrata sotto il corpo, piu' piccola piu' e' alto); due
    toni come le altre cose (il contorno largo un sesto della mezza larghezza), niente contatto: non tocca terra"""
    import sasso_levita as sl
    variante = os.path.splitext(os.path.basename(f))[0].split('_', 1)[1]
    mx, my = sl.MARGINE
    celle = {}
    for (cx, cy, rx, ry) in sl.impronte([(p, p['x'] + mx, p['y'] + my) for p in sl.moti(variante=variante)], py):
        x0, y0 = int(np.floor(cx - rx)) - 2, int(np.floor(cy - ry)) - 2
        yy, xx = np.mgrid[y0:int(np.ceil(cy + ry)) + 3, x0:int(np.ceil(cx + rx)) + 3]
        m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
        w = float(np.clip(round(CONTORNO * rx), 1, CONTORNO_MAX))
        g = np.where(_stringi_ellisse(m, w, max(0.75, 0.5 * w)), 2, np.where(m, 1, 0))
        for y, x in zip(*np.nonzero(g)):
            k = (int(xx[y, x]) - px, int(yy[y, x]) - py)
            celle[k] = max(celle.get(k, 0), int(g[y, x]))
    return celle


def ombra_di(f, px, py):
    """le celle d'ombra di un pezzo, rispetto al piede: (dx, dy, gradini)"""
    chiave = (f, px, py)
    if chiave in _CACHE:
        return _CACHE[chiave]
    if '/volante/' in f:
        _CACHE[chiave] = _ombra_volante(f, px, py)
        return _CACHE[chiave]
    op = _sagoma(f)
    Hs, Ws = op.shape
    nome = os.path.basename(f)
    if os.path.splitext(nome)[0] in _sassi.SASSI:
        _CACHE[chiave] = _ombra_sasso(op, px, py)
        return _CACHE[chiave]
    largo = op.sum(1)
    celle = {}
    largo_impronta = 4.0

    def metti(x, y, g):
        k = (int(round(x)), int(round(y)))
        if celle.get(k, 0) < g:
            celle[k] = g
    # la parte che fa da chioma: negli alberi le righe in alto fin dove la sagoma si stringe (il tronco); nelle altre
    # cose tutta la sagoma
    if 'albero' in nome:
        jmax = int(largo.argmax())
        fine = jmax + int(np.argmax(largo[jmax:] < 0.5 * largo.max())) if (largo[jmax:] < 0.5 * largo.max()).any() \
            else Hs
        chioma = op.copy(); chioma[fine:] = False
    else:
        chioma = op.copy()
    tronco = op & ~chioma
    ys, xs = np.nonzero(chioma)
    foglie = 'albero' in nome or 'cespugli' in nome
    if len(ys):
        jc = (ys.max() + ys.min()) / 2.0
        hc = py - jc                         # l'impronta a terra, spostata di quanto la cosa e' alta (nel mezzo)
        # l'impronta a terra di una chioma (o di una cosa posata): larga quanto lei e alta poco meno della meta' (il
        # terreno visto di sbieco), con la forma della sua sagoma (_impronta: i lobi della chioma, del cespuglio)
        x0c, x1c = int(xs.min()), int(xs.max())
        a = (x1c - x0c + 1) / 2.0
        largo_impronta = a
        cx = (x0c + x1c) / 2.0 - px + hc * LUCE[0]
        cy = hc * LUCE[1]
        larga, alta = x1c - x0c + 1, max(3, int(round(2 * SCHIACCIA * a)))
        imp = _impronta(chioma, alta, larga, 2 if foglie and a >= 18 else 1)
        ox, oy = cx - (larga - 1) / 2.0, cy - (alta - 1) / 2.0
        for y, x in zip(*np.nonzero(imp)):
            metti(ox + x, oy + y, 1)
    # il tronco e le cose posate: la striscia (ogni pixel cade a terra spostato di quanto e' alto)
    alto = tronco if 'albero' in nome else op
    for y, x in zip(*np.nonzero(alto)):
        h = py - y
        metti(x - px + h * LUCE[0], h * LUCE[1], 1)
    # il contatto: sotto la base, il piu' scuro. Sotto i cespugli una riga sola e solo dove le foglie toccano terra
    # (la base e' piantata nell'erba a tratti, arbusti_fusi.py): niente riga scura dritta sotto tutto il cespuglio
    if 'cespugli' in nome:
        for x in range(Ws):
            yv = np.nonzero(op[:, x])[0]
            if len(yv) and yv.max() >= py:
                metti(x - px, 1, 3)
    else:
        for y, x in zip(*np.nonzero(op)):
            if py - y <= 2:
                for dx, dy in ((0, 1), (1, 1), (1, 2), (0, 2)):
                    metti(x - px + dx, dy, 3)
    # il bordo dell'ombra liscio, coi lobi grandi della chioma ma senza le foglioline (sul prato a macchie un bordo
    # frastagliato si perde); niente buchi dentro, niente pixel soli
    if celle:
        k = np.array([(x, y, g) for (x, y), g in celle.items()])
        R = 4
        x0, y0 = k[:, 0].min() - R, k[:, 1].min() - R
        g = np.zeros((k[:, 1].max() - y0 + R + 1, k[:, 0].max() - x0 + R + 1), int)
        g[k[:, 1] - y0, k[:, 0] - x0] = k[:, 2]
        r = 1                                   # i lobi restano: si chiudono solo i buchi di un pixel
        m = g >= 1
        m = _stringi(_allarga(m, r), r) | (g >= 3)
        for _ in range(2):
            n = on._vicini(m)
            m = (m | (n >= 3)) & ~(m & (n <= 1))
        # il mezzo piu' scuro: l'ombra ristretta del contorno (largo uguale tutt'intorno sul terreno: sullo schermo
        # meta' in su e in giu', il terreno visto di sbieco)
        w = float(np.clip(round(CONTORNO * largo_impronta), 1, CONTORNO_MAX))
        mezzo = _stringi_ellisse(m, w, max(0.75, 0.5 * w))
        g = np.where(g >= 3, 3, np.where(mezzo, 2, np.where(m, 1, 0)))
        ys2, xs2 = np.nonzero(g)
        celle = {(int(x + x0), int(y + y0)): int(g[y, x]) for y, x in zip(ys2, xs2)}
    _CACHE[chiave] = celle
    return celle


def campo_nuovo(pezzi, H, W_=W):
    """le ombre nuove di tutte le cose della zona (lista come in <zona>_pezzi.json): 0 niente, 1 il contorno, 2 il
    mezzo, 3 il contatto (dove si sovrappongono vince il piu' scuro: non si sommano)"""
    giu = np.zeros((H, W_), int)
    for (f, fx, fy, px, py) in pezzi:
        if any(k in os.path.basename(f) for k in SENZA_OMBRA):
            continue
        for (dx, dy), g in ombra_di(f, px, py).items():
            x, y = fx + dx, fy + dy
            if 0 <= x < W_ and 0 <= y < H and giu[y, x] < g:
                giu[y, x] = g
    return giu


# ---------------------------------------------------------------- le ombre vecchie
# l'albero della demo e' quello del commit 0372a8b (scene_pianure di allora): le sue cose, per rifarne le ombre vecchie
ALBERO_0372 = {
    'alberi': [('albero_alto_dritto_1', 96, 150), ('albero_alto_dritto_3', 300, 118), ('albero_alto_4', 54, 420),
               ('albero_alto_2', 150, 700), ('albero_alto_1', 380, 712), ('albero_alto_3', 1236, 470),
               ('albero_alto_4', 1180, 712), ('albero_alto_dritto_2', 1160, 150), ('albero_alto_dritto_1', 830, 96),
               ('cespuglio_1', 240, 330), ('cespuglio_2', 330, 560), ('cespuglietto_1', 700, 640),
               ('cespuglio_2', 1210, 330), ('cespuglietto_1', 900, 700), ('cespuglio_1', 1236, 640),
               ('cespuglietto_1', 940, 200), ('cespuglio_2', 704, 300)],
    'sassi': [('sasso_4', 420, 450), ('sassolino_2', 436, 456), ('sasso_5', 1110, 560), ('sassolino_1', 1124, 566),
              ('masso_basso_4', 210, 520), ('sasso_2', 950, 600), ('sasso_4', 1084, 344)],
    'nuovi': [('cascatella', 1010, 314, (0, 0)), ('albero_alto_gigante', 846, 372, (30, 9)),
              ('slime', 742, 486, (11, 4)), ('coniglio_1', 806, 432, (0, 0)), ('coniglio_2', 836, 446, (0, 0))],
}


def tutte_vecchie(zona):
    """le cose come le aveva il costruttore della zona quando ha fatto le ombre della mappa"""
    if zona in ('comparsa', 'guida'):
        import arrivo
        return arrivo.impiedi(arrivo.ZONE[zona])
    if zona == 'pasto':
        return pg.impiedi()
    import scene_pianure as sp
    return sp.impiedi(sp.config_masso() if zona == 'masso' else ALBERO_0372)


def campo_vecchio(tutte, H, W_=W):
    """le ombre vecchie come le faceva pasto_goblin.ombre (col nucleo, l'anello a scacchiera e il retino), e dove
    potevano stare"""
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    E = np.zeros((H, W_), int)
    O = np.zeros((H, W_), bool)

    def ellisse(cx, cy, rx, ry):
        x0, x1 = max(0, int(cx - rx - 2)), min(W_, int(cx + rx + 3))
        y0, y1 = max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))
        if x0 >= x1 or y0 >= y1:
            return None
        yy, xx = np.mgrid[y0:y1, x0:x1]
        return (slice(y0, y1), slice(x0, x1)), ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2, yy, xx
    for (n, f, fx, fy, piede, imp) in tutte:
        w = Image.open(os.path.join(LIV, f)).size[0]
        if 'albero' in n or 'cespugli' in n:
            r = ellisse(fx + 5, fy - 3, 0.56 * w, 0.24 * w)
            if r:
                sl, e, yy, xx = r
                dentro = e + bayer[yy % 4, xx % 4] * 0.3 < 0.55
                E[sl] += (e <= 1) & (dentro | ((xx + yy) % 2 == 0))
                O[sl] |= e <= 1.08
        rx = max(5.0, 0.32 * w); ry = max(2.5, rx * 0.32); cx, cy = fx + 3, fy - 1
        if 'albero_alto' in n:
            rx, ry = max(13.0, 0.13 * w), 6.0
        if n == 'goblin':
            rx, ry = 13.0, 4.0
        if n == 'preda':
            rx, ry, cx, cy = 34.0, 6.0, fx + 2, fy - 6
        r = ellisse(cx, cy, rx, ry)
        if r:
            sl, e, yy, xx = r
            E[sl] += np.where(e < 0.55, 2, np.where(e <= 1, 1, 0))
            O[sl] |= e <= 1.2
    return E, O


# ---------------------------------------------------------------- le rampe: su e giu'
def _rampa_di(q):
    """per ogni pixel: la rampa (numero), il gradino e il massimo di gradini, se il colore sta su una rampa"""
    pg.scendi(np.zeros((1, 1, 3)), 0)
    rampe, chiavi = [], {}
    for col, (r, i, mx) in pg.RAMPE.items():
        k = id(r)
        if k not in chiavi:
            chiavi[k] = len(rampe); rampe.append(r)
    quale = np.full(q.shape[:2], -1); grad = np.zeros(q.shape[:2], int); mass = np.zeros(q.shape[:2], int)
    for col, (r, i, mx) in pg.RAMPE.items():
        m = np.all(q == np.array(col), -1)
        quale[m] = chiavi[id(r)]; grad[m] = i; mass[m] = mx
    return rampe, quale, grad, mass


def sposta(img, passi, dove):
    """i pixel di 'dove' salgono (passi < 0) o scendono (passi > 0) lungo la rampa del loro colore"""
    q = np.rint(img).astype(int)
    rampe, quale, grad, mass = _rampa_di(q)
    m = dove & (quale >= 0) & (passi != 0)
    out = q.copy()
    for k, r in enumerate(rampe):
        mk = m & (quale == k)
        if mk.any():
            p = np.clip(passi[mk], -mass[mk], mass[mk])
            out[mk] = np.rint(r[np.clip(grad[mk] - p, 0, len(r) - 1)]).astype(int)
    return out


# ---------------------------------------------------------------- la zona
def _fascia_rupi(prato, T, O, acqua, pietra):
    """dentro le ombre vecchie delle cose: la fascia scura ai piedi delle rupi, com'e' fuori (per quante righe sotto la
    parete, quanti gradini)"""
    H, W_ = prato.shape
    su = np.full((H, W_), 99)                      # quante righe sopra c'e' la parete (la pietra della rupe)
    parete = ~prato & ~acqua & pietra
    for y in range(1, H):
        su[y] = np.where(parete[y - 1], 1, np.minimum(su[y - 1] + 1, 99))
    su[~prato] = 99
    out = np.zeros((H, W_), int)
    for d in range(1, 7):
        fuori = prato & ~O & (su == d)
        if fuori.sum() > 30:
            v = int(np.round(np.median(T[fuori])))
            out[prato & O & (su == d)] = v
    return out


def rifai(zona, prima='f84115f'):
    import strada_zone as szn
    fm = os.path.join(LIV, zona + '.png')
    C = np.asarray(Image.open(fm).convert('RGB')).astype(int)
    rifatto = np.zeros(C.shape[:2], bool)              # dipinto di nuovo qui sotto: niente ombre vecchie da togliere
    if zona == 'albero':
        # il torrente sopra la rupe largo come quello sotto (torrente_albero.py), prima delle ombre e dell'acqua
        import torrente_albero as ta
        C, nuova = ta.allarga(C)
        # a destra la rupe di massi e il lago sotto la cascata (lago_albero.py)
        import lago_albero as la
        C, via = la.lago(C)
        la.rifai_passi(nuova | via)
        rifatto = nuova | via | la.bocca()
    H = C.shape[0]
    R = on.prato_rifatto(zona, H)
    kC, kR = on._indici(C), on._indici(R)
    prato = (kC >= 0) & (kR >= 0)
    # la strada: la rifa' strada_zone con le ombre nuove
    K = szn.corridoio(zona, C) if zona in szn.ZONE else np.zeros((H, W), bool)
    E, O = campo_vecchio(tutte_vecchie(zona), H)
    pezzi = json.load(open(os.path.join(LIV, zona + '_pezzi.json'), encoding='utf-8'))['pezzi']
    N = campo_nuovo(pezzi, H)
    N = gradini(N)
    import scene_pianure as sp
    acqua = np.zeros((H, W), bool)
    for c in [tuple(int(v) for v in c) for c in rr.AQ_NUOVA] + [tuple(c) for c in sp.ACQUA.values()]:
        acqua |= np.all(C == np.array(c), -1)
    N[acqua] = 0
    # le ombre che non sono delle cose (ai piedi delle rupi, le scie): fuori dalle ellissi vecchie restano; dentro, la
    # fascia delle rupi si rifa' com'e' fuori
    T = np.where(prato & ~O & (kR >= kC), kR - kC, 0)
    rampe, quale, _, _ = _rampa_di(C)
    pietra = np.zeros((H, W), bool)
    import tavolozza as _tav
    for c in _tav.tavolozze()['pietra']:
        pietra |= np.all(C == np.rint(np.array(c)).astype(int), -1)
    T = np.where(prato & O, _fascia_rupi(prato, T, O, acqua, pietra), T)
    out = C.copy()
    pul = prato & ~K & (kR >= kC)
    out[pul] = RAMPA[np.clip(kR[pul] - np.maximum(T[pul], N[pul]), 0, 4)]
    # i pixel del prato piu' chiari del prato rifatto (non sono il prato del seme): restano, con l'ombra nuova sopra
    chiari = prato & ~K & (kR < kC)
    out = np.where(chiari[..., None], sposta(out, N, chiari), out)
    # le altre rampe (pietra, rocce, piazza, sponde): via l'ombra vecchia (dalla mappa di prima della pulizia, dove
    # l'ombra vecchia c'era) e su quella nuova
    altro = ~prato & ~K & ~acqua
    if (E > 0).any():
        import io, subprocess
        P = np.asarray(Image.open(io.BytesIO(subprocess.run(
            ['git', '-C', os.path.join(QUI, '..', '..'), 'show', '%s:art/livelli/%s.png' % (prima, zona)],
            capture_output=True, check=True).stdout)).convert('RGB')).astype(int)
        vecchia = altro & (E > 0) & ~rifatto
        out = np.where(vecchia[..., None], sposta(P, -E, vecchia), out)
    out = np.where(altro[..., None], sposta(out, N, altro), out)
    altri = on.scacchi_via(out)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(fm)
    print(zona, 'ombre nuove', int((N > 0).sum()), 'px (mezzo', int((N >= GRADINI[2]).sum()), ', contatto',
          int((N >= GRADINI[3]).sum()), '); prato rifatto',
          int(pul.sum()), '; altre rampe', int((altro & ((E > 0) | (N > 0))).sum()), '; scacchiere', altri)
    if zona in szn.ZONE:
        szn.posa(zona, giu=N)
    # l'acqua ferma (l'albero): il letto visibile, le fasce, le sponde di sabbia (acque.py); dove non c'e' acqua niente
    import acque
    acque.statica(zona)
    return N


if __name__ == '__main__':
    for z in (sys.argv[1:] or ['comparsa', 'guida', 'pasto', 'albero', 'masso']):
        rifai(z)
