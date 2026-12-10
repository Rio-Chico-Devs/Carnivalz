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
SCURO_FESSURA = 80                         # sotto questa luce, da tutte e due le parti, la linea passa in una fessura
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
    # nelle fessure scure fra le colonne (scuro da tutte e due le parti) quello che resta della linea sono righine
    # chiare e scure in fila, come sbarre: li' la fascia passa piano dal lato di qua a quello di la' (il buio della
    # fessura e' liscio, non si vede una riga)
    for x in colonne:
        sx, dx = blk[:, x - 3].copy(), blk[:, x + 3].copy()
        buio = np.maximum(sx @ LUM, dx @ LUM) < SCURO_FESSURA
        for k, c in enumerate(range(x - 2, x + 3)):
            t = (k + 1) / 6
            blk[buio, c] = (1 - t) * sx[buio] + t * dx[buio]
    for y in righe:
        su, giu = blk[y - 3].copy(), blk[y + 3].copy()
        buio = np.maximum(su @ LUM, giu @ LUM) < SCURO_FESSURA
        for k, r in enumerate(range(y - 2, y + 3)):
            t = (k + 1) / 6
            blk[r, buio] = (1 - t) * su[buio] + t * giu[buio]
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


def _via_righe(a, x0, y0):
    """i resti delle linee della griglia del foglio dentro un blocco (Bru, 159: "sottili linee di pixel fra le
    sezioni"): dove passava una linea (ogni 28.75 pixel, una o due colonne o righe) e' rimasta una riga di pixel poco
    piu' chiara, che si vede nelle fessure scure. Dove un pixel della linea e' piu' chiaro dei vicini a due pixel da
    entrambe le parti prende il colore del vicino piu' scuro (un colore del foglio)"""
    h, w = a.shape[:2]
    for asse, n, o in ((1, w, x0), (0, h, y0)):
        linee = sorted({int(round(k * PASSO - o)) + d for k in range(int(o / PASSO), int((o + n) / PASSO) + 2)
                        for d in (-1, 0, 1)})
        for c in linee:
            if not 2 <= c < n - 2:
                continue
            L = a[..., :3] @ LUM
            if asse == 1:
                p, s_, d_ = L[:, c], L[:, c - 2], L[:, c + 2]
            else:
                p, s_, d_ = L[c], L[c - 2], L[c + 2]
            m = p > np.maximum(s_, d_) + 3
            if not m.any():
                continue
            scuro = s_ < d_
            if asse == 1:
                a[m, c, :3] = np.where(scuro[m, None], a[m, c - 2, :3], a[m, c + 2, :3])
            else:
                a[c, m, :3] = np.where(scuro[m, None], a[c - 2, m, :3], a[c + 2, m, :3])
    return a


def blocco(nome):
    """il blocco del foglio: colori (RGBA) e classi"""
    x0, y0, x1, y1 = BLOCCHI[nome]
    a = _via_righe(foglio()[y0:y1 + 1, x0:x1 + 1].copy(), x0, y0)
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


def _erodi(m, k):
    for _ in range(k):
        e = m.copy()
        e[1:] &= m[:-1]; e[:-1] &= m[1:]; e[:, 1:] &= m[:, :-1]; e[:, :-1] &= m[:, 1:]
        m = e
    return m


def _dilata(m, k):
    for _ in range(k):
        e = m.copy()
        e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]
        m = e
    return m


def _raggiunti(m, semi):
    """i pixel di m che si raggiungono dai semi passando solo per m (4-connessi)"""
    h, w = m.shape
    r = semi & m
    pila = list(zip(*np.nonzero(r)))
    while pila:
        y, x = pila.pop()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not r[yy, xx]:
                r[yy, xx] = True
                pila.append((yy, xx))
    return r


# da che parte del pezzo c'e' il vuoto (n: sopra, s: sotto, o: a sinistra, e: a destra)
VUOTO = {'sud': 'n', 'nord': 's', 'est': 'o', 'ovest': 'e',
         'fuori_no': 'no', 'fuori_ne': 'ne', 'fuori_so': 'so', 'fuori_se': 'se',
         'dentro_no': 'n', 'dentro_ne': 'n', 'dentro_so': 's', 'dentro_se': 's'}


def _vuoto(pieno, pav, lati):
    """il vuoto di un pezzo: quello che non e' roccia ne' pavimento, largo (non le fessure strette fra le colonne) e
    attaccato ai lati del pezzo dalla parte del vuoto"""
    h, w = pieno.shape
    libero = ~pieno & ~pav
    semi = np.zeros((h, w), bool)
    if 'n' in lati:
        semi[0] = True
    if 's' in lati:
        semi[-1] = True
    if 'o' in lati:
        semi[:, 0] = True
    if 'e' in lati:
        semi[:, -1] = True
    fuori = _raggiunti(_erodi(libero, 2), semi)
    return _dilata(fuori, 2) & libero


