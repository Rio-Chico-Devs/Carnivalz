"""Le tessere della caverna dal foglio 152 di Bru ("quando siamo all'interno di edifici o caverne dobbiamo avere una
texture come questa ... voglio che abbiamo lo stesso identico tileset che useremo per l'interno caverna goblin. mi
raccomando UGUALE").

Il foglio ha i blocchi su una griglia di 28.75 pixel, con le linee della griglia (chiare, larghe due pixel) disegnate
sopra: le pareti dritte (sud, est, nord, ovest), gli angoli esterni e interni, la roccia vista da sopra e i divisori,
i pavimenti, l'ombra fra pavimento e parete, i canali d'acqua. Una volta, dal foglio
(python3 -I strumenti/livelli/tessere_caverna.py FOGLIO):
- dentro ogni blocco via le linee della griglia: ogni linea e' un velo chiaro steso sul disegno; colonna per colonna
  (la linea e due pixel per parte) si misura quanto e' fitto e lo si toglie, cosi' sotto resta il disegno con la sua
  grana; le linee del bordo del blocco prendono quello di dentro;
- i colori: il foglio e' morbido (sfumato come un'immagine ingrandita); i suoi colori si riducono a una tavolozza
  (i 64 colori che lo riassumono meglio, contando di piu' i colori rari: il verde delle piante e del muschio) e ogni
  pixel prende il piu' vicino: i bordi diventano a scaletta, netti, e
  le forme restano quelle (stessa misura del foglio, un pixel del foglio un pixel del gioco); via i pixel soli;
- esce terreni/caverna_tessere.png: i blocchi puliti, ognuno al suo posto come nel foglio, trasparente fuori dai
  blocchi (scritte e sfondo del foglio no). I riquadri dei blocchi sono BLOCCHI qui sotto.
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
TERRENI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'terreni')
USCITA = os.path.join(TERRENI, 'caverna_tessere.png')
LUM = np.array([0.299, 0.587, 0.114])
PASSO = 28.75                       # la griglia del foglio
COLORI = 64
RESTO = 16                                 # quanto differisce al piu' un resto di linea dai pixel attorno
LINEA = np.array([212.0, 222.0, 216.0])   # il colore delle linee della griglia (misurato dove passano sul buio e sui
                                           # ciottoli)
# i blocchi (x0, y0, x1, y1): le linee del loro bordo comprese
BLOCCHI = {
    'sud': (28, 115, 258, 230), 'est': (316, 115, 431, 230),
    'nord': (28, 287, 258, 402), 'ovest': (316, 287, 431, 402),
    'fuori_no': (518, 115, 691, 230), 'fuori_ne': (720, 115, 835, 230),
    'fuori_so': (518, 287, 691, 402), 'fuori_se': (720, 287, 835, 402),
    'dentro_no': (863, 115, 979, 230), 'dentro_ne': (1008, 115, 1123, 230),
    'dentro_so': (863, 287, 979, 402), 'dentro_se': (1008, 287, 1123, 402),
    'roccia_1': (28, 489, 144, 605), 'roccia_2': (172, 489, 287, 604), 'roccia_3': (316, 489, 431, 604),
    'divisorio_1': (460, 489, 575, 604), 'divisorio_2': (604, 489, 662, 604), 'divisorio_3': (691, 489, 777, 604),
    'pavimento_1': (28, 691, 143, 806), 'pavimento_2': (172, 691, 287, 806),
    'pavimento_3': (316, 691, 431, 806), 'pavimento_4': (460, 691, 575, 806),
    'ombra_1': (604, 691, 691, 806), 'ombra_2': (720, 691, 806, 806),
    'acqua_1': (864, 489, 979, 604), 'acqua_2': (1008, 489, 1123, 604),
    'acqua_3': (864, 691, 979, 806), 'acqua_4': (1008, 691, 1123, 806),
}


def _creste(L, asse):
    # dove passa una linea della griglia: la colonna (o riga) piu' chiara di quelle a tre pixel, lungo tutto il blocco
    if asse == 1:
        c = np.median(L[:, 3:-3] - 0.5 * (L[:, :-6] + L[:, 6:]), 0)
    else:
        c = np.median(L[3:-3, :] - 0.5 * (L[:-6, :] + L[6:, :]), 1)
    return [i + 3 for i in range(len(c)) if c[i] > 6 and c[i] == c[max(0, i - 3):i + 4].max()]


def pulisci(a, b):
    """il blocco b del foglio a senza le linee della griglia"""
    x0, y0, x1, y1 = b
    blk = a[y0:y1 + 1, x0:x1 + 1].copy()
    h, w = blk.shape[:2]
    # il bordo del blocco: le due righe e colonne di fuori prendono quelle subito dentro
    blk[:2] = blk[3]; blk[-2:] = blk[-4]
    blk[:, :2] = blk[:, 3:4]; blk[:, -2:] = blk[:, -4:-3]
    # dentro: la linea e' un velo chiaro steso sopra il disegno (pixel = (1 - a) disegno + a LINEA); per ogni colonna
    # della linea (e due per parte) si stima quanto e' fitto il velo (a) e lo si toglie: sotto resta il disegno vero,
    # con la sua grana (una via di mezzo fra i due lati lascerebbe una riga liscia, che si vede)
    def togli(colonna, ref):
        num = ((colonna - ref) * (LINEA - ref)).sum(-1)
        den = ((LINEA - ref) ** 2).sum(-1)
        ok = den > 60.0 ** 2
        if ok.sum() < 8:
            return colonna
        a = float(np.clip(np.median(num[ok] / den[ok]), 0.0, 0.6))
        return (colonna - a * LINEA) / (1 - a) if a > 0.02 else colonna
    # quello che resta della linea e' una riga debole, larga un pixel o due: dove un pixel della fascia differisce
    # poco (meno di RESTO) dalla mediana dei cinque attorno, di traverso alla linea, prende la mediana; i salti forti
    # (le fessure vere fra le colonne) restano
    L = blk @ LUM
    colonne = [x for x in _creste(L, 1) if 6 <= x < w - 6]
    for x in colonne:
        ref = 0.5 * (blk[:, x - 3] + blk[:, x + 3])
        for d in (-2, -1, 0, 1, 2):
            blk[:, x + d] = togli(blk[:, x + d], ref)
    L = blk @ LUM
    righe = [y for y in _creste(L, 0) if 6 <= y < h - 6]
    for y in righe:
        ref = 0.5 * (blk[y - 3] + blk[y + 3])
        for d in (-2, -1, 0, 1, 2):
            blk[y + d] = togli(blk[y + d], ref)
    for x in colonne:
        for c in range(x - 2, x + 3):
            med = np.median(blk[:, c - 2:c + 3], 1)
            poco = np.abs((blk[:, c] - med) @ LUM) < RESTO
            blk[poco, c] = med[poco]
    for y in righe:
        for r in range(y - 2, y + 3):
            med = np.median(blk[r - 2:r + 3], 0)
            poco = np.abs((blk[r] - med) @ LUM) < RESTO
            blk[r, poco] = med[poco]
    return np.clip(blk, 0, 255)


def tavolozza(px, k, giri=24, seme=5):
    """i k colori che riassumono meglio px (k-medie)"""
    rng = np.random.default_rng(seme)
    c = px[rng.choice(len(px), k, replace=False)].copy()
    for _ in range(giri):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        j = d.argmin(1)
        for i in range(k):
            m = j == i
            if m.any():
                c[i] = px[m].mean(0)
    return np.round(c)


def netto(blk, pal):
    """ogni pixel il colore della tavolozza piu' vicino; via i pixel soli (diversi da tutti e quattro i vicini, che
    sono uguali fra loro)"""
    h, w = blk.shape[:2]
    j = ((blk.reshape(-1, 1, 3) - pal[None]) ** 2).sum(-1).argmin(1).reshape(h, w)
    s, g, o, e = np.roll(j, -1, 0), np.roll(j, 1, 0), np.roll(j, 1, 1), np.roll(j, -1, 1)
    solo = (s == g) & (g == o) & (o == e) & (j != s)
    solo[[0, -1], :] = False; solo[:, [0, -1]] = False
    j = np.where(solo, s, j)
    return pal[j]


def fai(fp):
    a = np.asarray(Image.open(fp).convert('RGB')).astype(float)
    puliti = {n: pulisci(a, b) for n, b in BLOCCHI.items()}
    tutti = np.concatenate([p.reshape(-1, 3) for p in puliti.values()])
    # i colori rari contano di piu': ogni pixel pesa uno sulla radice di quanti hanno un colore come il suo
    q = (tutti // 16).astype(int)
    chiave = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    peso = 1.0 / np.sqrt(np.bincount(chiave)[chiave])
    rng = np.random.default_rng(3)
    pal = tavolozza(tutti[rng.choice(len(tutti), 40000, replace=False, p=peso / peso.sum())], COLORI)
    out = np.zeros((a.shape[0], a.shape[1], 4), np.uint8)
    for n, (x0, y0, x1, y1) in BLOCCHI.items():
        out[y0:y1 + 1, x0:x1 + 1, :3] = netto(puliti[n], pal).astype(np.uint8)
        out[y0:y1 + 1, x0:x1 + 1, 3] = 255
    Image.fromarray(out, 'RGBA').save(USCITA)
    print('caverna_tessere.png', len(BLOCCHI), 'blocchi,', COLORI, 'colori')


if __name__ == '__main__':
    fai(sys.argv[1])


# ---------------------------------------------------------------- le tessere pulite, da usare
CELLA = PASSO
BUIO, ROCCIA, PAVIMENTO, ACQUA, VERDE = range(5)
_T = None


def foglio():
    """il foglio pulito (RGBA, float)"""
    global _T
    if _T is None:
        _T = np.asarray(Image.open(USCITA).convert('RGBA')).astype(float)
    return _T


def classi(rgb):
    """di che cosa e' ogni pixel: buio (lo sfondo del foglio), roccia, pavimento, acqua, verde"""
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = rgb[..., :3] @ LUM
    buio = (lum < 58) & (R - B < 18)
    verde = (G > R + 8) & (G > B + 8)
    acqua = (G - R > 25) & (B - R > 15) & ~verde
    pav = (G >= R - 4) & (lum >= 66) & ~verde & ~acqua & ~buio      # le crepe (piu' scure) no
    cl = np.full(rgb.shape[:2], ROCCIA, int)
    cl[buio] = BUIO
    cl[pav] = PAVIMENTO
    cl[acqua] = ACQUA
    cl[verde] = VERDE
    return cl


