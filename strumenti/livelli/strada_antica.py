"""La strada antica (Bru, immagine 139: "miglioriamo il percorso... attualmente e' troppo stretto e la curva che fa e'
orribile; dobbiamo far finta di essere stati dei posatori di strade, a che serve una strada simile? a niente. Va resa
piu' solenne e blendata meglio con l'ambiente. Ricordiamoci che in questo mondo la civilta' e' cessata e piano piano la
natura si riprende tutto"; e poi: "non voglio cose storte, si segue una logica quadrata: se deve spostarsi a destra il
percorso devia verso destra e risale perfettamente dritta, non esistono tangenti o inclinazioni").

Come l'avrebbe posata chi l'ha costruita: un viale largo 67 pixel, fatto solo di tratti dritti in verticale e in
orizzontale; dove deve spostarsi gira ad angolo retto, e sull'angolo c'e' il nodo del kit di Bru (il quadrato coi rombi).
In sezione: i cordoli (blocchi lunghi, larghi 5), i lastroni (larghi 14, a file sfalsate lungo la strada, ogni tanto
divisi in due), e in mezzo la fascia col motivo a meandro del kit (larga 29, la strada di prima; nei tratti orizzontali
il pezzo orizzontale del kit). Sugli angoli i cordoli e i lastroni girano con un blocco d'angolo quadrato.
La luce da in alto a sinistra: ogni lastra ha il bordo di sopra e di sinistra un gradino piu' chiaro, quello di sotto e
di destra uno piu' scuro; le fughe scure.
E la natura che se la riprende: il prato mangia i bordi (piu' in certi tratti, a ondate) e copre i cordoli; l'erba
nelle fughe; lastre che mancano (c'e' il prato, un gradino piu' scuro: il buco e' piu' basso); il muschio a chiazze
sulle pietre, di piu' verso i bordi; qualche crepa; e dove la natura e' piu' forte il prato attraversa la strada.
I colori: la pietra della pianura (ruscello_radenna.P_NUOVA, i mattoni del kit sui suoi gradini), l'erba e il muschio
del prato (prato.TINTE['A']).

  strada(fondo, punti, seme, riga_cima) -> (colori, pietra, impronta)
  punti: i mezzi della strada, colonne e righe intere; due punti di fila hanno la stessa x o la stessa y
"""
import os
import sys

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ruscello_radenna as rr      # noqa: E402
import pasto_goblin as pg          # noqa: E402

PIETRA = np.array(rr.P_NUOVA, float)            # 8 gradini, dal piu' scuro
PRATO = {k: np.array(v, float) for k, v in _prato.TINTE['A'].items()}
RAMPA = np.array([PRATO[k] for k in ('profondo', 'scuro', 'medio', 'base', 'luce')])
MOTIVO_V = pg._kit('strada_verticale.png')      # 55 x 29, indici 0..5 -> PIETRA[1..6], -1 vuoto
MOTIVO_O = pg._kit('strada_orizzontale.png')    # 29 x 55
NODO = pg._kit('nodo.png')                      # 41 x 41
MEZZA = 33                                      # mezza strada: 33 + 1 + 33 = 67
# quanto si e' dentro dal bordo (a scacchiera, 1 sul bordo): 1..5 il cordolo, 6..19 i lastroni, da 20 la fascia
CORDOLO, LASTRE = 5, 19
BORDO = 40                                      # quanto si guarda oltre il bordo della mappa


def _file(rng, lungo, a, b):
    """i confini delle file lungo la strada (lunghezze fra a e b), con l'inizio a caso"""
    c = [-rng.uniform(0, b)]
    while c[-1] < lungo + b:
        c.append(c[-1] + rng.uniform(a, b))
    return np.array(c)