def _contorno(sasso, scuro):
    """il sasso piu' il suo contorno scuro: i pixel scuri attaccati che lo abbracciano (con almeno due vicini nel
    sasso o nel contorno), non le punte"""
    c = _dilata(sasso, 1) & scuro & ~sasso
    for _ in range(2):
        t = sasso | c
        n = np.zeros(t.shape, int)
        n[1:] += t[:-1]; n[:-1] += t[1:]; n[:, 1:] += t[:, :-1]; n[:, :-1] += t[:, 1:]
        c &= n >= 2
    # non sopra il sasso: li' lo scuro e' l'ombra di qualcos'altro (le punte)
    ys, xs = np.nonzero(sasso)
    cima = np.full(sasso.shape[1], sasso.shape[0])
    np.minimum.at(cima, xs, ys)
    righe = np.arange(sasso.shape[0])[:, None]
    c &= righe >= cima[None, :]
    return sasso | c


def _tondo(m, minimo=6, pieno=0.45):
    """un sasso vero: non troppo piccolo in nessuna direzione e che riempie bene il suo riquadro"""
    ys, xs = np.nonzero(m)
    h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    return min(h, w) >= minimo and m.sum() / float(h * w) >= pieno


_PEZZI = {}
_SASSI_MURO = []                         # i sassi staccati dai pezzi di parete, interi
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
    # il pavimento vero: le macchie grandi; i pochi pixel grigi in mezzo alla roccia sono roccia
    lp, gp = _componenti(cl == PAVIMENTO)
    pav = np.isin(lp, np.nonzero(gp >= 200)[0]) & (cl == PAVIMENTO)
    # dentro la roccia anche il suo scuro (le fessure fra le colonne, l'ombra fra la parete e il pavimento): fuori
    # resta solo il vuoto vero, il buio largo che tocca i lati del pezzo dalla parte del vuoto
    if nome in VUOTO:
        pieno = ~_vuoto(pieno, pav, VUOTO[nome]) & ~pav & _dilata(muro, 6)
        # solo la roccia attaccata alla parete: i sassi staccati sul pavimento non stanno nel pezzo (tagliati dai bordi
        # delle celle o degli angoli sembrerebbero rotti a meta'); si spargono interi dopo (sassi_muro)
        lp2, gp2 = _componenti(pieno)
        if len(gp2) > 1:
            pieno = pieno & (lp2 == gp2[1:].argmax() + 1)
        principale = gr[1:].argmax() + 1
        for i in range(1, len(gr)):
            if i == principale or gr[i] < 30:
                continue
            ys, xs = np.nonzero(lab == i)
            if ys.max() - ys.min() < 4 or xs.max() - xs.min() < 4:
                continue
            pieno &= lab != i
            # il sasso col suo contorno scuro (i pixel di buio che lo abbracciano, non le punte), intero solo se non
            # tocca il bordo del blocco e se e' un sasso (tondo, non un pezzetto)
            m = _contorno(lab == i, cl == BUIO)
            ys, xs = np.nonzero(m)
            if ys.min() == 0 or xs.min() == 0 or ys.max() == h - 1 or xs.max() == w - 1:
                continue
            if not _tondo(lab == i, minimo=6, pieno=0.5):
                continue
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            sp = a[y0:y1, x0:x1].copy()
            sp[..., 3] = np.where(m[y0:y1, x0:x1], 255, 0)
            _SASSI_MURO.append(sp)
    a[..., 3] = np.where(pieno, 255, 0)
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
    """una lastra di roccia del foglio (la cima di un masso vista da sopra, coi cappelli tondi tutto attorno contro il
    buio): i colori e dove c'e' la lastra, crepe comprese; fuori il vuoto"""
    if nome not in _LASTRE:
        a, cl = blocco(nome)
        lab, gr = _componenti(cl != BUIO)
        op = lab == gr[1:].argmax() + 1
        op = ~_vuoto(op, np.zeros_like(op), 'nose') & _dilata(op, 6)
        _LASTRE[nome] = (a[..., :3], op)
    return _LASTRE[nome]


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
    return striscia_a(a, lung, rng, dalla_fine) if asse == 1 else striscia_t(a, lung, rng, dalla_fine)


def striscia_t(a, lung, rng, dalla_fine=False):
    """la striscia verticale (le creste ai lati): come striscia, ma per righe"""
    return np.transpose(striscia_a(np.transpose(a, (1, 0, 2)), lung, rng, dalla_fine), (1, 0, 2))