def blocco(nome):
    """il blocco del foglio: colori (RGBA) e classi"""
    x0, y0, x1, y1 = BLOCCHI[nome]
    a = foglio()[y0:y1 + 1, x0:x1 + 1].copy()
    return a, classi(a)


# ---------------------------------------------------------------- i pezzi delle pareti
def _componenti(m):
    """le componenti 4-connesse di m: etichette e grandezze"""
    h, w = m.shape
    lab = np.zeros((h, w), int)
    gr = [0]
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        lab[y0, x0] = len(gr)
        pila, k = [(y0, x0)], 0
        while pila:
            y, x = pila.pop()
            k += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = len(gr)
                    pila.append((yy, xx))
        gr.append(k)
    return lab, np.array(gr)


_PEZZI = {}
# dove si misura, per gli angoli, la riga o la colonna dove comincia il pavimento: sul tratto dritto del pezzo
# (colonne x0-x1 per 'su' e 'giu', righe y0-y1 per 'sx' e 'dx')
MISURE = {
    'fuori_no': {'su': (118, 174), 'sx': (100, 116)}, 'fuori_ne': {'su': (0, 40), 'dx': (100, 116)},
    'fuori_so': {'giu': (118, 174), 'sx': (0, 16)}, 'fuori_se': {'giu': (0, 40), 'dx': (0, 16)},
}