def _impronta_larga(punti, H, W):
    """dove c'e' la strada, con BORDO pixel in piu' tutto intorno alla mappa (la strada continua oltre i bordi)"""
    B = BORDO
    F = np.zeros((H + 2 * B, W + 2 * B), bool)
    for (xa, ya), (xb, yb) in zip(punti[:-1], punti[1:]):
        assert xa == xb or ya == yb, 'la strada va solo dritta: %s -> %s' % ((xa, ya), (xb, yb))
        x0, x1 = min(xa, xb) - MEZZA + B, max(xa, xb) + MEZZA + B + 1
        y0, y1 = min(ya, yb) - MEZZA + B, max(ya, yb) + MEZZA + B + 1
        F[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    return F


def impronta(punti, H, W):
    """dove c'e' la strada nella mappa (anche dove poi e' coperta d'erba)"""
    B = BORDO
    return _impronta_larga(punti, H, W)[B:B + H, B:B + W]


def _scacchiera(F):
    """quanti passi (anche in diagonale) dal fuori: 1 sul bordo"""
    e = np.zeros(F.shape, int)
    cur = F.copy()
    h, w = F.shape
    while cur.any():
        e[cur] += 1
        p = np.pad(cur, 1)
        nxt = cur.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nxt &= p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
        cur = nxt
    return e


def _corse(F):
    """per ogni pixel della strada: quanti pixel di strada di fila verso sinistra, destra, su e giu' (lui compreso)"""
    h, w = F.shape
    Fi = F.astype(int)
    dl = np.zeros((h, w), int); dr = np.zeros((h, w), int)
    du = np.zeros((h, w), int); dd = np.zeros((h, w), int)
    dl[:, 0] = Fi[:, 0]
    for x in range(1, w):
        dl[:, x] = (dl[:, x - 1] + 1) * Fi[:, x]
    dr[:, -1] = Fi[:, -1]
    for x in range(w - 2, -1, -1):
        dr[:, x] = (dr[:, x + 1] + 1) * Fi[:, x]
    du[0] = Fi[0]
    for y in range(1, h):
        du[y] = (du[y - 1] + 1) * Fi[y]
    dd[-1] = Fi[-1]
    for y in range(h - 2, -1, -1):
        dd[y] = (dd[y + 1] + 1) * Fi[y]
    return dl, dr, du, dd


def _vicini4(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def strada(fondo, punti, seme=1, riga_cima=0, giu=None, ponte=None):
    """fondo: il prato sotto (H x W x 3, gia' con le sue ombre); punti: i mezzi della strada (tratti dritti);
    riga_cima: la riga del motivo dei tratti verticali sulla prima riga della mappa (sale di uno a ogni riga in su:
    cosi' continua da una zona a quella sopra); giu: quanti gradini d'ombra (alberi) per pixel, per scurire anche la
    pietra; ponte: dove la strada e' sopra l'acqua (niente prato ne' buchi, solo muschio).
    Ritorna i colori (il fondo dove vince il prato), dove si vede la pietra, e l'impronta (dove la strada c'e',
    anche coperta d'erba)"""
    H, W = fondo.shape[:2]
    B = BORDO
    rng = np.random.default_rng(seme)
    F = _impronta_larga(punti, H, W)
    e, dl, dr, du, dd = (m[B:B + H, B:B + W] for m in ((_scacchiera(F),) + _corse(F)))
    vicino = e > 0
    yy, xx = np.mgrid[0:H, 0:W]
    mh, mv = np.minimum(dl, dr), np.minimum(du, dd)
    a = np.clip(MEZZA + 1 - e, 0, MEZZA)            # quanto si e' lontani dal mezzo: 33 sul bordo
    fascia = vicino & (e > LASTRE)
    anello = vicino & (e <= LASTRE)
    ang_fuori = anello & (mh <= LASTRE) & (mv <= LASTRE)            # gli angoli di fuori (e le teste quadrate)
    ang_dentro = anello & (e < np.minimum(mh, mv))                   # gli angoli di dentro
    dritto = anello & ~ang_fuori & ~ang_dentro
    vert = dritto & (mh < mv)
    oriz = dritto & (mv < mh)
    # 1. le pietre: un numero per pezzo (lastra, blocco del cordolo) e il suo gradino; -1 le fughe; 0 la fascia e i nodi
    pezzo = np.full((H, W), -1)
    tono = np.zeros((H, W), int)
    n = 1
    for maschera, lungo, lato in ((vert, yy, dl < dr), (oriz, xx, du < dd)):
        for s_ in (True, False):
            for parte, (emin, emax, la, lb) in (('lastre', (CORDOLO + 1, LASTRE, 13, 20)),
                                                 ('cordolo', (1, CORDOLO, 20, 31))):
                confini = _file(rng, max(H, W) + 20, la, lb)
                divisa = rng.random(len(confini)) < (0.22 if parte == 'lastre' else 0.0)
                dove = rng.uniform(5.5, 8.5, len(confini))
                sel = maschera & (lato == s_) & (e >= emin) & (e <= emax)
                if sel.any():
                    al = lungo[sel]
                    fila = np.searchsorted(confini, al, side='right') - 1
                    dentro = al - confini[fila]
                    ai = emax + 0.5 - e[sel]                    # 0.5 sul lato di dentro
                    seconda = divisa[fila] & (ai > dove[fila])
                    fuga = (dentro < 1.0) | ((ai < 1.0) if parte == 'lastre' else False) | \
                        (divisa[fila] & (np.abs(ai - dove[fila]) < 0.5))
                    pezzo[sel] = np.where(fuga, -1, n + fila * 2 + seconda)
                n += 2 * len(confini) + 2
    # gli angoli: un blocco di cordolo e una lastra quadrata per angolo, con la fuga dove toccano le file
    for maschera in (ang_fuori, ang_dentro):
        for parti in pg._pezzi(maschera):
            ys, xs = np.array(parti).T
            for parte in (e[ys, xs] <= CORDOLO, e[ys, xs] > CORDOLO):
                pezzo[ys[parte], xs[parte]] = n
                n += 1
    angolo = ang_fuori | ang_dentro
    pezzo[angolo & _vicini4(dritto) & (pezzo > 0)] = -1
    # la fascia: il motivo del kit, verticale o orizzontale; sugli angoli il nodo
    pezzo[fascia] = 0
    fv = fascia & (mh < mv)
    fo = fascia & (mv < mh)
    colv = np.where(dl < dr, dl - (LASTRE + 1), 2 * LASTRE + 10 - dr)
    rigo = np.where(du < dd, du - (LASTRE + 1), 2 * LASTRE + 10 - dd)
    tex = np.full((H, W), -1)
    tex[fv] = MOTIVO_V[(riga_cima - yy[fv]) % 55, np.clip(colv[fv], 0, 28)]
    tex[fo] = MOTIVO_O[np.clip(rigo[fo], 0, 28), xx[fo] % 55]
    nodo = np.zeros((H, W), bool)
    for (xa, ya), (xb, yb), (xc, yc) in zip(punti[:-2], punti[1:-1], punti[2:]):
        if (xa == xb) != (xb == xc):                                 # qui la strada gira
            for j in range(41):
                for i in range(41):
                    y, x = yb - 20 + j, xb - 20 + i
                    if 0 <= y < H and 0 <= x < W and NODO[j, i] >= 0:
                        tex[y, x] = NODO[j, i]
                        nodo[y, x] = True
    pezzo[nodo] = 0
    tono[fascia | nodo] = np.where(tex[fascia | nodo] >= 0, tex[fascia | nodo] + 1, 2)
    # il gradino di ogni pezzo: i lastroni 3-5, i cordoli 4-5
    toni = rng.choice([3, 4, 4, 5], n + 1)
    piu = pezzo > 0
    cordolo = vicino & (e <= CORDOLO)
    tono[piu] = toni[pezzo[piu]]
    tono[piu & cordolo] = np.maximum(4, tono[piu & cordolo])
    fughe = vicino & (pezzo == -1)
    tono[fughe] = 1
    # 2. la luce: il bordo di sopra e di sinistra di ogni pezzo un gradino su, quello di sotto e di destra uno giu'
    pp = np.pad(pezzo, 1, constant_values=-2)
    su_, sx_ = pp[:-2, 1:-1], pp[1:-1, :-2]
    giu_, dx_ = pp[2:, 1:-1], pp[1:-1, 2:]
    pietra_ = vicino & piu
    luce = pietra_ & ((su_ != pezzo) | (sx_ != pezzo))
    ombra = pietra_ & ((giu_ != pezzo) | (dx_ != pezzo)) & ~luce
    tono[luce] = np.minimum(7, tono[luce] + 1)
    tono[ombra] = np.maximum(2, tono[ombra] - 1)
    # i pezzi: quanti pixel e dove stanno (per i buchi e le crepe)
    quanti = np.bincount(pezzo[piu], minlength=n + 1)
    my = np.bincount(pezzo[piu], weights=yy[piu], minlength=n + 1) / np.maximum(quanti, 1)
    mx = np.bincount(pezzo[piu], weights=xx[piu], minlength=n + 1) / np.maximum(quanti, 1)
    # 3. le crepe: in qualche lastra una riga storta scura
    grandi = np.nonzero(quanti >= 30)[0]
    for p_ in rng.choice(grandi, size=max(1, len(grandi) // 9), replace=False) if len(grandi) else []:
        ys, xs = np.nonzero(pezzo == p_)
        y, x = ys[len(ys) // 2], xs[len(xs) // 2]
        dxc, dyc = rng.choice([-1, 1]), rng.choice([-1, 0, 1])
        for _ in range(int(rng.integers(4, 9))):
            if 0 <= y < H and 0 <= x < W and pezzo[y, x] == p_:
                tono[y, x] = 2
            x += dxc if rng.random() < 0.7 else 0
            y += dyc if rng.random() < 0.5 else int(rng.choice([-1, 1]))
    # 4. la natura: il prato che mangia i bordi (quasi niente nei tratti tenuti, fino a mezza lastra dove la natura
    # e' forte), coi ciuffi che sporgono sulla pietra; le lastre che mancano; l'erba nelle fughe a tratti; il muschio a
    # chiazze; dove la natura e' piu' forte il prato attraversa la strada. Sul ponte niente prato ne' buchi.
    sopra_acqua = np.zeros((H, W), bool) if ponte is None else ponte
    n1 = _prato.liscio(H, W, 40, 40, seme + 11)                   # dove la natura e' piu' forte (lento)
    n2 = _prato.liscio(H, W, 4, 4, seme + 12)                     # il bordo frastagliato (fitto)
    mangia = 0.8 + 20 * np.clip(n1 - 0.55, 0, None) + 2.6 * (n2 - 0.5)
    prato_su = vicino & (a > MEZZA - mangia)
    attraversa = vicino & (n1 > 0.86) & (n2 > 0.4)
    prato_su |= attraversa
    prato_su &= ~sopra_acqua
    cy = np.clip(np.rint(my).astype(int), 0, H - 1)
    cx = np.clip(np.rint(mx).astype(int), 0, W - 1)
    bordo = a[cy, cx] / MEZZA
    manca = rng.random(n + 1) < 0.05 + 0.16 * bordo ** 2 + 0.45 * np.clip(n1[cy, cx] - 0.6, 0, None)
    manca[0] = False
    manca &= quanti > 0
    buco = vicino & piu & manca[np.clip(pezzo, 0, None)] & ~sopra_acqua
    caso = rng.random((H, W))
    n4 = _prato.liscio(H, W, 3, 3, seme + 14)
    erba_fughe = fughe & (n4 > 0.66 - 0.3 * np.clip(a / MEZZA, 0, 1)) & ~sopra_acqua
    n3 = _prato.liscio(H, W, 6, 5, seme + 13)
    presso_fuga = fughe.copy()
    for _ in range(2):
        presso_fuga |= _vicini4(presso_fuga)
    spinta = 0.3 * (a / MEZZA) ** 2 + 0.25 * np.clip(n1 - 0.5, 0, None) + 0.1 * presso_fuga
    muschio = vicino & ~prato_su & ~buco & (n3 + spinta > 0.86)
    for _ in range(2):                                  # via i pixel soli: le chiazze restano piene
        pm = np.pad(muschio, 1)
        vic = pm[:-2, 1:-1].astype(int) + pm[2:, 1:-1] + pm[1:-1, :-2] + pm[1:-1, 2:]
        muschio &= vic >= 2
    # i colori
    out = fondo.astype(float).copy()
    pietra = vicino & ~prato_su & ~buco
    if giu is not None:
        tono = np.where(pietra, np.maximum(1, tono - giu), tono)
    out[pietra] = PIETRA[np.clip(tono, 0, 7)][pietra]
    out[pietra & erba_fughe] = PRATO['scuro']
    ms = muschio & ~erba_fughe
    pm = np.pad(ms, 1)
    orlo_m = ms & ~(pm[:-2, 1:-1] & pm[1:-1, :-2])
    out[ms] = PRATO['scuro']
    out[orlo_m] = PRATO['medio']
    # i buchi delle lastre: il prato di sotto, un gradino piu' scuro (e' piu' basso), il giro di sopra e di sinistra
    # nell'ombra del bordo della lastra
    idx = np.full((H, W), -1)
    for i, c in enumerate(RAMPA):
        idx[np.all(np.rint(fondo) == c, -1)] = i
    sotto = buco & (idx >= 0)
    out[sotto] = RAMPA[np.maximum(0, idx[sotto] - 1)]
    out[buco & (idx < 0)] = PRATO['scuro']
    pb = np.pad(pietra, 1)
    orlo = buco & (pb[:-2, 1:-1] | pb[1:-1, :-2])
    out[orlo] = PRATO['profondo']
    # dove il prato copre i bordi: la pietra appena sotto e a destra del prato un gradino giu' (il ciuffo fa ombra)
    pp = np.pad(prato_su & ~buco, 1)
    sotto_erba = pietra & (pp[:-2, 1:-1] | pp[1:-1, :-2])
    out[sotto_erba] = PIETRA[np.clip(np.maximum(1, tono - 2), 0, 7)][sotto_erba]
    # i ciuffi che sporgono sulla pietra dal prato dei bordi e dai buchi: foglioline del prato
    erba = (prato_su | buco) & vicino
    bordo_erba = pietra & _vicini4(erba)
    ys, xs = np.nonzero(bordo_erba)
    for k in rng.permutation(len(ys))[:len(ys) // 7]:
        f = _prato.FOGLIE[int(rng.integers(len(_prato.FOGLIE)))]
        c = PRATO['medio'] if rng.random() < 0.6 else PRATO['scuro']
        for j_, riga in enumerate(f):
            for i_, ch in enumerate(riga):
                y, x = ys[k] + j_ - 1, xs[k] + i_ - 1
                if ch == 'X' and 0 <= y < H and 0 <= x < W and vicino[y, x] and not sopra_acqua[y, x]:
                    out[y, x] = c
    return out, pietra, vicino


if __name__ == '__main__':
    from PIL import Image
    OUT = sys.argv[1]
    H, W = 420, 1280
    p4, _ = _prato.prato(H, W, seme=5, tav=_prato.TINTE['A'], fiori=[])
    fondo = p4[3].astype(float)
    out, _, _ = strada(fondo, [(300, 480), (300, 200), (160, 200), (160, -60)], seme=3)
    out2, _, _ = strada(out, [(760, 480), (760, 260), (980, 260), (980, -60)], seme=4)
    Image.fromarray(np.clip(out2, 0, 255).astype(np.uint8)).save(OUT)