def striscia_a(a, lung, rng, dalla_fine=False):
    """la striscia orizzontale fatta con le celle di un pezzo (RGBA): una cella dopo l'altra; dove la cella dopo non
    e' quella che viene dopo nel foglio le due si sovrappongono di O colonne e si tagliano lungo la strada dove si
    somigliano di piu', cosi' fra le due non resta una riga"""
    n = int(round(a.shape[1] / CELLA))
    b = _celle(n)
    O = 6
    s = None
    i = int(rng.integers(n))
    prima = None
    while s is None or s.shape[1] < lung:
        if s is None:
            s = a[:, b[i]:b[i + 1]].copy()
        elif i == (prima + 1) % n and i != 0:
            s = np.concatenate([s, a[:, b[i]:b[i + 1]]], 1)
        else:
            c0 = b[i] - O if b[i] >= O else b[i]       # con le colonne del foglio prima della cella, se ci sono
            seg = a[:, c0:b[i + 1]]
            o = O
            if s.shape[1] >= o:
                vec, nuo = s[:, -o:], seg[:, :o]
                err = ((vec[..., :3] - nuo[..., :3]) ** 2).sum(-1) + ((vec[..., 3] > 0) != (nuo[..., 3] > 0)) * 3e4
                mix = vec.copy()
                for r, j in enumerate(_taglio(err)):
                    mix[r, j:] = nuo[r, j:]
                s = np.concatenate([s[:, :-o], mix, seg[:, o:]], 1)
            else:
                s = np.concatenate([s, seg], 1)
        prima = i
        i = (i + 1) % n if rng.random() < 0.75 else int(rng.integers(n))
    tot = s.shape[1]
    taglio = slice(tot - lung, tot) if dalla_fine else slice(0, lung)
    return s[:, taglio]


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


FASCIA = 57             # la parete di lato: spessa due celle, come la fascia degli angoli tondi del foglio
ORLO = 5                # piu' qualche colonna verso il vuoto, perche' i cappelli tondi dell'orlo non restino tagliati
CUCITURA = (24, 33)     # fra queste colonne della fascia (contate dal vuoto) la lastra lascia il posto alla cresta
CIGLIO = 12             # le righe del ciglio (dal pavimento in giu') che passano sopra la parete di un corridoio


# gli spigoli degli incroci (dove un corridoio entra in una stanza) presi dagli angoli interni del foglio, che hanno lo
# spigolo tondo: per ogni tipo il pezzo, il punto del pezzo che va sull'angolo del pavimento (colonna, riga), il
# ritaglio (c0, r0, c1, r1) e i lati cuciti alle pareti attorno
SPIGOLI = {
    'giu_sx': ('dentro_so', (54, 36), (14, 22, 55, 70), ('sx', 'giu')),     # la parete in basso a sinistra
    'giu_dx': ('dentro_se', (62, 36), (62, 22, 103, 70), ('dx', 'giu')),    # in basso a destra
    # sopra: la parete che sporge, coi cappelli che girano in su verso la parete del corridoio, il fianco in ombra
    # dell'ultima colonna e il suo piede tondo
    'su_sx': ('dentro_no', (58, 110), (24, 60, 58, 116), ('sx', 'su')),     # la parete in alto a sinistra
    'su_dx': ('dentro_ne', (58, 111), (58, 60, 92, 116), ('dx', 'su')),     # in alto a destra
}


def _spigolo(muro, pav, tipo, X, Y, B=18):
    """lo spigolo tondo del foglio sull'angolo (X, Y) del pavimento: dove il pezzo ha roccia la roccia, dove ha il
    pavimento la caverna prende il pavimento (cosi' il pavimento gira la curva), dove ha il vuoto resta quello che
    c'era; verso le pareti attorno si stacca lungo la strada dove i due si somigliano di piu'"""
    H, W = pav.shape
    nome, (ax, ay), (c0, r0, c1, r1), lati = SPIGOLI[tipo]
    a, cl = pezzo(nome)[0], pezzo(nome)[1]
    pz, k = a[r0:r1, c0:c1].copy(), cl[r0:r1, c0:c1]
    lab, gr = _componenti(pz[..., 3] > 0)                      # solo la roccia grande: via i sassolini tagliati
    pz[(lab != gr[1:].argmax() + 1), 3] = 0
    h, w = k.shape
    x, y = X - (ax - c0), Y - (ay - r0)
    ys, xs = np.mgrid[0:h, 0:w]
    ok = (ys + y >= 0) & (ys + y < H) & (xs + x >= 0) & (xs + x < W)
    reg = np.zeros((h, w, 4))
    reg[ok] = muro[(ys + y)[ok], (xs + x)[ok]]
    diff = ((reg[..., :3] - pz[..., :3]) ** 2).sum(-1) + ((reg[..., 3] > 0) != (pz[..., 3] > 0)) * 3e4
    prendi = ok.copy()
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
    roccia = prendi & (pz[..., 3] > 0)
    lp, gp = _componenti(cl == PAVIMENTO)
    vero = (np.isin(lp, np.nonzero(gp >= 200)[0]) & (cl == PAVIMENTO))[r0:r1, c0:c1]
    terra = prendi & (pz[..., 3] == 0) & vero
    muro[(ys + y)[roccia], (xs + x)[roccia]] = pz[roccia]
    muro[(ys + y)[terra], (xs + x)[terra]] = 0
    pav[(ys + y)[terra], (xs + x)[terra]] = True