def pezzo(nome):
    """un pezzo di parete: i colori (RGBA, trasparente dove c'e' il pavimento o il buio del foglio), il muro grande
    (la roccia attaccata) e le righe e colonne dove comincia il pavimento: 'su' (il pavimento sotto la parete),
    'giu' (il pavimento sopra il ciglio), 'sx' (il pavimento a destra della cresta), 'dx' (a sinistra)"""
    if nome in _PEZZI:
        return _PEZZI[nome]
    a, cl = blocco(nome)
    roba = (cl == ROCCIA) | (cl == VERDE) | (cl == ACQUA)
    lab, gr = _componenti(roba)
    muro = lab == gr[1:].argmax() + 1
    h, w = muro.shape
    # pieno: il muro e i sassi (tondi, non i trattini rimasti della griglia nel buio)
    pieno = muro.copy()
    for i in range(1, len(gr)):
        if gr[i] >= 30:
            ys, xs = np.nonzero(lab == i)
            if ys.max() - ys.min() >= 4 and xs.max() - xs.min() >= 4:
                pieno |= lab == i
    a[..., 3] = np.where(pieno, 255, 0)
    pav = cl == PAVIMENTO
    mis = MISURE.get(nome, {})

    def _med(v):
        v = [x for x in v if x is not None]
        return int(round(float(np.median(v)))) if v else None

    def _colonne(k):
        c0, c1 = mis.get(k, (0, w))
        return range(c0, min(c1, w))

    def _righe(k):
        r0, r1 = mis.get(k, (0, h))
        return range(r0, min(r1, h))
    cols = [np.nonzero(muro[:, c])[0] for c in range(w)]
    rows = [np.nonzero(muro[r])[0] for r in range(h)]
    ap = {
        'su': _med([cols[i].max() + 1 for i in _colonne('su')
                    if len(cols[i]) and cols[i].max() + 1 < h and pav[cols[i].max() + 1:, i].any()]),
        'giu': _med([cols[i].min() for i in _colonne('giu')
                     if len(cols[i]) and cols[i].min() > 0 and pav[:cols[i].min(), i].any()]),
        'sx': _med([rows[j].max() + 1 for j in _righe('sx')
                    if len(rows[j]) and rows[j].max() + 1 < w and pav[j, rows[j].max() + 1:].any()]),
        'dx': _med([rows[j].min() for j in _righe('dx')
                    if len(rows[j]) and rows[j].min() > 0 and pav[j, :rows[j].min()].any()]),
    }
    _PEZZI[nome] = (a, cl, muro, ap)
    return _PEZZI[nome]