def _colonna_lastre(lung, rng, O=10):
    """una colonna alta 'lung' fatta con le lastre di roccia del foglio (la loro parte di mezzo in altezza, dove gli
    orli a sinistra e a destra scendono dritti), una sotto l'altra, cucite lungo la strada dove si somigliano"""
    fonti = []
    for n in ('roccia_1', 'roccia_2', 'roccia_3'):
        a, op = _lastra(n)
        fonti.append(np.dstack([a, op * 255.0])[22:102, :116])
    st = np.zeros((lung + 200, 116, 4))
    O = 16
    # i pezzi possibili: ogni lastra da ogni riga (a passi di 2), lunghi almeno 40 righe
    cand = [(f, r) for f in fonti for r in range(0, f.shape[0] - 40, 2)]
    y = 0
    while y < lung:
        if y == 0:
            f, r = cand[int(rng.integers(len(cand)))]
            seg = f[r:]
            st[:len(seg)] = seg
        else:
            # fra tutti, quelli che sopra (nelle O righe in comune) somigliano di piu' a quello che c'e' gia': uno
            # dei migliori (le crepe e i cappelli continuano invece di troncarsi)
            vec = st[y:y + O]
            costi = []
            for f, r in cand:
                nuo = f[r:r + O]
                costi.append((((vec[..., :3] - nuo[..., :3]) ** 2).sum(-1)
                              + ((vec[..., 3] > 0) != (nuo[..., 3] > 0)) * 3e4).sum())
            k = np.argsort(costi)[:4]
            f, r = cand[k[int(rng.integers(len(k)))]]
            seg = f[r:]
            reg = st[y:y + len(seg)]
            err = (((reg[:O, :, :3] - seg[:O, :, :3]) ** 2).sum(-1)
                   + ((reg[:O, :, 3] > 0) != (seg[:O, :, 3] > 0)) * 3e4)
            for c, j in enumerate(_taglio(err.T)):
                reg[j:, c] = seg[j:, c]
        y += len(seg) - O
    return st[:lung]


def fascia(lato, lung, rng, dalla_fine=False):
    """la parete di lato, spessa due celle come la fascia degli angoli tondi (e come le pareti verticali spesse due
    tessere dei fogli 155 e 156 di Bru): verso il pavimento la cresta del foglio (i cappelli e la faccia di colonne),
    verso il vuoto la cima piatta della parete, fatta con l'orlo delle lastre di roccia (i cappelli tondi contro il
    vuoto). Le due si cuciono lungo la strada dove si somigliano di piu', a destra del fianco scuro della cresta, cosi'
    fra la cima e la cresta non resta un solco. lato 'sx': la parete a sinistra del pavimento (il pavimento comincia
    alla colonna FASCIA + ORLO); 'dx': a destra (il pavimento finisce alla colonna 0). Torna RGBA
    (lung x FASCIA + ORLO). 'dalla_fine': la cresta finisce in fondo su un bordo di cella, cioe' fra due cappelli
    (l'ultimo cappello e' intero e tondo)"""
    B = FASCIA + ORLO
    lastre = _colonna_lastre(lung, rng)
    ban = np.zeros((lung, B, 4))
    sl = np.zeros((lung, B, 4))
    if lato == 'sx':
        cr = striscia('est', lung, 0, rng, dalla_fine)
        kc = np.arange(B) + pezzo('est')[3]['sx'] - B       # dove la cresta tocca il pavimento va alla colonna B
        kl = np.arange(B) + 6 - ORLO                         # l'orlo della lastra (colonna 6) va alla colonna ORLO
        c0, c1 = CUCITURA[0] + ORLO, CUCITURA[1] + ORLO
    else:
        cr = striscia('ovest', lung, 0, rng, dalla_fine)
        kc = np.arange(B) + pezzo('ovest')[3]['dx']
        kl = np.arange(B) + 110 - FASCIA                     # e qui la colonna 109 va alla colonna FASCIA - 1
        c0, c1 = FASCIA - CUCITURA[1], FASCIA - CUCITURA[0]
    for c in range(B):
        if 0 <= kc[c] < cr.shape[1]:
            ban[:, c] = cr[:, kc[c]]
        if 0 <= kl[c] < lastre.shape[1]:
            sl[:, c] = lastre[:, kl[c]]
    diff = (((ban[:, c0:c1, :3] - sl[:, c0:c1, :3]) ** 2).sum(-1)
            + ((ban[:, c0:c1, 3] > 0) != (sl[:, c0:c1, 3] > 0)) * 3e4)
    for r, j in enumerate(_taglio(diff)):
        if lato == 'sx':
            ban[r, :c0 + j] = sl[r, :c0 + j]
        else:
            ban[r, c0 + j:] = sl[r, c0 + j:]
    return ban


def _bordi(pav):
    """i bordi del pavimento, tratto per tratto: 'su' (a, b, y): il pavimento della riga y, colonne a-b, ha sopra
    la parete; 'giu' (a, b, y): la riga y-1 ha sotto il ciglio (y e' la prima riga senza pavimento); 'sx' (a, b, x):
    la colonna x, righe a-b, ha a sinistra la parete; 'dx' (a, b, x): la colonna x-1 ha a destra la parete"""
    H, W = pav.shape
    b = {'su': [], 'giu': [], 'sx': [], 'dx': []}
    for y in range(1, H):
        b['su'] += [(p, q, y) for p, q in _corse(pav[y] & ~pav[y - 1])]
    for y in range(H - 1):
        b['giu'] += [(p, q, y + 1) for p, q in _corse(pav[y] & ~pav[y + 1])]
    for x in range(1, W):
        b['sx'] += [(p, q, x) for p, q in _corse(pav[:, x] & ~pav[:, x - 1])]
    for x in range(W - 1):
        b['dx'] += [(p, q, x + 1) for p, q in _corse(pav[:, x] & ~pav[:, x + 1])]
    return b


def caverna(rett, W, H, seme=7):
    """la caverna fatta con le tessere del foglio: i rettangoli di pavimento (x0, y0, x1, y1) in pixel (stanze e
    corridoi), attorno il vuoto. Sopra il pavimento la parete a colonne, sotto il ciglio che scende nel vuoto, ai lati
    le pareti spesse (fascia); dove il pavimento fa un angolo verso fuori (le stanze e le curve dei corridoi) l'angolo
    tondo del foglio. Dove un corridoio esce da una stanza:
    - verso l'alto (o una curva lo porta in su): la parete del corridoio scende fino alla cima delle colonne della
      parete della stanza, che passa sotto fino al pavimento del corridoio e finisce su una colonna intera (come
      l'esempio 156 di Bru, la parete verticale che incontra l'angolo);
    - verso il basso: la parete del corridoio parte dal pavimento della stanza e copre la fine del ciglio, ma l'orlo
      del ciglio (le sue prime righe) passa sopra, cosi' il bordo del pavimento gira l'angolo senza staccarsi.
    Torna il pavimento, il muro (RGBA) e dove le pareti a sud toccano terra (per l'ombra)"""
    rng = np.random.default_rng(seme)
    pav = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in rett.values():
        pav[y0:y1, x0:x1] = True
    muro = np.zeros((H, W, 4))
    cigli = np.zeros((H, W, 4))
    B = FASCIA + ORLO
    su_s = pezzo('sud')[3]['su']
    ms = pezzo('sud')[2]                                         # la cima delle colonne della parete a sud
    giu_s = int(np.median([np.nonzero(ms[:, c])[0].min() for c in range(ms.shape[1]) if ms[:, c].any()]))
    giu_n = pezzo('nord')[3]['giu']
    bordi = _bordi(pav)

    def p(x, y):
        return not (0 <= x < W and 0 <= y < H) or pav[y, x]
    # gli angoli tondi: dove il pavimento fa angolo verso fuori
    angoli = {}
    for (a, b, y) in bordi['su']:
        if not p(a - 1, y):
            angoli[('no', a, y)] = True
        if not p(b, y):
            angoli[('ne', b, y)] = True
    for (a, b, y) in bordi['giu']:
        if not p(a - 1, y - 1):
            angoli[('so', a, y)] = True
        if not p(b, y - 1):
            angoli[('se', b, y)] = True
    # 1. i cigli sotto il pavimento (dove finiscono contro un corridoio finiscono su una fessura: colonna intera)
    for (a, b, y) in bordi['giu']:
        s = striscia('nord', b - a, 1, rng, p(b, y - 1))
        _incolla(cigli, s, a, y - giu_n, ~pav)
    op = cigli[..., 3] > 0
    muro[op] = cigli[op]
    # 2. le pareti di lato
    giunti = []                                                  # dove l'orlo del ciglio passa sopra una parete
    spigoli = []                                                 # gli angoli del pavimento agli incroci
    su_fasce = []                                                # le pareti dei corridoi che arrivano sopra una stanza
    for lato in ('sx', 'dx'):
        for (a, b, x) in bordi[lato]:
            fine = b
            if lato == 'sx':
                su = any(y == b and q == x for (pp, q, y) in bordi['su'])
                giu = any(y == a and q == x for (pp, q, y) in bordi['giu'])
                x0 = x - B
            else:
                su = any(y == b and pp == x for (pp, q, y) in bordi['su'])
                giu = any(y == a and pp == x for (pp, q, y) in bordi['giu'])
                x0 = x
            ban = fascia(lato, b - a, rng)
            if su:                                               # la cima finisce sulla cima delle colonne della parete
                fine = b - (su_s - giu_s) + 6
                spigoli.append(('su_' + lato, x, b))
                su_fasce.append((ban, x0, a, b))
                ban = ban[:fine - a]
            if len(ban):
                _incolla(muro, ban, x0, a, ~pav)
            if giu:
                giunti.append((x0, x0 + B, a))
                spigoli.append(('giu_' + lato, x, a))
    # 3. le pareti a sud, sopra le fasce che ci arrivano
    piedi = []
    for (a, b, y) in bordi['su']:
        s = striscia('sud', b - a, 1, rng, p(b, y))
        _incolla(muro, s, a, y - su_s)
        piedi.append((a, b, y))
    # 3b. la cima della parete del corridoio si appoggia sulla fila dei cappelli della parete della stanza (come
    # nell'esempio 156: la cima piatta e sotto le colonne, coi loro cappelli in fila): dove sopra un cappello c'e' la
    # cima, l'orlo scuro del cappello (che nel foglio sta contro il buio) prende il colore della cima sopra, cosi' fra
    # le due non resta una riga nera (Bru, 158 e 160)
    for (ban, x0, a, b) in su_fasce:
        r0, r1 = b - (su_s - giu_s) - 4, b - (su_s - giu_s) + 8
        xa, xb = max(0, x0), min(W, x0 + B)
        for x in range(xa, xb):
            for y in range(r0, r1):
                if muro[y, x, 3] == 0 or muro[y - 1, x, 3] == 0:
                    continue
                if muro[y, x, :3] @ LUM < 72 and muro[y - 1, x, :3] @ LUM >= 72:
                    muro[y, x] = muro[y - 1, x]
    # 4. l'orlo dei cigli sopra le pareti dei corridoi che scendono: dal bordo del pavimento in giu' il ciglio, poi la
    # parete, staccati lungo la strada dove si somigliano di piu' (non una riga dritta)
    for (xa, xb, y) in giunti:
        xa, xb = max(0, xa), min(W, xb)
        r0, r1 = y + CIGLIO - 6, y + CIGLIO + 6
        c, m = cigli[r0:r1, xa:xb], muro[r0:r1, xa:xb]
        diff = ((c[..., :3] - m[..., :3]) ** 2).sum(-1) + ((c[..., 3] > 0) != (m[..., 3] > 0)) * 3e4
        for k, j in enumerate(_taglio(diff.T)):
            seg = cigli[y - 2:r0 + j, xa + k]
            op = seg[:, 3] > 0
            muro[y - 2:r0 + j, xa + k][op] = seg[op]
    # 5. gli spigoli degli incroci, tondi come gli angoli interni del foglio (Bru, 157: "smussare le punte")
    for (tipo, X, Y) in spigoli:
        _spigolo(muro, pav, tipo, X, Y)
    # 6. gli angoli tondi, cuciti alle pareti attorno
    for (k, X, Y) in angoli:
        a, cl, mm, ap = pezzo('fuori_' + k)
        x = X - (ap['sx'] if k in ('no', 'so') else ap['dx'])
        y = Y - (ap['su'] if k in ('no', 'ne') else ap['giu'])
        lati = {'no': ('dx', 'giu'), 'ne': ('sx', 'giu'), 'so': ('dx', 'su'), 'se': ('sx', 'su')}[k]
        _incolla_cucito(muro, a, x, y, lati)
    # 7. i pezzetti di roccia rimasti staccati dalle pareti (un sasso del foglio tagliato dal riquadro di un angolo o di
    # una cucitura): via, i sassi veri si spargono interi (Bru: "rocce tagliate a meta'")
    lab, gr = _componenti(muro[..., 3] > 0)
    muro[np.isin(lab, np.nonzero((gr > 0) & (gr < 400))[0]) & (lab > 0)] = 0
    # 8. le fessure strette fra il pavimento e la roccia (dove un pezzo ha il bordo del pavimento un poco piu' in la'
    # della riga della caverna) sono pavimento, non vuoto: niente righe nere (Bru, 158)
    op = muro[..., 3] > 0
    libero = ~pav & ~op
    fuori = _dilata(_raggiunti(_erodi(libero, 2), _erodi(libero, 6)), 2) & libero
    pav |= libero & ~fuori
    return pav, muro, piedi