# ---------------------------------------------------------------- la caverna fatta con le tessere
_LASTRE = {}


def _lastra(nome):
    """una lastra di roccia del foglio: solo la lastra (la parte grande attaccata), via i segni sparsi nel buio"""
    if nome not in _LASTRE:
        a, cl = blocco(nome)
        lab, gr = _componenti(cl != BUIO)
        op = lab == gr[1:].argmax() + 1
        _LASTRE[nome] = (a[..., :3], op)
    return _LASTRE[nome]


def roccia_sopra(W, H, rng, dove=None):
    """la roccia vista da sopra, continua (come nello screenshot 151 di Bru, dove fuori dal pavimento e' tutta roccia):
    la trama delle lastre del foglio, presa dal loro mezzo (senza l'orlo tondo e senza il buio attorno), cucita a pezze
    senza giunture"""
    fonti = []
    for n in ('roccia_1', 'roccia_2', 'roccia_3'):
        a, op = _lastra(n)
        ys, xs = np.nonzero(op)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        m = 16
        fonti.append(a[y0 + m:y1 - m, x0 + m:x1 - m])
    return trama(fonti, W, H, rng, dove=dove, P=32, O=8, scelta=6)


def lastre(W, H, rng, passo=96, mosso=12):
    """la roccia vista da sopra: le lastre del foglio (coi bordi tondi e il buio attorno) sparse a griglia mossa, una
    sopra l'altra; poi una seconda mano, spostata di mezzo passo, che riempie solo i buchi rimasti; sotto, il buio del
    foglio (resta nelle fessure fra le lastre)"""
    fondo = blocco('sud')[0][2, 2, :3]
    out = np.zeros((H, W, 3))
    out[:] = fondo
    coperto = np.zeros((H, W), bool)
    nomi = ['roccia_1', 'roccia_2', 'roccia_1', 'roccia_2', 'roccia_3']
    for mano in (0, 1):
        for gy in range(-1, H // passo + 2):
            dx_riga = int(rng.integers(0, passo))
            for gx in range(-1, W // passo + 2):
                a, op = _lastra(nomi[int(rng.integers(len(nomi)))])
                x0 = gx * passo + dx_riga + int(rng.integers(-mosso, mosso + 1)) - 8 + mano * passo // 2
                y0 = gy * passo + int(rng.integers(-mosso, mosso + 1)) - 8 + mano * passo // 2
                ys, xs = np.nonzero(op)
                X, Y = xs + x0, ys + y0
                ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
                ys, xs, X, Y = ys[ok], xs[ok], X[ok], Y[ok]
                if mano == 1:
                    buco = ~coperto[Y, X]
                    if buco.mean() < 0.35:            # la seconda mano solo dove c'e' un buco grande
                        continue
                    ys, xs, X, Y = ys[buco], xs[buco], X[buco], Y[buco]
                out[Y, X] = a[ys, xs]
                coperto[Y, X] = True
    return out


def _taglio(e):
    """la strada dall'alto in basso dove e (righe x colonne) e' piu' piccolo: per ogni riga la colonna del taglio
    (a sinistra il vecchio, da li' in poi il nuovo)"""
    h, w = e.shape
    c = e.copy()
    for r in range(1, h):
        sx = np.r_[np.inf, c[r - 1][:-1]]
        dx = np.r_[c[r - 1][1:], np.inf]
        c[r] += np.minimum(c[r - 1], np.minimum(sx, dx))
    via = np.zeros(h, int)
    via[-1] = int(c[-1].argmin())
    for r in range(h - 2, -1, -1):
        j = via[r + 1]
        lo, hi = max(0, j - 1), min(w, j + 2)
        via[r] = lo + int(c[r, lo:hi].argmin())
    return via


def trama(fonti, W, H, rng, dove=None, P=48, O=10, scelta=8):
    """una trama senza giunture fatta coi pezzi delle fonti, come si cuce una coperta a pezze: ogni pezza quadrata
    (presa dalle fonti dove somiglia di piu' a quello che ha gia' attorno) si sovrappone alle vicine e si taglia
    lungo la strada dove i colori differiscono meno. 'dove': solo le pezze che servono"""
    cand = np.array([f[y:y + P, x:x + P] for f in fonti
                     for y in range(0, f.shape[0] - P + 1, 3) for x in range(0, f.shape[1] - P + 1, 3)], np.float32)
    out = np.zeros((H + P, W + P, 3), np.float32)
    fatto = np.zeros((H + P, W + P), bool)
    passo = P - O
    for y in range(0, H, passo):
        for x in range(0, W, passo):
            if dove is not None and not dove[max(0, y - O):y + P + O, max(0, x - O):x + P + O].any():
                continue
            reg = out[y:y + P, x:x + P]
            m = fatto[y:y + P, x:x + P]
            if not m.any():
                reg[:] = cand[int(rng.integers(len(cand)))]
                fatto[y:y + P, x:x + P] = True
                continue
            d = (((cand - reg[None]) ** 2).sum(-1) * m[None]).sum((1, 2))
            k = np.argsort(d)[:scelta]
            c = cand[k[int(rng.integers(len(k)))]]
            err = ((c - reg) ** 2).sum(-1)
            prendi = np.ones((P, P), bool)
            if m[:, :O].all():                                  # il taglio con la pezza di sinistra
                for r, j in enumerate(_taglio(err[:, :O])):
                    prendi[r, :j] = False
            if m[:O, :].all():                                  # e con quella di sopra
                for cc, j in enumerate(_taglio(err[:O, :].T)):
                    prendi[:j, cc] = False
            prendi |= ~m
            reg[prendi] = c[prendi]
            fatto[y:y + P, x:x + P] = True
    return out[:H, :W].astype(float)


def _celle(n):
    return [int(round(k * CELLA)) for k in range(n + 1)]


def striscia(nome, lung, asse, rng, dalla_fine=False):
    """una striscia lunga 'lung' fatta con le celle del pezzo una dopo l'altra (asse 1: colonne, la parete corre in
    orizzontale; asse 0: righe, in verticale): le colonne di roccia del foglio sono larghe una cella e le fessure
    stanno sul bordo delle celle, quindi si attaccano bene; di solito la cella dopo e' quella che viene dopo nel foglio,
    ogni tanto un'altra. 'dalla_fine': la striscia finisce su un bordo di cella (taglia all'inizio)"""
    a = pezzo(nome)[0]
    n = int(round(a.shape[asse] / CELLA))
    b = _celle(n)
    pezzi, tot = [], 0
    i = int(rng.integers(n))
    while tot < lung:
        seg = a[:, b[i]:b[i + 1]] if asse == 1 else a[b[i]:b[i + 1]]
        pezzi.append(seg)
        tot += seg.shape[asse]
        i = (i + 1) % n if rng.random() < 0.75 else int(rng.integers(n))
    s = np.concatenate(pezzi, asse)
    taglio = slice(tot - lung, tot) if dalla_fine else slice(0, lung)
    return s[:, taglio] if asse == 1 else s[taglio]


def _incolla(muro, a, x, y, fuori=None):
    """il pezzo a (RGBA) sul muro in (x, y), dove e' pieno; 'fuori': solo dove e' vero (le creste e i cigli stanno
    sulla roccia, non entrano nel pavimento)"""
    H, W = muro.shape[:2]
    h, w = a.shape[:2]
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if X0 >= X1 or Y0 >= Y1:
        return
    pa = a[Y0 - y:Y1 - y, X0 - x:X1 - x]
    reg = muro[Y0:Y1, X0:X1]
    op = pa[..., 3] > 0
    if fuori is not None:
        op &= fuori[Y0:Y1, X0:X1]
    reg[op] = pa[op]


def _incolla_cucito(muro, a, x, y, lati, B=16, morbido=False):
    """l'angolo a (RGBA, col suo buio e il suo pavimento trasparenti) sul muro in (x, y): nel suo riquadro comanda
    lui, tranne verso i lati attaccati alle strisce ('sx', 'dx', 'su', 'giu'), dove il passaggio dalla striscia
    all'angolo segue la strada, larga B pixel, dove i due differiscono meno. 'morbido': dove l'angolo e' vuoto resta
    quello che c'era (il pezzo del foglio finisce prima della striscia: sotto si vede la striscia)"""
    H, W = muro.shape[:2]
    h, w = a.shape[:2]
    if x < 0 or y < 0 or x + w > W or y + h > H:
        a = a.copy()
    reg = np.zeros((h, w, 4))
    ys, xs = np.mgrid[0:h, 0:w]
    ok = (ys + y >= 0) & (ys + y < H) & (xs + x >= 0) & (xs + x < W)
    reg[ok] = muro[(ys + y)[ok], (xs + x)[ok]]
    diff = ((reg[..., :3] - a[..., :3]) ** 2).sum(-1) + ((reg[..., 3] > 0) != (a[..., 3] > 0)) * 3e4
    prendi = np.ones((h, w), bool)
    if 'dx' in lati:
        for r, j in enumerate(_taglio(diff[:, w - B:])):
            prendi[r, w - B + j:] = False
    if 'sx' in lati:
        for r, j in enumerate(_taglio(diff[:, :B])):
            prendi[r, :j] = False
    if 'giu' in lati:
        for c, j in enumerate(_taglio(diff[h - B:, :].T)):
            prendi[h - B + j:, c] = False
    if 'su' in lati:
        for c, j in enumerate(_taglio(diff[:B, :].T)):
            prendi[:j, c] = False
    prendi &= ok
    if morbido:
        prendi &= a[..., 3] > 0
    muro[(ys + y)[prendi], (xs + x)[prendi]] = a[prendi]


def gradino(nome):
    """un angolo interno del foglio ('dentro_so', 'dentro_se', 'dentro_no', 'dentro_ne') e' un gradino di una cella
    nella linea della parete: dove sta il gradino (la colonna) e le due altezze della linea, a sinistra e a destra
    (per i cigli la cima del ciglio, per le pareti a sud il piede)"""
    a, cl, muro, ap = pezzo(nome)
    h, w = muro.shape
    if nome in ('dentro_so', 'dentro_se'):
        linea = np.array([np.nonzero(muro[:, c])[0].min() if muro[:, c].any() else -1 for c in range(w)], float)
    else:
        linea = np.array([np.nonzero(muro[:, c])[0].max() + 1 if muro[:, c].any() else -1 for c in range(w)], float)
    sx = float(np.median(linea[2:w // 3]))
    dx = float(np.median(linea[2 * w // 3:w - 2]))
    mezzo = 0.5 * (sx + dx)
    lato = np.sign(dx - sx)
    passa = [c for c in range(w // 4, 3 * w // 4) if (linea[c] - mezzo) * lato >= 0]
    return int(round(sx)), int(round(dx)), passa[0] if passa else w // 2


def _corse(v):
    """i tratti (a, b) dove v e' vero"""
    out, a = [], None
    for i, x in enumerate(list(v) + [False]):
        if x and a is None:
            a = i
        if not x and a is not None:
            out.append((a, i))
            a = None
    return out


def caverna(rett, stanze, W, H, seme=7, gradini=None):
    """la caverna fatta con le tessere del foglio: i rettangoli di pavimento (x0, y0, x1, y1) in pixel, 'stanze' i
    nomi di quelli che hanno gli angoli tondi del foglio (le stanze; i corridoi no). 'gradini': {(stanza, angolo):
    pezzo} dove al posto dell'angolo tondo c'e' un angolo interno del foglio, cioe' un gradino di una cella fra il bordo
    della stanza e quello del corridoio che ne esce di lato. Torna il pavimento, il muro (RGBA) e la riga d'appoggio
    delle pareti a sud (per l'ombra)"""
    gradini = gradini or {}
    rng = np.random.default_rng(seme)
    pav = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in rett.values():
        pav[y0:y1, x0:x1] = True
    muro = np.zeros((H, W, 4))
    _, _, _, ap = pezzo('sud')
    su_s = ap['su']
    giu_n = pezzo('nord')[3]['giu']
    sx_e = pezzo('est')[3]['sx']
    dx_o = pezzo('ovest')[3]['dx']
    angoli = {'no': pezzo('fuori_no'), 'ne': pezzo('fuori_ne'), 'so': pezzo('fuori_so'), 'se': pezzo('fuori_se')}
    piedi = []                                                   # (x0, x1, y): dove le pareti a sud toccano terra
    corse = {'su': [], 'giu': [], 'sx': [], 'dx': []}
    for nome, (x0, y0, x1, y1) in rett.items():
        if y0 > 0:
            for a, b in _corse(~pav[y0 - 1, x0:x1]):
                corse['su'].append((nome, x0 + a, x0 + b, y0))
        if y1 < H:
            for a, b in _corse(~pav[y1, x0:x1]):
                corse['giu'].append((nome, x0 + a, x0 + b, y1))
        if x0 > 0:
            for a, b in _corse(~pav[y0:y1, x0 - 1]):
                corse['sx'].append((nome, y0 + a, y0 + b, x0))
        if x1 < W:
            for a, b in _corse(~pav[y0:y1, x1]):
                corse['dx'].append((nome, y0 + a, y0 + b, x1))
    # gli angoli tondi delle stanze: dove la stanza ha parete su due lati che si toccano
    giro = {}
    for nome in stanze:
        x0, y0, x1, y1 = rett[nome]
        def ha(lato, v):
            return any(n == nome and a <= v < b for (n, a, b, _) in corse[lato])
        if ha('su', x0) and ha('sx', y0):
            giro[(nome, 'no')] = (x0 - angoli['no'][3]['sx'], y0 - angoli['no'][3]['su'])
        if ha('su', x1 - 1) and ha('dx', y0):
            giro[(nome, 'ne')] = (x1 - angoli['ne'][3]['dx'], y0 - angoli['ne'][3]['su'])
        if ha('giu', x0) and ha('sx', y1 - 1):
            giro[(nome, 'so')] = (x0 - angoli['so'][3]['sx'], y1 - angoli['so'][3]['giu'])
        if ha('giu', x1 - 1) and ha('dx', y1 - 1):
            giro[(nome, 'se')] = (x1 - angoli['se'][3]['dx'], y1 - angoli['se'][3]['giu'])
    # prima i cigli a nord del pavimento e le pareti a sud; dove finiscono contro un'apertura (un corridoio) finiscono
    # su un bordo di cella, cioe' su una fessura: l'ultima colonna e' intera
    def alla_fine(nome, a, b):
        x0, _, x1, _ = rett[nome]
        return b < x1 and a <= x0
    for (nome, a, b, y) in corse['giu']:
        _incolla(muro, striscia('nord', b - a, 1, rng, alla_fine(nome, a, b)), a, y - giu_n, ~pav)
    for (nome, a, b, y) in corse['su']:
        s = striscia('sud', b - a, 1, rng, alla_fine(nome, a, b))
        _incolla(muro, s, a, y - su_s)
        piedi.append((a, b, y))
    # poi le creste ai fianchi, sopra: dove un corridoio entra in una stanza la cresta del corridoio arriva fino al
    # pavimento della stanza e copre la fine della parete, cosi' l'orlo di roccia gira l'angolo senza staccarsi (come
    # nel foglio e nello screenshot 151: l'orlo non si interrompe mai)
    for (nome, a, b, x) in corse['sx']:
        _incolla(muro, striscia('est', b - a, 0, rng), x - sx_e, a, ~pav)
    for (nome, a, b, x) in corse['dx']:
        _incolla(muro, striscia('ovest', b - a, 0, rng), x - dx_o, a, ~pav)
    # gli angoli dei corridoi (dove non c'e' un pezzo d'angolo): la cresta del fianco scende (o sale) quanto il ciglio
    # (o la parete) che ci arriva, e l'orlo gira l'angolo
    for nome, (x0, y0, x1, y1) in rett.items():
        if nome in stanze:
            continue
        for (n, a, b, x) in corse['sx'] + corse['dx']:
            if n != nome:
                continue
            lato_est = x == x0
            if b == y1 and any(m == nome and p <= (x0 if lato_est else x1 - 1) < q for (m, p, q, _) in corse['giu']):
                giu = pezzo('nord')[0].shape[0] - giu_n
                s_ = striscia('est' if lato_est else 'ovest', giu, 0, rng)
                _incolla(muro, s_, x - (sx_e if lato_est else dx_o), y1, ~pav)
    # gli angoli tondi, cuciti alle strisce; dove c'e' un gradino, l'angolo interno del foglio
    for (nome, k), (x, y) in giro.items():
        if (nome, k) in gradini:
            pz = gradini[(nome, k)]
            sx, dx, c = gradino(pz)
            x0, y0, x1, y1 = rett[nome]
            X = x1 if k in ('ne', 'se') else x0
            Y = y1 if k in ('so', 'se') else y0
            alto = sx if k in ('se', 'ne') else dx               # la linea dalla parte della stanza
            _incolla_cucito(muro, pezzo(pz)[0], X - c, Y - alto, ('sx', 'dx'), morbido=True)
            continue
        a = angoli[k][0]
        lati = {'no': ('dx', 'giu'), 'ne': ('sx', 'giu'), 'so': ('dx', 'su'), 'se': ('sx', 'su')}[k]
        _incolla_cucito(muro, a, x, y, lati)
    return pav, muro, piedi


# ---------------------------------------------------------------- l'ombra al piede delle pareti e le cose sparse
OMBRA_PIEDE = 16                     # quanto e' larga l'ombra sul pavimento al piede delle pareti a sud
SCURO_PIEDE = 0.72                   # quanto scurisce (la striscia scura dei pezzi 'ombra' del foglio)
_TAV = None


def legno(a):
    """un pezzo di legno (RGBA) coi bruni del foglio: ogni pixel prende il bruno della roccia del foglio con la sua
    stessa luminosita' (dal piu' scuro al piu' chiaro)"""
    pal = tavolozza_foglio()
    br = pal[classi(pal[None])[0] == ROCCIA]
    br = br[np.argsort(br @ LUM)]
    lb = br @ LUM
    op = a[..., 3] > 0
    lum = a[..., :3] @ LUM
    lo, hi = np.percentile(lum[op], [2, 98]) if op.any() else (0, 255)
    t = np.clip((lum - lo) / max(1.0, hi - lo), 0, 1) * (lb[-1] - lb[0]) * 0.8 + lb[0]
    b = a.copy()
    b[op, :3] = br[np.abs(lb[None] - t[op][:, None]).argmin(1)]
    # via l'ombra disegnata sotto il piede (scura e bluastra, nelle ultime righe): l'ombra la fa il pavimento
    blu = (a[..., 2] > a[..., 0] + 10) & (lum < 90)
    blu[:-5] = False
    b[blu, 3] = 0
    return b


def tavolozza_foglio():
    """i colori del foglio pulito"""
    global _TAV
    if _TAV is None:
        a = foglio()
        _TAV = np.unique(a[a[..., 3] > 0][:, :3], axis=0)
    return _TAV


def ombra_piede(out, libero, piedi):
    """sul pavimento scoperto, subito sotto le pareti a sud, la striscia d'ombra del foglio ('ombra' fra pavimento e
    parete): i colori scendono e prendono il colore del foglio piu' vicino"""
    H, W = libero.shape
    pal = tavolozza_foglio()
    for (a, b, y) in piedi:
        reg = (slice(y, min(H, y + OMBRA_PIEDE)), slice(a, b))
        m = libero[reg]
        if not m.any():
            continue
        c = out[reg][m] * SCURO_PIEDE
        out[reg][m] = pal[((c[:, None] - pal[None]) ** 2).sum(-1).argmin(1)]
    return out


_SPARSE = None


def sparse():
    """le cose sparse sul pavimento del foglio (i blocchi del pavimento 3 e 4): le piantine, le crepe, i sassi, ognuna
    col suo riquadro (RGBA) e che cosa e'"""
    global _SPARSE
    if _SPARSE is None:
        _SPARSE = []
        for n in ('pavimento_3', 'pavimento_4', 'pavimento_2'):
            a, cl = blocco(n)
            roba = (cl != PAVIMENTO) | (a[..., :3] @ LUM < 74)          # le crepe sono grigie, ma piu' scure
            roba[:3] = False; roba[-3:] = False; roba[:, :3] = False; roba[:, -3:] = False
            lab, gr = _componenti(roba)
            for i in range(1, len(gr)):
                if gr[i] < 14:
                    continue
                ys, xs = np.nonzero(lab == i)
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                s = a[y0:y1, x0:x1].copy()
                s[..., 3] = np.where(lab[y0:y1, x0:x1] == i, 255, 0)
                k = cl[ys, xs]
                cosa = 'pianta' if (k == VERDE).mean() > 0.3 else ('sasso' if (k == ROCCIA).mean() > 0.6 and
                                                                     gr[i] > 40 else 'crepa')
                _SPARSE.append((cosa, s))
    return _SPARSE


def spargi(out, libero, rng, quante, lontano=12, evita=None):
    """sul pavimento scoperto: quante piantine, crepe e sassi del foglio ({'pianta': n, ...}), lontane dalle pareti
    e fra loro; torna dove sono i sassi (non ci si cammina sopra)"""
    H, W = libero.shape
    d = libero.copy()
    for _ in range(lontano):
        d = d & np.roll(d, 1, 0) & np.roll(d, -1, 0) & np.roll(d, 1, 1) & np.roll(d, -1, 1)
    if evita is not None:
        d &= ~evita
    sassi = np.zeros((H, W), bool)
    usati = np.zeros((H, W), bool)
    tutte = sparse()
    for cosa, n in quante.items():
        scelte = [s for c, s in tutte if c == cosa]
        for _ in range(n if scelte else 0):
            s = scelte[int(rng.integers(len(scelte)))]
            h, w = s.shape[:2]
            for _t in range(200):
                x, y = int(rng.integers(0, W - w)), int(rng.integers(0, H - h))
                if d[y:y + h, x:x + w].all() and not usati[max(0, y - 20):y + h + 20, max(0, x - 20):x + w + 20].any():
                    op = s[..., 3] > 0
                    out[y:y + h, x:x + w][op] = s[..., :3][op]
                    usati[y:y + h, x:x + w] = True
                    if cosa == 'sasso':
                        sassi[y:y + h, x:x + w] |= op
                    break
    return sassi