# ---------------------------------------------------------------- il vuoto e la sfumatura alla base
# ---------------------------------------------------------------- i bordi rocciosi
# Bru (161-163): "facciamo i bordi delle pareti che ora sono troppo netti e lineari, piu' naturali e rocciosi, basta
# anche poco, l'importante e' non avere una linea netta dritta". Dove la roccia incontra il pavimento in una linea dritta
# in verticale (le pareti di lato), la roccia esce un poco nel pavimento a gobbe tonde e irregolari: 'dentro' pixel al
# piu', alte due volte 'alte', staccate di 'stacco'; la gobba e' la striscia d'ombra del bordo della parete ('fondo'
# pixel) allungata fino a coprirla, cosi' il bordo scuro resta il bordo e la grana resta quella.
ORLI = {'fondo': 8, 'dentro': (1, 5), 'alte': (3, 10), 'stacco': (2, 12), 'lunghi': 16}


def _gobbe(n, rng):
    """quanto esce la roccia, riga per riga, lungo una linea dritta lunga n: gobbe tonde a gradini"""
    o = np.zeros(n, int)
    y = int(rng.integers(0, 6))
    while y < n:
        hh = int(rng.integers(*ORLI['alte']))
        k = int(rng.integers(*ORLI['dentro']))
        c = y + hh
        for yy in range(max(0, c - hh), min(n, c + hh + 1)):
            t = (yy - c) / (hh + 0.5)
            o[yy] = max(o[yy], int(round(k * np.sqrt(max(0.0, 1 - t * t)))))
        y = c + hh + int(rng.integers(*ORLI['stacco']))
    o[:3] = 0
    o[-3:] = 0
    return o


def _catene(m, lunghe):
    """le linee quasi dritte in verticale di m (un pixel per riga, che si sposta al piu' di uno da una riga alla
    seguente), lunghe almeno 'lunghe' righe: liste di (y, x)"""
    H, W = m.shape
    aperte, chiuse = [], []
    for y in range(H):
        xs = np.nonzero(m[y])[0]
        nuove = []
        for x in xs:
            for c in aperte:
                if c[-1][0] == y - 1 and abs(int(c[-1][1]) - int(x)) <= 1:
                    c.append((y, int(x)))
                    nuove.append(c)
                    aperte.remove(c)
                    break
            else:
                nuove.append([(y, int(x))])
        chiuse += aperte
        aperte = nuove
    chiuse += aperte
    return [c for c in chiuse if len(c) >= lunghe]


def orli(muro, pav, rng):
    """il muro con i bordi dritti verticali verso il pavimento fatti a gobbe (vedi ORLI)"""
    op = muro[..., 3] > 0
    libero = pav & ~op
    H, W = op.shape
    F = ORLI['fondo']
    sx = np.zeros_like(op)
    sx[:, 1:] = op[:, :-1] & libero[:, 1:]        # x e' il primo pavimento a destra della roccia
    dx = np.zeros_like(op)
    dx[:, :-1] = op[:, 1:] & libero[:, :-1]       # x e' l'ultimo pavimento a sinistra della roccia
    sx[:, :F + 1] = False; sx[:, W - F - 1:] = False
    dx[:, :F + 1] = False; dx[:, W - F - 1:] = False
    nuovo = muro.copy()
    for m, verso in ((sx, 1), (dx, -1)):
        for catena in _catene(m, ORLI['lunghi']):
            o = _gobbe(len(catena), rng)
            for (y, x), k in zip(catena, o):
                if not k:
                    continue
                idx = (np.arange(F + k) * F) // (F + k)
                if verso == 1:
                    nuovo[y, x - F:x + k] = muro[y, x - F:x][idx]
                else:
                    nuovo[y, x + 1 - k:x + 1 + F] = muro[y, x + 1:x + 1 + F][idx]
    return nuovo


NERO = np.array([14.0, 12.0, 11.0])      # il vuoto attorno (Bru: "vuoto nero all'esterno come se fosse precipizio")
SFUMA = (0.8, 0.56, 0.32)                # quanto resta della roccia nei gradini della sfumatura, dall'alto
GRADINO = 4                              # quante righe per gradino


def sfumatura(out, roccia, vuoto):
    """alla base della roccia che scende nel vuoto (le colonne dei cigli e degli angoli di sotto) un leggero nero, a
    gradini netti (niente scacchiera), cosi' la roccia si perde nel vuoto: le ultime GRADINO righe prima del vuoto sono
    le piu' scure, poi via via meno. I colori nuovi sono quelli del foglio o il nero del vuoto (e due fra i due)"""
    H, W = vuoto.shape
    d = np.full((H, W), 999)
    for y in range(H - 2, -1, -1):
        d[y] = np.where(vuoto[y + 1], 1, np.where(roccia[y + 1], d[y + 1] + 1, 999))
    d[~roccia] = 999
    pal = tavolozza_foglio()
    scuri = pal[np.argsort(pal @ LUM)[:6]]
    pal = np.concatenate([pal, NERO[None], scuri * 0.66 + NERO * 0.34, scuri * 0.33 + NERO * 0.67])
    for i, f in enumerate(SFUMA[::-1]):                 # dal piu' scuro (vicino al vuoto) al meno scuro
        m = (d > i * GRADINO) & (d <= (i + 1) * GRADINO)
        if m.any():
            c = out[m] * f + NERO * (1 - f)
            out[m] = pal[((c[:, None] - pal[None]) ** 2).sum(-1).argmin(1)]
    return out


# ---------------------------------------------------------------- l'ombra al piede delle pareti e le cose sparse
OMBRA_PIEDE = 16                     # quanto e' larga l'ombra sul pavimento al piede delle pareti a sud
SCURO_PIEDE = 0.72                   # quanto scurisce (la striscia scura dei pezzi 'ombra' del foglio)
# l'ombra al piede delle pareti a due toni, come nei pezzi 'ombra' del foglio: fino a 10 righe dal piede il pavimento
# a 0.64, fino a 16 a 0.76, poi pieno
OMBRA_TONI = ((10, 0.64), (16, 0.76))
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


def ombra_piede(out, libero, roccia):
    """sul pavimento scoperto, subito sotto la roccia (le pareti a sud, gli angoli, gli spigoli degli incroci), la
    striscia d'ombra del foglio ('ombra' fra pavimento e parete), a due toni come nel foglio (OMBRA_TONI), che segue il
    piede della roccia anche attorno agli spigoli: i colori scendono e prendono il colore del foglio piu' vicino.
    'roccia': la roccia che fa ombra (non i sassolini, che hanno la loro)"""
    H, W = libero.shape
    pal = tavolozza_foglio()
    d = np.full((H, W), 999)
    # quante righe sotto la roccia; i sassolini al piede non fermano l'ombra (niente righe chiare sotto i sassi)
    for y in range(1, H):
        d[y] = np.where(roccia[y - 1], 1, d[y - 1] + 1)
    prima = 0
    for (fin, f) in OMBRA_TONI:
        m = libero & (d > prima) & (d <= fin)
        c = out[m] * f
        out[m] = pal[((c[:, None] - pal[None]) ** 2).sum(-1).argmin(1)]
        prima = fin
    return out


def roccia_grande(op, minimo=1500):
    """la roccia delle pareti: i pezzi grandi del muro, senza i sassolini sparsi"""
    lab, gr = _componenti(op)
    return np.isin(lab, np.nonzero(gr >= minimo)[0]) & op


_PULITI = {}


def pavimento_pulito(nome):
    """il pavimento del foglio senza i sassolini (RGB): ogni sassolino (bruno, col suo contorno scuro) si copre col
    pezzo di pavimento dello stesso blocco che attorno gli somiglia di piu'. Cosi' le pezze del pavimento non tagliano
    a meta' nessun sasso: i sassolini si spargono dopo, interi (Bru: "rocce tagliate a meta'")"""
    if nome in _PULITI:
        return _PULITI[nome]
    a = blocco(nome)[0][..., :3].copy()
    h, w = a.shape[:2]
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    buco = _dilata((R - B > 14) & (R > G), 2)
    buco[:3] = buco[-3:] = False
    buco[:, :3] = buco[:, -3:] = False
    lab, gr = _componenti(buco)
    for i in range(1, len(gr)):
        ys, xs = np.nonzero(lab == i)
        y0, y1, x0, x1 = max(0, ys.min() - 2), min(h, ys.max() + 3), max(0, xs.min() - 2), min(w, xs.max() + 3)
        m = buco[y0:y1, x0:x1]
        bh, bw = m.shape
        meglio, dove = None, None
        for yy in range(0, h - bh):
            for xx in range(0, w - bw):
                if buco[yy:yy + bh, xx:xx + bw].any():
                    continue
                e = (((a[yy:yy + bh, xx:xx + bw] - a[y0:y1, x0:x1]) ** 2).sum(-1) * ~m).sum()
                if meglio is None or e < meglio:
                    meglio, dove = e, (yy, xx)
        if dove is not None:
            yy, xx = dove
            a[y0:y1, x0:x1][m] = a[yy:yy + bh, xx:xx + bw][m]
    _PULITI[nome] = a
    return a


def sassolini():
    """i sassolini del pavimento del foglio, interi (RGBA), col loro contorno scuro"""
    fuori = []
    for n in ('pavimento_1', 'pavimento_2'):
        a = blocco(n)[0]
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        bruno = (R - B > 14) & (R > G)
        lab, gr = _componenti(bruno)
        L = a[..., :3] @ LUM
        for i in range(1, len(gr)):
            if gr[i] < 14 or not _tondo(lab == i, minimo=4, pieno=0.45):
                continue
            # il contorno: i pixel scuri che abbracciano il sasso (non le punte)
            m = _contorno(lab == i, L < np.median(L) - 12)
            ys, xs = np.nonzero(m)
            if ys.min() < 2 or xs.min() < 2 or ys.max() > a.shape[0] - 3 or xs.max() > a.shape[1] - 3:
                continue
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            sp = a[y0:y1, x0:x1].copy()
            sp[..., 3] = np.where(m[y0:y1, x0:x1], 255, 0)
            fuori.append(sp)
    return fuori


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
        for sp in sassolini():
            _SPARSE.append(('sassolino', sp))
        for n in ('sud', 'fuori_no', 'fuori_ne', 'fuori_so', 'fuori_se', 'dentro_no', 'dentro_ne'):
            pezzo(n)
        for sp in _SASSI_MURO:
            _SPARSE.append(('sasso_muro', sp))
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
                    if cosa in ('sasso', 'sasso_muro'):
                        sassi[y:y + h, x:x + w] |= op
                    break
    return sassi


def spargi_piedi(out, libero, rng, piedi, ogni=110, evita=None):
    """i sassi staccati dalle pareti del foglio, interi, al piede delle pareti a sud: piu' o meno uno ogni 'ogni'
    pixel di parete, appoggiati sul pavimento subito sotto le colonne; torna dove sono (non ci si cammina sopra)"""
    H, W = libero.shape
    scelte = [s for c, s in sparse() if c == 'sasso_muro']
    sassi = np.zeros((H, W), bool)
    if not scelte:
        return sassi
    for (a, b, y) in piedi:
        for _ in range(max(0, int(round((b - a) / ogni)))):
            s = scelte[int(rng.integers(len(scelte)))]
            h, w = s.shape[:2]
            op = s[..., 3] > 0
            for _t in range(60):
                x = int(rng.integers(a, max(a + 1, b - w)))
                yy = y + int(rng.integers(-2, 8))
                if not (0 <= yy and yy + h <= H and 0 <= x and x + w <= W):
                    continue
                if (libero[yy:yy + h, x:x + w] | ~op).all() and not sassi[max(0, yy - 6):yy + h + 6,
                                                                             max(0, x - 10):x + w + 10].any() \
                        and (evita is None or not evita[yy:yy + h, x:x + w].any()):
                    out[yy:yy + h, x:x + w][op] = s[..., :3][op]
                    sassi[yy:yy + h, x:x + w] |= op
                    break
    return sassi
